"""Hydrography and infrastructure attribute helpers.

These functions style and filter authoritative layers that a provider has
already loaded. They do not invent rivers, roads or coastlines: a coastline is
derived from the supplied land polygons and is labelled as such. River order,
road class and names must come from the source attributes.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

import numpy as np

__all__ = [
    "classify_hydrography",
    "river_width_by_order",
    "filter_min_order",
    "coastline_from_land",
    "ROAD_WIDTHS",
    "road_widths",
    "select_roads",
]

ROAD_WIDTHS = {
    "motorway": 2.2,
    "trunk": 1.8,
    "primary": 1.4,
    "secondary": 1.1,
    "tertiary": 0.9,
    "residential": 0.6,
    "track": 0.4,
    "rail": 1.0,
}


def classify_hydrography(frame, *, kind_column: str | None = None) -> dict[str, Any]:
    """Summarise a hydrography layer by geometry type or a kind attribute."""
    import geopandas as gpd

    if not isinstance(frame, gpd.GeoDataFrame):
        raise TypeError("classify_hydrography expects a GeoDataFrame")
    if kind_column and kind_column in frame.columns:
        counts = frame[kind_column].fillna("unknown").astype(str).value_counts()
        source = kind_column
    else:
        counts = frame.geometry.geom_type.value_counts()
        source = "geometry-type"
    return {
        "source": source,
        "counts": {str(key): int(value) for key, value in counts.items()},
        "total": int(len(frame)),
        "has_crs": frame.crs is not None,
    }


def river_width_by_order(
    order: Sequence[float],
    *,
    base: float = 0.35,
    factor: float = 1.35,
    max_width: float = 4.0,
) -> dict[str, Any]:
    """Map Strahler-like river order to a line width in points."""
    values = np.asarray(order, dtype=float)
    values = values[np.isfinite(values)]
    if values.size == 0:
        raise ValueError("river order must contain at least one finite value")
    if (values < 0).any():
        raise ValueError("river order must be non-negative")
    widths = np.minimum(base * factor ** (values - values.min()), max_width)
    return {"order": values, "width_pt": widths,
            "min": float(values.min()), "max": float(values.max())}


def filter_min_order(frame, order_column: str, min_order: float,
                     *, keep_columns: Sequence[str] | None = None):
    """Keep features at or above a river order and optionally drop attributes."""
    if order_column not in frame.columns:
        raise KeyError(f"order column {order_column!r} is absent")
    subset = frame[frame[order_column] >= float(min_order)].copy()
    if keep_columns is not None:
        subset = subset[[column for column in keep_columns
                         if column in subset.columns] + ["geometry"]]
    return subset


def coastline_from_land(land, *, tolerance: float = 0.0):
    """Derive coastline lines from supplied land polygons.

    The result is only as authoritative as the land layer. It must not be
    presented as an official coastline product.
    """
    import geopandas as gpd

    if not isinstance(land, gpd.GeoDataFrame):
        raise TypeError("coastline_from_land expects a GeoDataFrame")
    boundary = land.geometry.boundary
    if tolerance and tolerance > 0:
        boundary = boundary.simplify(tolerance, preserve_topology=True)
    result = gpd.GeoDataFrame({"derived": ["coastline"] * len(boundary)},
                              geometry=boundary.values, crs=land.crs)
    result.attrs["gsvi_note"] = (
        "Derived from supplied land polygons; not an official coastline product.")
    return result


def road_widths(road_class: Sequence[str], *,
                mapping: Mapping[str, float] | None = None) -> dict[str, Any]:
    """Map road class to a stroke width; unknown classes are reported."""
    mapping = dict(mapping or ROAD_WIDTHS)
    widths = []
    unknown = []
    for value in road_class:
        key = str(value).lower()
        if key in mapping:
            widths.append(float(mapping[key]))
        else:
            widths.append(0.5)
            unknown.append(key)
    return {"width_pt": widths, "unknown_classes": sorted(set(unknown))}


def select_roads(frame, class_column: str, allowed: Sequence[str]):
    """Keep only the requested road classes."""
    if class_column not in frame.columns:
        raise KeyError(f"class column {class_column!r} is absent")
    allowed_lower = {str(value).lower() for value in allowed}
    mask = frame[class_column].astype(str).str.lower().isin(allowed_lower)
    return frame[mask].copy()
