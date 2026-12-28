"""Allow ``python -m flaky_test_detective``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
