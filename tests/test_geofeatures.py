"""Hydrography and infrastructure helpers operate on supplied attributes."""
from __future__ import annotations

import pytest

from gsvi.geofeatures import (
    classify_hydrography,
    coastline_from_land,
    filter_min_order,
    river_width_by_order,
    road_widths,
    select_roads,
)


def _geodataframes():
    gpd = pytest.importorskip("geopandas")
    from shapely.geometry import LineString, Point, Polygon

    rivers = gpd.GeoDataFrame(
        {"name": ["A", "B", "C"], "order": [5, 3, 1]},
        geometry=[LineString([(0, 0), (1, 1)]), LineString([(0, 1), (1, 2)]),
                  LineString([(1, 0), (2, 1)])],
        crs="EPSG:4326",
    )
    lakes = gpd.GeoDataFrame(
        {"kind": ["lake", "reservoir"]},
        geometry=[Polygon([(0, 0), (1, 0), (1, 1), (0, 1)]),
                  Polygon([(2, 2), (3, 2), (3, 3), (2, 3)])],
        crs="EPSG:4326",
    )
    land = gpd.GeoDataFrame(
        {"name": ["island"]},
        geometry=[Polygon([(0, 0), (2, 0), (2, 2), (0, 2)])],
        crs="EPSG:4326",
    )
    roads = gpd.GeoDataFrame(
        {"class": ["motorway", "primary", "service"]},
        geometry=[LineString([(0, 0), (2, 0)]), LineString([(0, 1), (2, 1)]),
                  LineString([(0, 2), (2, 2)])],
        crs="EPSG:4326",
    )
    return rivers, lakes, land, roads


def test_classify_hydrography_by_attribute_or_geometry():
    rivers, lakes, _, _ = _geodataframes()
    by_geometry = classify_hydrography(rivers)
    assert by_geometry["source"] == "geometry-type"
    assert by_geometry["counts"]["LineString"] == 3
    by_attribute = classify_hydrography(lakes, kind_column="kind")
    assert by_attribute["source"] == "kind"
    assert by_attribute["counts"]["lake"] == 1
    assert by_attribute["counts"]["reservoir"] == 1


def test_river_widths_increase_with_order_and_filter():
    result = river_width_by_order([1, 3, 5])
    widths = result["width_pt"]
    assert widths[0] < widths[1] < widths[2]
    assert widths[-1] <= 4.0
    rivers, _, _, _ = _geodataframes()
    major = filter_min_order(rivers, "order", 3)
    assert list(major["name"]) == ["A", "B"]


def test_coastline_is_derived_and_labelled():
    _, _, land, _ = _geodataframes()
    coast = coastline_from_land(land)
    assert len(coast) == 1
    assert "not an official coastline" in coast.attrs["gsvi_note"]
    assert coast.geometry.geom_type.iloc[0] in ("LineString", "MultiLineString")


def test_road_widths_and_selection():
    result = road_widths(["motorway", "primary", "service"])
    assert result["width_pt"][0] > result["width_pt"][1] > 0
    assert result["unknown_classes"] == ["service"]
    _, _, _, roads = _geodataframes()
    selected = select_roads(roads, "class", ["motorway", "primary"])
    assert len(selected) == 2
    with pytest.raises(KeyError):
        select_roads(roads, "missing", ["motorway"])
