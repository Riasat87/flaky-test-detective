# Flaky Test Detective

Every automation tester knows this test: it passes, then fails, then passes
again with no code change in between. After a few rounds of clicking re-run,
nobody trusts the pipeline anymore.

One test report cannot tell you a test is flaky. You need the same test
across several runs. This tool reads JUnit XML reports from multiple CI runs
(pytest, Selenium, Appium, JUnit and TestNG all produce this format) and
works out which tests keep flipping between pass and fail.

## Try it

```bash
git clone https://github.com/Riasat87/flaky-test-detective.git
cd flaky-test-detective

PYTHONPATH=src python -m flaky_test_detective analyze "examples/run-*.xml"
```

The examples folder has three sample runs. Two tests flip in them:

```
Analysed 3 report file(s), 4 unique test(s).
Flaky: 2 | Always failing: 0

CLASS           FLAKY  PASS% RUNS  TEST
flaky            0.67    67%    3  SearchTests::test_filter_by_price
flaky            0.67    67%    3  LoginTests::test_valid_login
stable           0.00   100%    3  CartTests::test_checkout_total
stable           0.00   100%    3  LoginTests::test_locked_account
```

## How the score works

Flakiness goes from 0.0 to 1.0. A test that always passes or always fails
scores 0. A test that passes half the time and fails half the time scores
1.0 — a coin flip, the worst kind. Skipped runs do not count towards the
pass rate, otherwise a test that is skipped most of the time could look
healthy.

Tests are grouped into four classes: `stable`, `flaky`, `always_failing`
(never passed, so probably a real bug, not flakiness) and `skipped`.
Average duration is tracked too, because a slow flaky test costs more than
a fast one.

## In CI

```bash
pytest --junitxml=reports/run-$GITHUB_RUN_NUMBER.xml
PYTHONPATH=src python -m flaky_test_detective analyze "reports/*.xml" --max-flaky 2
```

Exit code 1 when the number of flaky tests is above the budget you set, so
the build can fail on it. `--format json` and `--format markdown` are there
if you want the report in a pull request.

## Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

Standard library only, Python 3.10+.

## Notes

- Reports bigger than 10 MB are refused. That is deliberate, a report that
  large usually means something else went wrong.
- Passing the same file twice does not count it as two runs.
- Still to do: read pytest's JSON report format as well, and show which run
  a test first started flipping in.

MIT license.

More on regression and flaky tests at [QA Developer Daily](https://qadeveloperdaily.com/articles/smoke-vs-sanity-vs-regression-testing), where I write daily QA notes for freshers.
