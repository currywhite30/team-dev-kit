# SPDX-License-Identifier: Apache-2.0
"""SQLite WAL TaskRuntime: durable tasks, reconcile-before-replay, observation dedup, and idempotent notices."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3
import time
from typing import Any, Callable
import uuid


class NonRetryableDeliveryError(RuntimeError):
    """Raised by a channel adapter when a delivery target is permanently invalid."""

    retryable = False


@dataclass(frozen=True)
class ReconcileOutcome:
    """Result returned by a caller-supplied reconcile_fn for an uncertain external handle."""

    state: str  # "confirmed_completed" | "still_running" | "absent" | "unknown"
    detail: str = ""
    evidence_ref: str = ""


class TaskRuntime:
    """Crash-safe SQLite WAL journal for team delivery tasks and incident watches."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._init_schema()

    def close(self) -> None:
        self._conn.close()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                task_id TEXT PRIMARY KEY,
                work_key TEXT UNIQUE NOT NULL,
                kind TEXT NOT NULL,
                objective TEXT NOT NULL,
                status TEXT NOT NULL,
                progress TEXT NOT NULL DEFAULT '',
                record_ref TEXT NOT NULL DEFAULT '',
                external_handle_json TEXT,
                handle_status TEXT NOT NULL DEFAULT 'none',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS deliveries (
                delivery_key TEXT PRIMARY KEY,
                task_id TEXT NOT NULL,
                route TEXT NOT NULL,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                attempts INTEGER NOT NULL DEFAULT 0,
                last_error TEXT NOT NULL DEFAULT '',
                receipt TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                signature TEXT UNIQUE NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                count INTEGER NOT NULL DEFAULT 1,
                refs_json TEXT NOT NULL,
                aliases_json TEXT NOT NULL DEFAULT '[]',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );
            """
        )
        self._conn.commit()

    def create_task(self, work_key: str, objective: str, *, kind: str = "work") -> dict[str, Any]:
        now = time.time()
        row = self._conn.execute(
            "SELECT * FROM tasks WHERE work_key = ?", (work_key,)
        ).fetchone()
        if row:
            return self._row_to_task(row)
        task_id = f"tsk_{uuid.uuid4().hex[:12]}"
        self._conn.execute(
            """
            INSERT INTO tasks (task_id, work_key, kind, objective, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'running', ?, ?)
            """,
            (task_id, work_key, kind, objective, now, now),
        )
        self._conn.commit()
        return self.get_task(task_id)

    def get_task(self, task_id: str) -> dict[str, Any]:
        row = self._conn.execute(
            "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
        ).fetchone()
        if not row:
            raise KeyError(f"Unknown task_id: {task_id}")
        return self._row_to_task(row)

    def checkpoint(
        self,
        task_id: str,
        *,
        progress: str | None = None,
        record_ref: str | None = None,
        external_handle: dict[str, Any] | None = None,
        handle_status: str | None = None,
        notices: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        """Atomically persist progress, external handles, and pending notice intents."""
        now = time.time()
        with self._conn:
            task = self.get_task(task_id)
            new_progress = progress if progress is not None else task["progress"]
            new_ref = record_ref if record_ref is not None else task["record_ref"]
            new_handle_json = (
                json.dumps(external_handle)
                if external_handle is not None
                else (json.dumps(task["external_handle"]) if task["external_handle"] else None)
            )
            new_handle_status = (
                handle_status
                if handle_status is not None
                else ("unconfirmed" if external_handle is not None else task["handle_status"])
            )
            self._conn.execute(
                """
                UPDATE tasks
                SET progress = ?, record_ref = ?, external_handle_json = ?,
                    handle_status = ?, updated_at = ?
                WHERE task_id = ?
                """,
                (new_progress, new_ref, new_handle_json, new_handle_status, now, task_id),
            )
            for notice in notices or []:
                d_key = notice["key"]
                self._conn.execute(
                    """
                    INSERT OR IGNORE INTO deliveries (
                        delivery_key, task_id, route, title, body, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        d_key,
                        task_id,
                        notice.get("route", "origin"),
                        notice.get("title", ""),
                        notice.get("body", ""),
                        now,
                        now,
                    ),
                )
        return self.get_task(task_id)

    def mark_interrupted(self, task_id: str, *, reason: str = "interrupted") -> dict[str, Any]:
        now = time.time()
        with self._conn:
            task = self.get_task(task_id)
            h_status = "unknown" if task["external_handle"] else task["handle_status"]
            self._conn.execute(
                """
                UPDATE tasks SET status = 'interrupted', progress = ?, handle_status = ?, updated_at = ?
                WHERE task_id = ?
                """,
                (reason, h_status, now, task_id),
            )
        return self.get_task(task_id)

    def reconcile(
        self,
        task_id: str,
        reconcile_fn: Callable[[dict[str, Any]], ReconcileOutcome],
    ) -> ReconcileOutcome:
        """Query the original external handle before allowing any retry or replay."""
        task = self.get_task(task_id)
        handle = task["external_handle"]
        if not handle:
            return ReconcileOutcome(state="absent", detail="No external handle recorded")
        outcome = reconcile_fn(handle)
        now = time.time()
        next_status = task["status"]
        if outcome.state == "confirmed_completed":
            next_status = "complete"
        elif outcome.state == "still_running":
            next_status = "waiting"
        elif outcome.state == "absent":
            next_status = "ready_to_retry"
        else:
            next_status = "interrupted"

        with self._conn:
            self._conn.execute(
                """
                UPDATE tasks SET status = ?, handle_status = ?, progress = ?, updated_at = ?
                WHERE task_id = ?
                """,
                (next_status, outcome.state, outcome.detail or task["progress"], now, task_id),
            )
        return outcome

    def finish(
        self,
        task_id: str,
        *,
        status: str = "complete",
        progress: str = "",
        notices: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        if status not in ("complete", "blocked"):
            raise ValueError("status must be 'complete' or 'blocked'")
        task = self.get_task(task_id)
        if task["handle_status"] in ("unconfirmed", "unknown"):
            raise RuntimeError(
                "Cannot mark task complete while external_handle is unconfirmed/unknown; call reconcile() first"
            )
        now = time.time()
        with self._conn:
            self._conn.execute(
                "UPDATE tasks SET status = ?, progress = ?, updated_at = ? WHERE task_id = ?",
                (status, progress or task["progress"], now, task_id),
            )
        if notices:
            self.checkpoint(task_id, notices=notices)
        return self.get_task(task_id)

    def admit_observation(
        self,
        source: str,
        signature: str,
        ref: dict[str, Any],
        *,
        compare_fn: Callable[[str, dict[str, Any], list[dict[str, Any]]], str | None] | None = None,
    ) -> dict[str, Any]:
        """Exact-then-semantic observation deduplication without unnecessary model wakes."""
        now = time.time()
        with self._conn:
            row = self._conn.execute(
                "SELECT * FROM incidents WHERE signature = ? AND status = 'open'",
                (signature,),
            ).fetchone()
            if row:
                refs = json.loads(row["refs_json"])
                refs.append(ref)
                self._conn.execute(
                    "UPDATE incidents SET count = count + 1, refs_json = ?, updated_at = ? WHERE incident_id = ?",
                    (json.dumps(refs), now, row["incident_id"]),
                )
                return {"action": "dedup_exact", "incident_id": row["incident_id"], "count": row["count"] + 1}

            if compare_fn is not None:
                open_rows = self._conn.execute(
                    "SELECT * FROM incidents WHERE status = 'open' ORDER BY updated_at DESC LIMIT 20"
                ).fetchall()
                open_list = [dict(r) for r in open_rows]
                matched_id = compare_fn(signature, ref, open_list)
                if matched_id:
                    target = self._conn.execute(
                        "SELECT * FROM incidents WHERE incident_id = ?", (matched_id,)
                    ).fetchone()
                    if target:
                        refs = json.loads(target["refs_json"])
                        refs.append(ref)
                        aliases = json.loads(target["aliases_json"])
                        if signature not in aliases:
                            aliases.append(signature)
                        self._conn.execute(
                            "UPDATE incidents SET count = count + 1, refs_json = ?, aliases_json = ?, updated_at = ? WHERE incident_id = ?",
                            (json.dumps(refs), json.dumps(aliases), now, matched_id),
                        )
                        return {"action": "merged_variant", "incident_id": matched_id, "count": target["count"] + 1}

            inc_id = f"inc_{uuid.uuid4().hex[:10]}"
            self._conn.execute(
                """
                INSERT INTO incidents (incident_id, source, signature, status, count, refs_json, created_at, updated_at)
                VALUES (?, ?, ?, 'open', 1, ?, ?, ?)
                """,
                (inc_id, source, signature, json.dumps([ref]), now, now),
            )
            return {"action": "created", "incident_id": inc_id, "count": 1}

    def flush_deliveries(
        self,
        deliver_fn: Callable[[dict[str, Any]], str],
        *,
        max_attempts: int = 6,
    ) -> dict[str, int]:
        """Deliver pending notices idempotently without ever re-running business tasks."""
        stats = {"sent": 0, "failed_retryable": 0, "stopped_permanent": 0}
        rows = self._conn.execute(
            "SELECT * FROM deliveries WHERE status = 'pending' AND attempts < ? ORDER BY created_at ASC",
            (max_attempts,),
        ).fetchall()
        for row in rows:
            payload = dict(row)
            now = time.time()
            try:
                receipt = deliver_fn(payload)
                with self._conn:
                    self._conn.execute(
                        "UPDATE deliveries SET status = 'sent', attempts = attempts + 1, receipt = ?, updated_at = ? WHERE delivery_key = ?",
                        (receipt, now, row["delivery_key"]),
                    )
                stats["sent"] += 1
            except Exception as exc:
                is_retryable = getattr(exc, "retryable", True)
                new_status = "pending" if is_retryable else "stopped"
                with self._conn:
                    self._conn.execute(
                        "UPDATE deliveries SET status = ?, attempts = attempts + 1, last_error = ?, updated_at = ? WHERE delivery_key = ?",
                        (new_status, str(exc), now, row["delivery_key"]),
                    )
                if is_retryable:
                    stats["failed_retryable"] += 1
                else:
                    stats["stopped_permanent"] += 1
        return stats

    def _row_to_task(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "task_id": row["task_id"],
            "work_key": row["work_key"],
            "kind": row["kind"],
            "objective": row["objective"],
            "status": row["status"],
            "progress": row["progress"],
            "record_ref": row["record_ref"],
            "external_handle": json.loads(row["external_handle_json"])
            if row["external_handle_json"]
            else None,
            "handle_status": row["handle_status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
