# Flaky Test Detective

[![CI](https://github.com/Riasat87/flaky-test-detective/actions/workflows/ci.yml/badge.svg)](https://github.com/Riasat87/flaky-test-detective/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)

Flaky tests quietly destroy trust in a CI pipeline: the build goes red,
someone clicks "re-run", and real bugs slip through. **Flaky Test
Detective** compares JUnit XML reports from several CI runs and tells you
exactly which tests flip between pass and fail — ranked by a flakiness
score, with pass rate and average duration.

Works with reports from **pytest, Selenium, Appium, JUnit, TestNG** and
any other runner that emits JUnit XML. Python standard library only.

## Quick start

```bash
git clone https://github.com/Riasat87/flaky-test-detective.git
cd flaky-test-detective

PYTHONPATH=src python -m flaky_test_detective analyze "examples/run-*.xml"
```

```text
Analysed 3 report file(s), 4 unique test(s).
Flaky: 2 | Always failing: 0

CLASS           FLAKY  PASS% RUNS  TEST
flaky            0.67    67%    3  SearchTests::test_filter_by_price
flaky            0.67    67%    3  LoginTests::test_valid_login
stable           0.00   100%    3  CartTests::test_checkout_total
stable           0.00   100%    3  LoginTests::test_locked_account

Fix these first (highest flakiness):
  - SearchTests::test_filter_by_price
  - LoginTests::test_valid_login
```

Optional install (adds the `flaky-test-detective` command):

```bash
pip install -e .
flaky-test-detective analyze "reports/*.xml" --format markdown
```

## How it classifies tests

| Class | Meaning |
| --- | --- |
| `stable` | Passed in every decided run |
| `flaky` | Passed in some runs, failed/errored in others |
| `always_failing` | Never passed — a real bug or broken test, not flakiness |
| `skipped` | Never produced a verdict |

**Flakiness score** ranges from `0.0` (always the same result) to `1.0`
(passes and fails equally often — a coin flip). Skipped runs are excluded
from the pass rate so a frequently skipped test cannot hide.

## Use it as a CI gate

Exit codes: `0` within budget, `1` too many flaky tests, `2` bad input.

```bash
# Fail the build if more than 2 flaky tests exist
PYTHONPATH=src python -m flaky_test_detective analyze "reports/*.xml" --max-flaky 2
```

Generate the input reports with pytest:

```bash
pytest --junitxml=reports/run-$GITHUB_RUN_NUMBER.xml
```

## Safety details

- Report files larger than 10 MB are refused instead of hanging the job.
- A malformed duration never discards a test verdict.
- The same file passed twice (directly and via glob) is counted once.
- Invalid XML fails loudly with exit code `2`, never silently as "0 tests".

## Run the tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Project structure

```text
src/flaky_test_detective/
  analyzer.py   # JUnit parsing, aggregation, scoring, report renderers
  cli.py        # argparse CLI with glob support and CI exit codes
tests/          # unittest suite (also runs under pytest)
examples/       # three sample CI run reports with two flaky tests
```

## Author

**Riasat Ali** — SQA Automation / Associate QA Engineer
(Selenium, Appium, Postman/REST, JMeter).
GitHub: [@Riasat87](https://github.com/Riasat87) ·
LinkedIn: [riasat-nazir](https://www.linkedin.com/in/riasat-nazir)

## License

MIT — see [LICENSE](LICENSE).
