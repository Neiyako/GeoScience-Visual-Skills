#!/usr/bin/env python3
"""Design preset exporter CLI wrapper."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gsvi.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["preset", *sys.argv[1:]]))
