"""Terrain algorithms: hillshade, slope/aspect, TRI/TPI, profiles, blending.

All functions are NumPy-only (SciPy for interpolation/ﬁlters) so examples can
run without GDAL. Grids are south-to-north (row 0 = southern edge).
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np


def grid_spacing_m(extent: tuple[float, float, float, float], shape: tuple[int, int]) -> tuple[float, float]:
    """Approximate metres per cell for a lon/lat grid."""
    lon0, lon1, lat0, lat1 = extent
    ny, nx = shape
    lat_mid = math.radians((lat0 + lat1) / 2)
    dx = 111320.0 * math.cos(lat_mid) * (lon1 - lon0) / max(nx - 1, 1)
    dy = 110574.0 * (lat1 - lat0) / max(ny - 1, 1)
    return dx, dy


def _fill_nan(elevation: np.ndarray) -> np.ndarray:
    elevation = np.asarray(elevation, dtype=float)
    if np.isnan(elevation).any():
        fill = np.nanmean(elevation)
        elevation = np.where(np.isnan(elevation), fill, elevation)
    return elevation


def hillshade(
    elevation: np.ndarray,
    dx: float = 1.0,
    dy: float = 1.0,
    azimuth: float = 315.0,
    altitude: float = 45.0,
    z_factor: float = 1.0,
    multidirectional: bool = False,
) -> np.ndarray:
    """Hillshade in [0, 1] using the ESRI illumination model.

    For geographic grids pass metres from ``grid_spacing_m``; otherwise the
    z-factor silently absorbs the latitude distortion and the relief lies.
    """
    z = _fill_nan(elevation)
    dzdy, dzdx = np.gradient(z, dy, dx)
    slope = np.arctan(z_factor * np.hypot(dzdx, dzdy))
    aspect = np.arctan2(dzdy, -dzdx)
    zenith = math.radians(90.0 - altitude)

    if multidirectional:
        shades = []
        for az in (225.0, 270.0, 315.0, 360.0):
            az_math = math.radians((360.0 - az + 90.0) % 360.0)
            shade = np.cos(zenith) * np.cos(slope) + np.sin(zenith) * np.sin(slope) * np.cos(az_math - aspect)
            shades.append(np.clip(shade, 0, 1))
        return np.mean(shades, axis=0)

    az_math = math.radians((360.0 - azimuth + 90.0) % 360.0)
    shade = np.cos(zenith) * np.cos(slope) + np.sin(zenith) * np.sin(slope) * np.cos(az_math - aspect)
    return np.clip(shade, 0, 1)


def slope_aspect(
    elevation: np.ndarray,
    dx: float = 1.0,
    dy: float = 1.0,
    z_factor: float = 1.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Slope in degrees and aspect in compass degrees (0=N, clockwise)."""
    z = _fill_nan(elevation)
    dzdy, dzdx = np.gradient(z, dy, dx)
    slope = np.degrees(np.arctan(z_factor * np.hypot(dzdx, dzdy)))
    aspect = (np.degrees(np.arctan2(dzdy, -dzdx)) + 360.0) % 360.0
    aspect[slope < 0.01] = np.nan
    return slope, aspect


def terrain_ruggedness(elevation: np.ndarray) -> np.ndarray:
    """Riley et al. (1999) terrain ruggedness index (cell units)."""
    z = np.pad(_fill_nan(elevation), 1, mode="edge")
    total = np.zeros_like(elevation, dtype=float)
    ny, nx = elevation.shape
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0:
                continue
            neighbour = z[1 + dy:1 + dy + ny, 1 + dx:1 + dx + nx]
            total += (neighbour - elevation) ** 2
    return np.sqrt(total)


def topographic_position_index(elevation: np.ndarray, radius: int = 3) -> np.ndarray:
    from scipy import ndimage

    z = _fill_nan(elevation)
    local_mean = ndimage.uniform_filter(z, size=2 * radius + 1, mode="nearest")
    return z - local_mean


def hypsometric_tint(
    elevation: np.ndarray,
    cmap="gsvi-hypsometric",
    vmin: float | None = None,
    vmax: float | None = None,
    nan_color: str = "#ffffff",
) -> np.ndarray:
    """Map elevation to an RGB array with NaNs shown as ``nan_color``."""
    from matplotlib.colors import Normalize, to_rgb

    from .palettes import to_cmap

    z = np.asarray(elevation, dtype=float)
    norm = Normalize(vmin=vmin if vmin is not None else np.nanmin(z),
                     vmax=vmax if vmax is not None else np.nanmax(z))
    rgb = to_cmap(cmap)(norm(np.nan_to_num(z, nan=norm.vmin)))[..., :3]
    rgb[np.isnan(z)] = to_rgb(nan_color)
    return rgb


