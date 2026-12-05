"""Filesystem anchors for the GSVI project.

`GSVI_ROOT` may be set when the package is used from an installed copy.
"""
from __future__ import annotations

import os
from pathlib import Path

_DEFAULT_ROOT = Path(__file__).resolve().parents[2]
ROOT = Path(os.environ.get("GSVI_ROOT", _DEFAULT_ROOT)).resolve()
PRESETS_DIR = ROOT / "design-presets"
PALETTE_CATALOG = ROOT / "palettes" / "catalog.yaml"
ENGINE_REGISTRY = Path(__file__).resolve().parent / "engine_registry.yaml"
DATA_DIR = ROOT / "data"
SKILLS_DIR = ROOT / "skills"
