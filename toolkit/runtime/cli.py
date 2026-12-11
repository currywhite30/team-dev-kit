# SPDX-License-Identifier: Apache-2.0
"""CLI helper to inspect a TaskRuntime SQLite WAL journal."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .store import TaskRuntime


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Team Dev Kit TaskRuntime CLI")
    parser.add_argument("db", type=Path, help="Path to SQLite WAL database")
    parser.add_argument("task_id", nargs="?", help="Optional task_id to inspect")
    args = parser.parse_args(argv)

    rt = TaskRuntime(args.db)
    try:
        if args.task_id:
            print(json.dumps(rt.get_task(args.task_id), indent=2))
        else:
            rows = rt._conn.execute(
                "SELECT task_id, work_key, status, handle_status, progress FROM tasks ORDER BY updated_at DESC"
            ).fetchall()
            print(json.dumps([dict(r) for r in rows], indent=2))
    finally:
        rt.close()
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
