"""Cartographic furniture: scale bars, north arrows, insets, degree formatting."""
from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np

from .presets import Preset, load_preset


def _p(preset: Preset | str) -> Preset:
    return preset if isinstance(preset, Preset) else load_preset(preset)


def nice_number(value: float) -> float:
    """Round a positive value to 1, 2, 2.5 or 5 times a power of ten."""
    if value <= 0 or not math.isfinite(value):
        return 1.0
    exponent = math.floor(math.log10(value))
    fraction = value / 10 ** exponent
    for candidate in (1.0, 2.0, 2.5, 5.0, 10.0):
        if fraction <= candidate:
            return candidate * 10 ** exponent
    return 10 ** (exponent + 1)


def fmt_lon(value: float, decimals: int = 1) -> str:
    value = float(value)
    if abs(value) < 1e-9:
        return "0°"
    hemisphere = "E" if value > 0 else "W"
    text = f"{abs(value):.{decimals}f}".rstrip("0").rstrip(".")
    return f"{text}°{hemisphere}"


def fmt_lat(value: float, decimals: int = 1) -> str:
    value = float(value)
    if abs(value) < 1e-9:
        return "0°"
    hemisphere = "N" if value > 0 else "S"
    text = f"{abs(value):.{decimals}f}".rstrip("0").rstrip(".")
    return f"{text}°{hemisphere}"


def fmt_lonlat(lon: float, lat: float, decimals: int = 1) -> str:
    return f"({fmt_lon(lon, decimals)}, {fmt_lat(lat, decimals)})"


def _ground_width_m(ax, at_fraction: float = 0.5) -> float:
    """True ground width across the projected axes at a vertical fraction.

    Using the lon/lat bounding box overestimates the width of a projected map
    (the box corners are outside the visible neatline). Transform the actual
    projected x-limits back to lon/lat at the bar's latitude and measure the
    geodesic distance there.
    """
    from cartopy import crs as ccrs
    from pyproj import Geod

    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    y = y0 + float(np.clip(at_fraction, 0.0, 1.0)) * (y1 - y0)
    geodetic = ccrs.PlateCarree()
    try:
        lon0, lat0 = geodetic.transform_point(x0, y, ax.projection)
        lon1, lat1 = geodetic.transform_point(x1, y, ax.projection)
    except Exception:
        lon0, lon1, lat0, lat1 = ax.get_extent(geodetic)
        lat0 = lat1 = (lat0 + lat1) / 2
    if abs(lon1 - lon0) >= 359.9:
        return float(40075017 * math.cos(math.radians((lat0 + lat1) / 2)))
    geod = Geod(ellps="WGS84")
    _, _, distance = geod.inv(lon0, lat0, lon1, lat1)
    return float(abs(distance))


def scale_bar(
    ax,
    length_km: float | None = None,
    *,
    location: tuple[float, float] = (0.07, 0.07),
    height: float = 0.012,
    segments: int = 4,
    color: tuple[str, str] = ("#1a1a1a", "#ffffff"),
    text_color: str | None = None,
    preset: Preset | str = "cartography",
    label: bool = True,
    linewidth: float = 0.5,
):
    """Draw a segmented scale bar on a Cartopy GeoAxes.

    The bar length is computed from the map's true ground width at the central
    latitude; it is drawn in axes coordinates, so it stays put on layout changes.
    Polar and dateline-crossing maps need manual verification.
    """
    p = _p(preset)
    from matplotlib.patches import Rectangle

    ground_width = _ground_width_m(ax, at_fraction=location[1])
    if length_km is None:
        length_km = nice_number(ground_width / 1000 * 0.22)
    frac = (length_km * 1000) / ground_width
    x0, y0 = location
    text_color = text_color or p.raw.get("ink", {}).get("primary", "#1a1a1a")
    seg_w = frac / max(segments, 1)
    for i in range(segments):
        ax.add_patch(
            Rectangle(
                (x0 + i * seg_w, y0),
                seg_w,
                height,
                transform=ax.transAxes,
                facecolor=color[i % 2],
                edgecolor=text_color,
                linewidth=linewidth,
                zorder=20,
                clip_on=False,
            )
        )
    if label:
        ax.text(
            x0 + frac / 2,
            y0 + height + 0.006,
            f"{length_km:g} km",
            transform=ax.transAxes,
            ha="center",
            va="bottom",
            fontsize=p.raw["font"]["tick_size"],
            color=text_color,
            zorder=21,
        )
    return {"length_km": length_km, "fraction": frac, "x0": x0, "y0": y0}


