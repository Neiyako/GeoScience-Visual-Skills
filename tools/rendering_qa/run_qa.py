#!/usr/bin/env python3
"""Rendering QA CLI wrapper."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gsvi.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["qa", *sys.argv[1:]]))
