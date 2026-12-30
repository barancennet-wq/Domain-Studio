import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import domain_readiness as dr

ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT / "synthetic.json"


class ReadinessTest(unittest.TestCase):
    def setUp(self):
        self.report = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def summary(self):
        return dr.validate_report(self.report)

    def cli(self, raw):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "report.json"
            path.write_bytes(raw)
            proc = subprocess.run([sys.executable, str(ROOT / "domain_readiness.py"), str(path)],
                                  capture_output=True, text=True, timeout=10)
        return proc.returncode, json.loads(proc.stdout), proc.stdout

    def test_all_pass(self):
        result = self.summary()
        self.assertEqual(result["outcome"], "passed")
        self.assertEqual(result["required_observations"], 12)

    def test_missing_check(self):
        del self.report["controllers"][0]["checks"]["dns"]
        self.assertEqual(self.summary()["outcome"], "unknown")
        self.assertEqual(self.summary()["missing_checks"], 1)

    def test_missing_evidence(self):
        del self.report["controllers"][0]["checks"]["dns"]["evidence"]
        self.assertEqual(self.summary()["outcome"], "unknown")
        self.assertEqual(self.summary()["unsupported_claims"], 1)

    def test_failure_without_evidence_remains_failure(self):
        self.report["controllers"][0]["checks"]["dns"] = {"status": "fail"}
        self.assertEqual(self.summary()["outcome"], "failed")

    def test_blocked(self):
        self.report["controllers"][0]["checks"]["dns"]["status"] = "blocked"
        self.assertEqual(self.summary()["outcome"], "blocked")

    def test_failed_precedence(self):
        self.report["controllers"][0]["checks"]["dns"]["status"] = "fail"
        self.report["controllers"][1]["checks"]["dns"]["status"] = "blocked"
        self.assertEqual(self.summary()["outcome"], "failed")

    def test_explicit_unknown(self):
        self.report["controllers"][0]["checks"]["dns"]["status"] = "unknown"
        self.assertEqual(self.summary()["outcome"], "unknown")

    def test_wrong_version(self):
        self.report["schema_version"] = True
        with self.assertRaises(dr.InvalidReport):
            self.summary()

    def test_duplicate_controller(self):
        second = self.report["controllers"][1]
        second["name"] = self.report["controllers"][0]["name"].upper()
        with self.assertRaises(dr.InvalidReport):
            self.summary()

    def test_extra_check(self):
        self.report["controllers"][0]["checks"]["unexpected"] = {"status": "pass"}
        with self.assertRaises(dr.InvalidReport):
            self.summary()

    def test_unknown_status(self):
        self.report["controllers"][0]["checks"]["dns"]["status"] = "ok"
        with self.assertRaises(dr.InvalidReport):
            self.summary()

    def test_invalid_evidence(self):
        self.report["controllers"][0]["checks"]["dns"]["evidence"] = "A" * 501
        with self.assertRaises(dr.InvalidReport):
            self.summary()

    def test_empty_controllers(self):
        self.report["controllers"] = []
        with self.assertRaises(dr.InvalidReport):
            self.summary()

    def test_controller_limit(self):
        self.report["controllers"] = [copy.deepcopy(self.report["controllers"][0])] * 65
        with self.assertRaises(dr.InvalidReport):
            self.summary()

    def test_cli_pass_no_data_echo(self):
        code, result, raw = self.cli(FIXTURE.read_bytes())
        self.assertEqual((code, result["outcome"]), (0, "passed"))
        self.assertNotIn("fictional-dc", raw)
        self.assertNotIn("Synthetic DNS", raw)

    def test_cli_missing_exit(self):
        del self.report["controllers"][0]["checks"]["backups"]
        code, result, _ = self.cli(json.dumps(self.report).encode())
        self.assertEqual((code, result["outcome"]), (1, "unknown"))

    def test_cli_duplicate_keys(self):
        code, result, _ = self.cli(b'{"schema_version":1,"schema_version":1}')
        self.assertEqual((code, result["outcome"]), (2, "invalid"))

    def test_cli_malformed(self):
        code, result, _ = self.cli(b'{"private-placeholder":')
        self.assertEqual((code, result["outcome"]), (2, "invalid"))

    def test_cli_size_limit(self):
        code, result, _ = self.cli(b" " * (dr.MAX_BYTES + 1))
        self.assertEqual((code, result["outcome"]), (2, "invalid"))

    def test_cli_invalid_utf8(self):
        code, result, _ = self.cli(b"\xff")
        self.assertEqual((code, result["outcome"]), (2, "invalid"))

    def test_cli_rejects_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            proc = subprocess.run([sys.executable, str(ROOT / "domain_readiness.py"), temp],
                                  capture_output=True, text=True, timeout=5)
        self.assertEqual((proc.returncode, json.loads(proc.stdout)["outcome"]), (2, "invalid"))

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO not available")
    def test_cli_rejects_fifo_without_blocking(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "report.fifo"
            os.mkfifo(path)
            proc = subprocess.run([sys.executable, str(ROOT / "domain_readiness.py"), str(path)],
                                  capture_output=True, text=True, timeout=5)
        self.assertEqual((proc.returncode, json.loads(proc.stdout)["outcome"]), (2, "invalid"))

    @unittest.skipUnless(hasattr(os, "symlink"), "symlink not available")
    def test_cli_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "link.json"
            try:
                path.symlink_to(FIXTURE)
            except OSError:
                self.skipTest("symlink permission not available")
            proc = subprocess.run([sys.executable, str(ROOT / "domain_readiness.py"), str(path)],
                                  capture_output=True, text=True, timeout=5)
        self.assertEqual((proc.returncode, json.loads(proc.stdout)["outcome"]), (2, "invalid"))


if __name__ == "__main__":
    unittest.main()
