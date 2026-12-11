#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Self-contained 10-second demo of Team Dev Kit's core mechanisms."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from toolkit.inspection import Attribution, InspectionPool, Verdict, load_catalog  # noqa: E402
from toolkit.runtime import ReconcileOutcome, TaskRuntime  # noqa: E402


def run_inspection_demo() -> None:
    print("=== 1. Inspection DAG + Deferred Async Wait + Attribution Separation ===")
    cases_dir = ROOT / "test-fixtures" / "workspace" / "cases"
    specs = load_catalog(cases_dir)

    fake_now = [0.0]
    pool = InspectionPool(specs, max_parallel=2, clock=lambda: fake_now[0])

    def executor(claim, p: InspectionPool) -> None:
        cid = claim.spec.id
        if cid == "order-checkout":
            print(f"[t={fake_now[0]:.0f}s] {cid}: created order ord_778 -> PASSED")
            p.record(
                cid,
                verdict=Verdict.PASSED,
                summary="Checkout produced order ord_778 and persisted receipt",
                evidence=["api://orders/ord_778"],
                outputs={"order_id": "ord_778"},
            )
        elif cid == "billing-async-webhook":
            if claim.attempts == 1:
                print(
                    f"[t={fake_now[0]:.0f}s] {cid}: accepted handle wh_9001; deferring (+5s) to free slot"
                )
                p.defer(
                    cid,
                    next_observation_at=fake_now[0] + 5.0,
                    handle={"webhook_job": "wh_9001"},
                    summary="Waiting on async billing settlement",
                )
            else:
                print(
                    f"[t={fake_now[0]:.0f}s] {cid}: resumed original handle {claim.handle} -> PASSED"
                )
                p.record(
                    cid,
                    verdict=Verdict.PASSED,
                    summary="Async billing webhook settled on original handle wh_9001",
                    evidence=["webhook://wh_9001"],
                )
        elif cid == "cli-parity":
            print(f"[t={fake_now[0]:.0f}s] {cid}: CLI missing tax_breakdown field -> FAILED (target)")
            p.record(
                cid,
                verdict=Verdict.FAILED,
                attribution=Attribution.TARGET,
                summary="cli-client v1.3 fails on renamed tax_breakdown field",
                evidence=["cli://run/441", "order-api@91f2a3"],
            )
        elif cid == "admin-audit-export":
            print(
                f"[t={fake_now[0]:.0f}s] {cid}: HTTP 403 missing audit:export -> UNVERIFIED (prerequisite)"
            )
            p.record(
                cid,
                verdict=Verdict.UNVERIFIED,
                attribution=Attribution.PREREQUISITE,
                summary="Test identity lacks audit:export permission (HTTP 403)",
                evidence=["auth://403/audit-export"],
            )

    def advance_clock(dt: float) -> None:
        fake_now[0] += dt

    pool.execute(executor, sleep_fn=advance_clock)
    print("\n" + pool.render_markdown("Order Platform — Release Candidate Acceptance") + "\n")


def run_runtime_demo() -> None:
    print("=== 2. SQLite WAL TaskRuntime: Reconcile-Before-Replay & Alert Dedup ===")
    with tempfile.TemporaryDirectory() as tmp:
        rt = TaskRuntime(Path(tmp) / "team_runtime.sqlite")
        try:
            task = rt.create_task("release-order-api-2026-12", "Deploy order-api v2.4.1")
            rt.checkpoint(
                task["task_id"],
                progress="Submitted CD rollout",
                external_handle={"deploy_id": "dep_2026_09", "cluster": "us-east-1"},
            )
            rt.mark_interrupted(task["task_id"], reason="Local host restarted mid-watch")
            print(f"After crash: status={rt.get_task(task['task_id'])['status']}, handle_status=unknown")

            outcome = rt.reconcile(
                task["task_id"],
                lambda h: ReconcileOutcome(
                    state="confirmed_completed",
                    detail=f"Reconciled {h['deploy_id']}: rollout already succeeded remotely",
                    evidence_ref="cd://dep_2026_09",
                ),
            )
            print(f"After reconcile: outcome={outcome.state} -> zero duplicate deploy submitted!")

            a1 = rt.admit_observation("alerts", "sig:5xx:order-api:db-col", {"req": "req_101"})
            a2 = rt.admit_observation("alerts", "sig:5xx:order-api:db-col", {"req": "req_102"})
            print(f"Observation dedup: first={a1['action']} (count={a1['count']}), repeat={a2['action']} (count={a2['count']})")
        finally:
            rt.close()


if __name__ == "__main__":
    run_inspection_demo()
    run_runtime_demo()
