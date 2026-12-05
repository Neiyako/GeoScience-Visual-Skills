"""GeoScience Visual Intelligence (GSVI) core library.

The package is intentionally plotting-engine agnostic at its core:
colors, palettes, presets, fonts and QA are plain Python + NumPy.
Adapters for Matplotlib, Plotly, ggplot2 and VTK live in dedicated modules.
"""

__version__ = "0.1.0"

from .paths import ROOT, PRESETS_DIR, PALETTE_CATALOG, DATA_DIR  # noqa: F401
