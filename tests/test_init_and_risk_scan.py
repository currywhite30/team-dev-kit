# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import sys
import tempfile
import unittest

from toolkit.init import init_workspace
from toolkit.review.risk_scan import scan_risk
from toolkit.sandbox import SandboxRequest, run_isolated


class InitAndRiskScanTests(unittest.TestCase):
    def test_init_review_only_preserves_existing_agents_md(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "AGENTS.md").write_text("# Custom Repo Rules\n", encoding="utf-8")
            init_workspace(repo, mode="review-only")
            self.assertEqual((repo / "AGENTS.md").read_text(encoding="utf-8"), "# Custom Repo Rules\n")
            self.assertTrue((repo / "TEAM_DEV_KIT_RULES.md").exists())
            self.assertTrue((repo / "skills" / "code-review" / "SKILL.md").exists())
            self.assertTrue((repo / "business" / "development" / "review" / "risk_rules.yaml").exists())

    def test_init_full_creates_complete_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_workspace(repo, mode="full")
            self.assertTrue((repo / "AGENTS.md").exists())
            self.assertTrue((repo / "business" / "testing" / "conventions.md").exists())
            self.assertTrue((repo / "skills" / "release-acceptance" / "SKILL.md").exists())
            self.assertTrue((repo / "eval" / "replay.md").exists())

    def test_risk_scan_matches_workspace_rules_and_defaults(self) -> None:
        fixture_ws = Path(__file__).resolve().parent.parent / "test-fixtures" / "workspace"
        report = scan_risk(["src/order_api.py", "README.md"], workspace=fixture_ws)
        self.assertEqual(report.tier, "high")
        self.assertEqual(report.matched_rules[0]["id"], "order-api-contract")

        low_report = scan_risk(["docs/typo.md"], workspace=fixture_ws)
        self.assertEqual(low_report.tier, "low")

    def test_sandbox_executes_sample_repo_tests(self) -> None:
        sample_repo = Path(__file__).resolve().parent.parent / "test-fixtures" / "sample_repo"
        res = run_isolated(
            SandboxRequest(
                source=sample_repo,
                command=[sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                timeout_seconds=15,
            )
        )
        self.assertEqual(res.exit_code, 0)
        self.assertIn("OK", res.output)
