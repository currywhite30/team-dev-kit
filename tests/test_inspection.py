# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import tempfile
import unittest

from toolkit.inspection import (
    Attribution,
    CheckSpec,
    InspectionPool,
    Verdict,
    load_catalog,
)


class InspectionPoolTests(unittest.TestCase):
    def test_deferred_wait_frees_slot_and_preserves_handle(self) -> None:
        now = [100.0]
        specs = [
            CheckSpec(
                id="async-job",
                name="Async webhook",
                resources=("env:staging",),
                expected_wait_seconds=60,
            ),
            CheckSpec(
                id="independent-check",
                name="CLI parity",
                resources=("cli:local",),
            ),
        ]
        pool = InspectionPool(specs, max_parallel=1, clock=lambda: now[0])
        seen_order: list[str] = []

        def executor(claim, p: InspectionPool) -> None:
            seen_order.append(claim.spec.id)
            if claim.spec.id == "async-job" and claim.attempts == 1:
                # Defer without keeping env:staging locked so unrelated checks keep flowing
                p.defer(
                    "async-job",
                    next_observation_at=110.0,
                    handle={"job_id": "job_42"},
                )
            elif claim.spec.id == "async-job":
                self.assertEqual(claim.handle, {"job_id": "job_42"})
                p.record(
                    "async-job",
                    verdict=Verdict.PASSED,
                    evidence=["job_42:complete"],
                )
            else:
                p.record("independent-check", verdict=Verdict.PASSED)

        def fake_sleep(dt: float) -> None:
            now[0] += dt

        summary = pool.execute(executor, sleep_fn=fake_sleep)
        self.assertEqual(seen_order, ["async-job", "independent-check", "async-job"])
        self.assertEqual(summary.task_state, "verified")
        self.assertEqual(summary.passed, 2)

    def test_shared_material_and_cleanup_waits_for_all_consumers(self) -> None:
        specs = [
            CheckSpec(id="seed", name="Seed order", provides=("order_id",)),
            CheckSpec(id="use-a", name="Use A", requires=("order_id",)),
            CheckSpec(id="use-b", name="Use B", requires=("order_id",)),
            CheckSpec(id="cleanup", name="Cleanup order", cleanup_for=("seed",)),
        ]
        pool = InspectionPool(specs, max_parallel=2)
        order: list[str] = []

        def executor(claim, p: InspectionPool) -> None:
            cid = claim.spec.id
            order.append(cid)
            if cid == "seed":
                # Even if producer's functional check failed, material readiness can still unblock consumers
                p.record(
                    cid,
                    verdict=Verdict.FAILED,
                    attribution=Attribution.TARGET,
                    outputs={"order_id": "ord_99"},
                )
            else:
                if cid in ("use-a", "use-b"):
                    self.assertEqual(p.shared_materials["order_id"], "ord_99")
                p.record(cid, verdict=Verdict.PASSED)

        summary = pool.execute(executor)
        self.assertEqual(order[0], "seed")
        self.assertEqual(order[-1], "cleanup")
        self.assertEqual(summary.failed_target, 1)
        self.assertEqual(summary.task_state, "failed_target")

    def test_unattributed_failure_projects_to_unverified(self) -> None:
        specs = [
            CheckSpec(id="auth-gap", name="Admin audit export"),
            CheckSpec(id="real-bug", name="CLI parity"),
        ]
        pool = InspectionPool(specs, max_parallel=2)

        def executor(claim, p: InspectionPool) -> None:
            if claim.spec.id == "auth-gap":
                p.record(
                    "auth-gap",
                    verdict=Verdict.UNVERIFIED,
                    attribution=Attribution.PREREQUISITE,
                    summary="Missing admin_export role (HTTP 403)",
                )
            else:
                p.record(
                    "real-bug",
                    verdict=Verdict.FAILED,
                    attribution=Attribution.TARGET,
                    summary="CLI expects old field name",
                )

        summary = pool.execute(executor)
        self.assertEqual(summary.failed_target, 1)
        self.assertEqual(summary.unverified, 1)
        self.assertEqual(summary.task_state, "partial_unverified")
        md = pool.render_markdown()
        self.assertIn("`UNVERIFIED` | `prerequisite`", md)
        self.assertIn("`FAILED` | `target`", md)

    def test_load_catalog_from_fixtures(self) -> None:
        fixtures_cases = Path(__file__).resolve().parent.parent / "test-fixtures" / "workspace" / "cases"
        specs = load_catalog(fixtures_cases)
        ids = {s.id for s in specs}
        self.assertIn("order-checkout", ids)
        self.assertIn("billing-async-webhook", ids)

    def test_duplicate_case_id_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for sub in ("a", "b"):
                d = root / sub
                d.mkdir()
                (d / "CASE.md").write_text("---\nid: dup\nname: Dup\n---\nBody\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_catalog(root)
