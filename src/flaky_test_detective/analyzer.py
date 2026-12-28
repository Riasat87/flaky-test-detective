"""Analyse JUnit XML reports from several CI runs to expose flaky tests.

A flaky test passes sometimes and fails sometimes without any code
change. One report cannot prove flakiness, so this tool aggregates the
same test across many run reports and computes:

- pass rate and outcome counts (pass / fail / error / skipped)
- a flakiness score from 0.0 (always the same result) to 1.0
  (passes and fails equally often)
- a classification: stable, flaky, always_failing, or skipped
- average duration, so slow-and-flaky tests can be fixed first
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

MAX_REPORT_BYTES = 10 * 1024 * 1024  # Refuse absurd inputs instead of hanging.


@dataclass
class TestStats:
    test_id: str
    runs: int = 0
    passes: int = 0
    failures: int = 0
    errors: int = 0
    skipped: int = 0
    total_seconds: float = 0.0

    @property
    def decided(self) -> int:
        """Runs that produced a pass/fail verdict (skips excluded)."""
        return self.passes + self.failures + self.errors

    @property
    def pass_rate(self) -> float:
        return self.passes / self.decided if self.decided else 0.0

    @property
    def flakiness(self) -> float:
        """0.0 = consistent, 1.0 = coin flip between pass and fail."""
        bad = self.failures + self.errors
        if self.passes == 0 or bad == 0:
            return 0.0
        return round(2 * min(self.passes, bad) / (self.passes + bad), 3)

    @property
    def classification(self) -> str:
        if self.decided == 0:
            return "skipped"
        if self.passes and (self.failures or self.errors):
            return "flaky"
        if self.passes:
            return "stable"
        return "always_failing"

    @property
    def avg_seconds(self) -> float:
        return round(self.total_seconds / self.runs, 3) if self.runs else 0.0

    def to_dict(self) -> dict[str, object]:
        return {
            "test": self.test_id,
            "classification": self.classification,
            "runs": self.runs,
            "passes": self.passes,
            "failures": self.failures,
            "errors": self.errors,
            "skipped": self.skipped,
            "pass_rate": round(self.pass_rate, 3),
            "flakiness": self.flakiness,
            "avg_seconds": self.avg_seconds,
        }


@dataclass
class Report:
    tests: list[TestStats] = field(default_factory=list)
    files_read: int = 0

    @property
    def flaky(self) -> list[TestStats]:
        return [t for t in self.tests if t.classification == "flaky"]

    def to_dict(self) -> dict[str, object]:
        return {
            "files_read": self.files_read,
            "total_tests": len(self.tests),
            "flaky_tests": len(self.flaky),
            "always_failing": sum(
                1 for t in self.tests if t.classification == "always_failing"
            ),
            "tests": [t.to_dict() for t in self.tests],
        }


def parse_report(path: str | Path, stats: dict[str, TestStats]) -> None:
    """Merge one JUnit XML file into ``stats``. Raises ValueError on bad input."""
    file_path = Path(path)
    if file_path.stat().st_size > MAX_REPORT_BYTES:
        raise ValueError(f"{file_path}: report larger than 10 MB, refusing to parse")
    try:
        root = ET.parse(file_path).getroot()
    except ET.ParseError as error:
        raise ValueError(f"{file_path}: invalid XML ({error})") from error

    for case in root.iter("testcase"):
        name = case.get("name", "unknown")
        classname = case.get("classname", "")
        test_id = f"{classname}::{name}" if classname else name
        entry = stats.setdefault(test_id, TestStats(test_id=test_id))
        entry.runs += 1
        try:
            entry.total_seconds += float(case.get("time", "0") or 0)
        except ValueError:
            pass  # A broken duration must not lose the verdict.
        if case.find("skipped") is not None:
            entry.skipped += 1
        elif case.find("error") is not None:
            entry.errors += 1
        elif case.find("failure") is not None:
            entry.failures += 1
        else:
            entry.passes += 1


def analyze(paths: list[str | Path]) -> Report:
    """Aggregate every report file, worst offenders first."""
    stats: dict[str, TestStats] = {}
    for path in paths:
        parse_report(path, stats)
    ordered = sorted(
        stats.values(),
        key=lambda t: (t.flakiness, t.failures + t.errors, t.avg_seconds),
        reverse=True,
    )
    return Report(tests=ordered, files_read=len(paths))


def render_text(report: Report) -> str:
    lines = [
        f"Analysed {report.files_read} report file(s), "
        f"{len(report.tests)} unique test(s).",
        f"Flaky: {len(report.flaky)} | Always failing: "
        f"{sum(1 for t in report.tests if t.classification == 'always_failing')}",
        "",
        f"{'CLASS':<15} {'FLAKY':>5} {'PASS%':>6} {'RUNS':>4}  TEST",
    ]
    for t in report.tests:
        lines.append(
            f"{t.classification:<15} {t.flakiness:>5.2f} "
            f"{t.pass_rate * 100:>5.0f}% {t.runs:>4}  {t.test_id}"
        )
    if report.flaky:
        lines += ["", "Fix these first (highest flakiness):"]
        lines += [f"  - {t.test_id}" for t in report.flaky[:5]]
    return "\n".join(lines)


def render_markdown(report: Report) -> str:
    lines = [
        f"Analysed **{report.files_read}** report file(s), "
        f"**{len(report.tests)}** unique test(s). "
        f"Flaky: **{len(report.flaky)}**.",
        "",
        "| Test | Class | Flakiness | Pass rate | Runs | Avg s |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for t in report.tests:
        lines.append(
            f"| `{t.test_id}` | {t.classification} | {t.flakiness:.2f} | "
            f"{t.pass_rate * 100:.0f}% | {t.runs} | {t.avg_seconds} |"
        )
    return "\n".join(lines) + "\n"
