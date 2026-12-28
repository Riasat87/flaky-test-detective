"""Command line interface.

Exit codes: 0 = no flaky test above the threshold,
1 = flaky tests found (CI gate), 2 = input could not be read.
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

from .analyzer import analyze, render_markdown, render_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="flaky-test-detective",
        description="Find flaky tests by comparing JUnit XML reports across CI runs.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    cmd = sub.add_parser("analyze", help="Analyse one or more JUnit XML report files")
    cmd.add_argument(
        "reports", nargs="+",
        help="JUnit XML files or glob patterns, e.g. 'reports/run-*.xml'",
    )
    cmd.add_argument(
        "--format", choices=["text", "json", "markdown"], default="text",
        help="Report format (default: text)",
    )
    cmd.add_argument(
        "--max-flaky", type=int, default=0,
        help="Allowed number of flaky tests before exit code 1 (default: 0)",
    )
    cmd.add_argument("--output", help="Write the report to this file instead of stdout")
    return parser


def _expand(patterns: list[str]) -> list[str]:
    files: list[str] = []
    for pattern in patterns:
        matched = sorted(glob.glob(pattern))
        files.extend(matched if matched else [pattern])
    # De-duplicate while keeping order, so a file passed twice is not
    # counted as two CI runs.
    return list(dict.fromkeys(files))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    files = _expand(args.reports)
    try:
        report = analyze(files)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    if args.format == "json":
        text = json.dumps(report.to_dict(), indent=2)
    elif args.format == "markdown":
        text = render_markdown(report)
    else:
        text = render_text(report)

    if args.output:
        try:
            Path(args.output).write_text(text + "\n", encoding="utf-8")
        except OSError as error:
            print(f"Error: could not write report: {error}", file=sys.stderr)
            return 2
        print(f"Report written to {args.output}")
    else:
        print(text)
    return 1 if len(report.flaky) > args.max_flaky else 0


if __name__ == "__main__":
    raise SystemExit(main())
