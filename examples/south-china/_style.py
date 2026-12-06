"""Warm palette shared by the South China example series.

The sequential and terrain ramps are registered GSVI palettes
(``palettes/catalog.yaml``), so the figures exercise the skill palette system
rather than local colour literals.
"""
from __future__ import annotations

from gsvi.palettes import to_cmap

PAPER = "#fffaf0"
INK = "#2b2118"
MUTED = "#6f6152"
BAND = "#f6efe2"

# 四省区使用四种明度与饱和度都拉开的暖色，避免灰度接近。
PROVINCE_COLORS = ["#E9B44C", "#D9782E", "#A93F27", "#F0C98C"]
WATER = "#cfe2e6"
RIVER = "#a45533"
LAKE = "#f6dda8"

# 深绛、朱红、琥珀、赭褐：四条高饱和暖色强调线。
ACCENTS = ["#B51F4A", "#F04E2A", "#F59A1C", "#8A2B1C"]

TEMPERATURE_CMAP = to_cmap("gsvi-sunrise")
PRECIP_CMAP = to_cmap("gsvi-amber")
TERRACOTTA_CMAP = to_cmap("gsvi-terracotta")
SLOPE_CMAP = to_cmap("gsvi-ember")
HYPSOMETRIC_CMAP = to_cmap("gsvi-warm-terrain")


def hypsometric_tint(z, vmin: float, vmax: float, nan_color: str):
    """Custom warm hypsometric tint; NaNs take ``nan_color``."""
    import numpy as np
    from matplotlib.colors import Normalize, to_rgb

    arr = np.asarray(z, dtype=float)
    norm = Normalize(vmin=vmin, vmax=vmax)
    rgb = HYPSOMETRIC_CMAP(norm(np.nan_to_num(arr, nan=vmin)))[..., :3]
    rgb[np.isnan(arr)] = to_rgb(nan_color)
    return rgb
