# SPDX-License-Identifier: Apache-2.0
import os
from pathlib import Path
import sys
import tempfile
import unittest

from toolkit.sandbox import SandboxRequest, run_isolated


class SandboxTests(unittest.TestCase):
    def test_isolated_run_strips_host_env_and_respects_timeout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            src.mkdir()
            (src / "probe.py").write_text(
                "import os; print(os.environ.get('SECRET_HOST_VAR', 'MISSING'))\n",
                encoding="utf-8",
            )
            os.environ["SECRET_HOST_VAR"] = "should_not_leak"
            try:
                res = run_isolated(
                    SandboxRequest(
                        source=src,
                        command=[sys.executable, "probe.py"],
                        timeout_seconds=10,
                    )
                )
                self.assertEqual(res.exit_code, 0)
                self.assertFalse(res.timed_out)
                self.assertEqual(res.output.strip(), "MISSING")
            finally:
                os.environ.pop("SECRET_HOST_VAR", None)

    def test_timeout_returns_bounded_result(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            src.mkdir()
            (src / "hang.py").write_text("import time; time.sleep(5)\n", encoding="utf-8")
            res = run_isolated(
                SandboxRequest(
                    source=src,
                    command=[sys.executable, "hang.py"],
                    timeout_seconds=1,
                )
            )
            self.assertTrue(res.timed_out)
            self.assertIsNone(res.exit_code)