def north_arrow(
    ax,
    *,
    location: tuple[float, float] = (0.93, 0.88),
    size: float = 0.055,
    color: str | None = None,
    preset: Preset | str = "cartography",
    rotation_deg: float = 0.0,
    label: str = "N",
):
    """Draw a compact north arrow in axes coordinates.

    Only meaningful when the map is north-up; do not add it to rotated or
    polar projections without checking orientation.
    """
    from matplotlib.patches import FancyArrowPatch

    p = _p(preset)
    color = color or p.raw.get("ink", {}).get("primary", "#1a1a1a")
    x, y = location
    arrow = FancyArrowPatch(
        (x, y),
        (x, y + size),
        transform=ax.transAxes,
        arrowstyle="-|>",
        mutation_scale=10,
        linewidth=0.8,
        color=color,
        zorder=20,
        clip_on=False,
    )
    if rotation_deg:
        from matplotlib.transforms import Affine2D

        arrow.set_transform(Affine2D().rotate_deg_around(x, y, rotation_deg) + ax.transAxes)
    ax.add_patch(arrow)
    ax.text(
        x,
        y + size + 0.012,
        label,
        transform=ax.transAxes,
        ha="center",
        va="bottom",
        fontsize=p.raw["font"]["tick_size"] + 0.5,
        fontweight="bold",
        color=color,
        zorder=21,
    )
    return arrow


def study_area_box(ax, extent: Sequence[float], *, color: str | None = None,
                   linewidth: float = 0.9, preset: Preset | str = "cartography"):
    """Draw a lon/lat study-area rectangle on a GeoAxes."""
    from matplotlib.patches import Rectangle
    from cartopy import crs as ccrs

    p = _p(preset)
    color = color or p.raw.get("map", {}).get("highlight", "#b5483a")
    lon0, lon1, lat0, lat1 = extent
    patch = Rectangle(
        (lon0, lat0),
        lon1 - lon0,
        lat1 - lat0,
        fill=False,
        edgecolor=color,
        linewidth=linewidth,
        transform=ccrs.PlateCarree(),
        zorder=18,
    )
    ax.add_patch(patch)
    return patch


def add_locator_inset(
    fig,
    parent_ax,
    *,
    study_extent: Sequence[float],
    loc: str = "lower left",
    width: float = 0.30,
    height: float = 0.30,
    pad: float = 0.02,
    projection=None,
    extent: Sequence[float] | None = None,
    scale: str = "110m",
    land: str | None = None,
    water: str | None = None,
    boundary: str | None = None,
    land_geometry=None,
    preset: Preset | str = "cartography",
):
    """Add a locator inset with a study-area box.

    ``width`` and ``height`` are fractions of the parent axes box. ``extent``
    defaults to a padded study area; pass a continental/global extent for a
    locator map. Pass ``land_geometry`` (a shapely geometry in lon/lat) to draw
    a synthetic landmass and avoid Natural Earth downloads entirely.
    """
    from cartopy import crs as ccrs
    from matplotlib.patches import Rectangle

    p = _p(preset)
    map_cfg = p.raw.get("map", {})
    land = land or map_cfg.get("land", "#f2efe9")
    water = water or map_cfg.get("water", "#dce8ee")
    boundary = boundary or map_cfg.get("boundary", "#8c8c8c")
    lon0, lon1, lat0, lat1 = study_extent
    if projection is None:
        projection = ccrs.PlateCarree()
    if extent is None:
        dx, dy = (lon1 - lon0) * 1.8 + 2, (lat1 - lat0) * 1.8 + 2
        extent = [lon0 - dx, lon1 + dx, lat0 - dy, lat1 + dy]

    pos = parent_ax.get_position()
    w = pos.width * width
    h = pos.height * height
    vertical = "lower" if "lower" in loc else "upper"
    horizontal = "left" if "left" in loc else "right"
    x = pos.x0 + pad * pos.width if horizontal == "left" else pos.x1 - w - pad * pos.width
    y = pos.y0 + pad * pos.height if vertical == "lower" else pos.y1 - h - pad * pos.height
    iax = fig.add_axes([x, y, w, h], projection=projection)
    iax.set_facecolor(water)
    iax.set_extent(extent, crs=ccrs.PlateCarree())
    if land_geometry is not None:
        iax.add_geometries(
            [land_geometry], crs=ccrs.PlateCarree(), facecolor=land,
            edgecolor=boundary, linewidth=0.4, zorder=1,
        )
    else:
        from cartopy import feature as cfeature

        iax.add_feature(cfeature.LAND.with_scale(scale), facecolor=land,
                        edgecolor="none", zorder=1)
        iax.add_feature(cfeature.BORDERS.with_scale(scale), edgecolor=boundary,
                        linewidth=0.3, zorder=2)
        iax.add_feature(cfeature.COASTLINE.with_scale(scale), edgecolor=boundary,
                        linewidth=0.3, zorder=2)
    iax.add_patch(
        Rectangle(
            (lon0, lat0), lon1 - lon0, lat1 - lat0,
            fill=False, edgecolor=map_cfg.get("highlight", "#b5483a"),
            linewidth=0.9, transform=ccrs.PlateCarree(), zorder=5,
        )
    )
    iax.spines["geo"].set_linewidth(0.5)
    iax.spines["geo"].set_edgecolor(p.raw.get("axes", {}).get("edgecolor", "#1a1a1a"))
    iax.set_xticks([])
    iax.set_yticks([])
    return iax
