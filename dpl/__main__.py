"""Module entry point for `python3 -m dpl`."""

import sys

from dpl.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
