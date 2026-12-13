#!/usr/bin/env python3
"""Public Shotfoil entry point. No pip dependencies."""
import sys

if __name__ == "__main__":
    if sys.version_info < (3, 10):
        raise SystemExit("Shotfoil needs Python 3.10 or newer.")
    from rushes.cli import main
    main()
