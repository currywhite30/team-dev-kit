# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import tempfile
import unittest

from toolkit.runtime import (
    NonRetryableDeliveryError,
    ReconcileOutcome,
    TaskRuntime,
)


class TaskRuntimeTests(unittest.TestCase):
    def test_reconcile_before_replay_prevents_blind_completion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rt = TaskRuntime(Path(tmp) / "runtime.sqlite")
            try:
                task = rt.create_task("deploy-rc-1", "Verify staging deploy")
                rt.checkpoint(
                    task["task_id"],
                    progress="Submitted deploy request",
                    external_handle={"deploy_id": "dep_101"},
                )
                rt.mark_interrupted(task["task_id"], reason="Client stream dropped")

                # Cannot mark complete while handle is unknown
                with self.assertRaises(RuntimeError):
                    rt.finish(task["task_id"], status="complete")

                # Reconcile queries original handle and discovers it actually succeeded
                outcome = rt.reconcile(
                    task["task_id"],
                    lambda h: ReconcileOutcome(
                        state="confirmed_completed",
                        detail=f"Remote {h['deploy_id']} succeeded",
                        evidence_ref="deploy://dep_101",
                    ),
                )
                self.assertEqual(outcome.state, "confirmed_completed")
                updated = rt.get_task(task["task_id"])
                self.assertEqual(updated["status"], "complete")
                self.assertEqual(updated["handle_status"], "confirmed_completed")
            finally:
                rt.close()

    def test_exact_then_llm_observation_dedup_and_idempotent_delivery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rt = TaskRuntime(Path(tmp) / "runtime.sqlite")
            try:
                r1 = rt.admit_observation("alerts", "sig:timeout:order-api", {"req": "r1"})
                r2 = rt.admit_observation("alerts", "sig:timeout:order-api", {"req": "r2"})
                self.assertEqual(r1["action"], "created")
                self.assertEqual(r2["action"], "dedup_exact")
                self.assertEqual(r2["count"], 2)

                # Semantic variant merges without creating a second incident
                r3 = rt.admit_observation(
                    "alerts",
                    "sig:timeout:order-api-v2",
                    {"req": "r3"},
                    compare_fn=lambda sig, ref, active: active[0]["incident_id"],
                )
                self.assertEqual(r3["action"], "merged_variant")
                self.assertEqual(r3["count"], 3)

                # Idempotent delivery stops on non-retryable channel errors without touching tasks
                t = rt.create_task("notice-test", "Notify channel")
                rt.checkpoint(
                    t["task_id"],
                    notices=[
                        {"key": "n-ok", "route": "origin", "title": "OK", "body": "done"},
                        {"key": "n-bad", "route": "gone", "title": "Bad", "body": "gone"},
                    ],
                )

                def deliver(msg: dict) -> str:
                    if msg["route"] == "gone":
                        raise NonRetryableDeliveryError("channel archived")
                    return f"msg_{msg['delivery_key']}"

                stats = rt.flush_deliveries(deliver)
                self.assertEqual(stats["sent"], 1)
                self.assertEqual(stats["stopped_permanent"], 1)
                # Second flush does not retry either sent or permanently stopped notices
                stats2 = rt.flush_deliveries(deliver)
                self.assertEqual(stats2, {"sent": 0, "failed_retryable": 0, "stopped_permanent": 0})
            finally:
                rt.close()
