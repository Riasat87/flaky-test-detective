import tempfile
import unittest
from pathlib import Path

from flaky_test_detective.analyzer import analyze
from flaky_test_detective.cli import main

RUN_PASS = """<testsuite name="s">
  <testcase classname="LoginTests" name="test_login" time="0.40"/>
  <testcase classname="CartTests" name="test_checkout" time="1.20"/>
  <testcase classname="CartTests" name="test_coupon" time="0.10">
    <failure message="total mismatch"/>
  </testcase>
</testsuite>"""

RUN_FAIL = """<testsuite name="s">
  <testcase classname="LoginTests" name="test_login" time="0.60">
    <failure message="element not found"/>
  </testcase>
  <testcase classname="CartTests" name="test_checkout" time="1.10"/>
  <testcase classname="CartTests" name="test_coupon" time="0.10">
    <failure message="total mismatch"/>
  </testcase>
  <testcase classname="SearchTests" name="test_filters" time="0.00">
    <skipped/>
  </testcase>
</testsuite>"""


class AnalyzerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.run1 = root / "run-1.xml"
        self.run2 = root / "run-2.xml"
        self.run1.write_text(RUN_PASS, encoding="utf-8")
        self.run2.write_text(RUN_FAIL, encoding="utf-8")

    def test_flaky_stable_and_always_failing_classification(self):
        report = analyze([self.run1, self.run2])
        by_id = {t.test_id: t for t in report.tests}
        self.assertEqual(by_id["LoginTests::test_login"].classification, "flaky")
        self.assertEqual(by_id["LoginTests::test_login"].flakiness, 1.0)
        self.assertEqual(by_id["CartTests::test_checkout"].classification, "stable")
        self.assertEqual(by_id["CartTests::test_coupon"].classification, "always_failing")
        self.assertEqual(by_id["SearchTests::test_filters"].classification, "skipped")

    def test_pass_rate_and_average_duration(self):
        report = analyze([self.run1, self.run2])
        login = next(t for t in report.tests if t.test_id.endswith("test_login"))
        self.assertEqual(login.pass_rate, 0.5)
        self.assertEqual(login.avg_seconds, 0.5)

    def test_worst_offender_sorted_first(self):
        report = analyze([self.run1, self.run2])
        self.assertEqual(report.tests[0].classification, "flaky")

    def test_invalid_xml_raises_value_error(self):
        bad = Path(self.tmp.name) / "bad.xml"
        bad.write_text("not xml at all", encoding="utf-8")
        with self.assertRaises(ValueError):
            analyze([bad])

    def test_cli_gate_exit_codes(self):
        files = [str(self.run1), str(self.run2)]
        self.assertEqual(main(["analyze", *files]), 1)               # 1 flaky > 0 allowed
        self.assertEqual(main(["analyze", *files, "--max-flaky", "1"]), 0)
        self.assertEqual(main(["analyze", "missing.xml"]), 2)

    def test_cli_glob_and_duplicate_files_counted_once(self):
        pattern = str(Path(self.tmp.name) / "run-*.xml")
        self.assertEqual(main(["analyze", pattern, str(self.run1), "--max-flaky", "5"]), 0)


if __name__ == "__main__":
    unittest.main()
