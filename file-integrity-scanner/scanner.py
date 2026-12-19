#!/usr/bin/env python3
"""Entry point: python scanner.py scan|report|duplicates ..."""

import sys

from file_integrity.cli import main

if __name__ == "__main__":
    sys.exit(main())