def blend_hillshade(rgb: np.ndarray, shade: np.ndarray, alpha: float = 0.5,
                    mode: str = "multiply") -> np.ndarray:
    """Blend a hillshade into an RGB image without changing hue drastically."""
    rgb = np.asarray(rgb, dtype=float)[..., :3]
    shade = np.asarray(shade, dtype=float)
    if shade.shape != rgb.shape[:2]:
        raise ValueError("shade must match the raster's first two dimensions")
    alpha = float(np.clip(alpha, 0, 1))
    shade3 = np.repeat(shade[..., None], 3, axis=-1)
    if mode == "multiply":
        lit = 1.0 - alpha + alpha * shade3
        out = rgb * lit
    elif mode == "overlay":
        out = rgb * (1 - alpha) + rgb * shade3 * alpha
    else:
        raise ValueError("mode must be 'multiply' or 'overlay'")
    return np.clip(out, 0, 1)


def contour_interval(elevation: np.ndarray, target_lines: int = 12) -> float:
    from .cartography import nice_number

    z = np.asarray(elevation, dtype=float)
    span = float(np.nanmax(z) - np.nanmin(z))
    if span <= 0:
        return 1.0
    return float(nice_number(span / max(target_lines, 2)))


def terrain_profile(
    elevation: np.ndarray,
    extent: tuple[float, float, float, float],
    start: tuple[float, float],
    end: tuple[float, float],
    n: int = 300,
) -> dict[str, Any]:
    """Bilinear profile between two lon/lat points, distance in km."""
    from scipy import ndimage

    lon0, lon1, lat0, lat1 = extent
    ny, nx = elevation.shape
    t = np.linspace(0, 1, n)
    lon = start[0] + (end[0] - start[0]) * t
    lat = start[1] + (end[1] - start[1]) * t
    col = (lon - lon0) / (lon1 - lon0) * (nx - 1)
    row = (lat - lat0) / (lat1 - lat0) * (ny - 1)
    z = ndimage.map_coordinates(np.asarray(elevation, dtype=float), [row, col], order=1, mode="nearest")
    # Haversine cumulative distance in km
    radius = 6371.0088
    dlat = np.radians(np.diff(lat))
    dlon = np.radians(np.diff(lon))
    a = np.sin(dlat / 2) ** 2 + np.cos(np.radians(lat[:-1])) * np.cos(np.radians(lat[1:])) * np.sin(dlon / 2) ** 2
    step = 2 * radius * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
    distance = np.concatenate([[0.0], np.cumsum(step)])
    return {"distance_km": distance, "elevation": z, "lon": lon, "lat": lat,
            "start": start, "end": end}


def hypsometric_curve(
    elevation: np.ndarray,
    *,
    bins: int = 50,
    valid_mask: np.ndarray | None = None,
) -> dict[str, Any]:
    """Area–elevation curve for a DEM.

    Returns relative elevation (0 = lowest, 1 = highest) and the fraction of
    valid cells at or above each elevation, so the curve starts at 1 when all
    terrain is above the minimum. Cells failing ``valid_mask`` are excluded.
    """
    z = np.asarray(elevation, dtype=float)
    valid = np.isfinite(z)
    if valid_mask is not None:
        valid &= np.asarray(valid_mask, dtype=bool)
    values = z[valid]
    if values.size == 0:
        raise ValueError("hypsometric_curve needs at least one valid elevation")
    low, high = float(values.min()), float(values.max())
    if high <= low:
        raise ValueError("elevation is constant; the hypsometric curve is undefined")
    edges = np.linspace(low, high, bins + 1)
    counts, _ = np.histogram(values, bins=edges)
    total = int(values.size)
    above = np.cumsum(counts[::-1])[::-1] / total
    centers = (edges[:-1] + edges[1:]) / 2
    relative_elevation = (centers - low) / (high - low)
    integral = float(np.trapezoid(above, relative_elevation)) if hasattr(np, "trapezoid") \
        else float(np.trapz(above, relative_elevation))
    return {
        "elevation": centers,
        "relative_elevation": relative_elevation,
        "area_fraction_above": above,
        "bin_counts": counts,
        "min": low,
        "max": high,
        "valid_cells": total,
        "hypsometric_integral": integral,
    }
