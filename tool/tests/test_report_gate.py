"""Tests for report_gate.py. Run: python -m unittest discover -s tests -v"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL_DIR))
import report_gate  # noqa: E402

SAMPLES = TOOL_DIR / "samples"


class GateTests(unittest.TestCase):
    def test_complete_set_is_ready(self):
        r = report_gate.run_gate(SAMPLES / "complete" / "manifest.json")
        self.assertEqual(r.verdict, report_gate.READY)
        self.assertEqual(r.reports_found, 3)
        self.assertEqual(r.findings, [])
        self.assertGreaterEqual(r.checks_run, 5)

    def test_missing_report_holds_and_skips_tieout(self):
        r = report_gate.run_gate(SAMPLES / "missing_report" / "manifest.json")
        self.assertEqual(r.verdict, report_gate.HOLD)
        self.assertEqual(r.checks_run, 0)
        self.assertTrue(any(f.report == "pickup" and f.level == "missing" for f in r.findings))

    def test_segment_mismatch_holds(self):
        r = report_gate.run_gate(SAMPLES / "tieout_mismatch" / "manifest.json")
        self.assertEqual(r.verdict, report_gate.HOLD)
        msgs = " ".join(f.message for f in r.findings if f.level == "tieout")
        self.assertIn("88.00 rooms sold", msgs)
        self.assertIn("10,560.00 room revenue", msgs)

    def test_empty_required_report_holds(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "case"
            shutil.copytree(SAMPLES / "complete", dst)
            (dst / "pickup_2026-12-28.csv").write_text(
                "business_date,stay_date,rooms_on_books,pickup_since_yesterday\n", encoding="utf-8")
            r = report_gate.run_gate(dst / "manifest.json")
            self.assertEqual(r.verdict, report_gate.HOLD)
            self.assertTrue(any("empty" in f.message for f in r.findings))

    def test_wrong_date_holds(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "case"
            shutil.copytree(SAMPLES / "complete", dst)
            p = dst / "segment_mix_2026-12-28.csv"
            p.write_text(p.read_text(encoding="utf-8").replace("2026-12-28,Groups", "2026-12-27,Groups"), encoding="utf-8")
            r = report_gate.run_gate(dst / "manifest.json")
            self.assertEqual(r.verdict, report_gate.HOLD)
            self.assertTrue(any("different date" in f.message for f in r.findings))

    def test_adr_mismatch_holds(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "case"
            shutil.copytree(SAMPLES / "complete", dst)
            p = dst / "manager_flash_2026-12-28.csv"
            p.write_text(p.read_text(encoding="utf-8").replace(",120.00,90.00", ",125.00,90.00"), encoding="utf-8")
            r = report_gate.run_gate(dst / "manifest.json")
            self.assertEqual(r.verdict, report_gate.HOLD)
            self.assertTrue(any(f.message.startswith("ADR is") for f in r.findings))

    def test_optional_report_missing_is_only_a_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "case"
            shutil.copytree(SAMPLES / "complete", dst)
            (dst / "competitor_rates_2026-12-28.csv").unlink()
            r = report_gate.run_gate(dst / "manifest.json")
            self.assertEqual(r.verdict, report_gate.READY)
            self.assertEqual([f.level for f in r.findings], ["warning"])

    def test_command_line_exit_codes_and_json(self):
        script = str(TOOL_DIR / "report_gate.py")
        ok = subprocess.run([sys.executable, script, str(SAMPLES / "complete" / "manifest.json"), "--json"],
                            capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0)
        self.assertEqual(json.loads(ok.stdout)["verdict"], "READY FOR REVIEW")
        hold = subprocess.run([sys.executable, script, str(SAMPLES / "missing_report" / "manifest.json")],
                              capture_output=True, text=True)
        self.assertEqual(hold.returncode, 1)
        self.assertIn("Verdict: HOLD", hold.stdout)
        bad = subprocess.run([sys.executable, script, str(SAMPLES / "does_not_exist.json")],
                             capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)


if __name__ == "__main__":
    unittest.main()
