"""Scientific QA: data, statistics and geoscience evidence rules."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from gsvi.qa import (
    aggregate,
    audit_statistics,
    inspect_array,
    inspect_dataframe,
    inspect_geo,
    inspect_grid_alignment,
    inspect_raster,
)


def _clean_frame():
    return pd.DataFrame({
        "time": pd.date_range("2020-01-01", periods=40, freq="D"),
        "value": np.linspace(1.0, 2.0, 40),
        "group": ["A", "B"] * 20,
    })


def _status(checks, check_id):
    return next(c.status for c in checks if c.id == check_id)


def test_clean_dataframe_passes_with_units():
    checks = inspect_dataframe(
        _clean_frame(), required_columns=("time", "value"),
        units={"time": "day", "value": "mm", "group": "category"},
        time_column="time",
    )
    assert _status(checks, "scientific.data.shape") == "pass"
    assert _status(checks, "scientific.data.columns") == "pass"
    assert _status(checks, "scientific.data.missing") == "pass"
    assert _status(checks, "scientific.time.order") == "pass"
    assert _status(checks, "scientific.units") == "pass"
    assert aggregate(checks)["verdict"] == "PASS"


def test_missing_required_column_fails():
    frame = _clean_frame().drop(columns=["value"])
    checks = inspect_dataframe(frame, required_columns=("value",))
    assert _status(checks, "scientific.data.columns") == "fail"
    assert aggregate(checks)["verdict"] == "FAIL"


def test_entirely_missing_required_column_fails():
    frame = _clean_frame()
    frame["value"] = np.nan
    checks = inspect_dataframe(frame, required_columns=("value",))
    assert _status(checks, "scientific.data.missing") == "fail"


def test_nonnumeric_declared_column_fails():
    checks = inspect_dataframe(_clean_frame(), numeric_columns=("group",))
    assert _status(checks, "scientific.data.types") == "fail"


def test_constant_and_duplicate_columns_warn():
    frame = _clean_frame()
    frame["constant"] = 1.0
    frame = pd.concat([frame, frame.iloc[[0]]], ignore_index=True)
    checks = inspect_dataframe(frame)
    assert _status(checks, "scientific.data.constant") == "warn"
    assert _status(checks, "scientific.data.duplicates") == "warn"


def test_non_monotonic_time_warns():
    frame = _clean_frame().sample(frac=1.0, random_state=3).reset_index(drop=True)
    checks = inspect_dataframe(frame, time_column="time")
    assert _status(checks, "scientific.time.order") == "warn"


def test_unparseable_time_fails():
    frame = _clean_frame()
    frame["time"] = frame["time"].astype(str)
    frame.loc[0, "time"] = "not-a-date"
    checks = inspect_dataframe(frame, time_column="time")
    assert _status(checks, "scientific.time.order") == "fail"


def test_missing_units_are_insufficient_evidence_not_pass():
    checks = inspect_dataframe(_clean_frame(), require_units=True)
    assert _status(checks, "scientific.units") == "not_run"
    assert aggregate(checks)["verdict"] == "INSUFFICIENT_EVIDENCE"


def test_array_finite_missing_and_range():
    values = np.array([1.0, np.inf, 3.0])
    checks = inspect_array(values, name="test", expected_range=(0, 2))
    assert _status(checks, "scientific.array.finite") == "fail"
    assert _status(checks, "scientific.array.range") == "warn"
    constant = inspect_array([5.0] * 10)
    assert _status(constant, "scientific.array.constant") == "warn"


def test_statistics_sample_size_and_effect_size():
    small = audit_statistics(n=10)
    assert _status(small, "scientific.stats.sample_size") == "warn"
    tiny = audit_statistics(n=3)
    assert _status(tiny, "scientific.stats.sample_size") == "fail"
    good = audit_statistics(n=100)
    assert _status(good, "scientific.stats.sample_size") == "pass"
    no_effect = audit_statistics(n=100, p_value=0.01)
    assert _status(no_effect, "scientific.stats.effect_size") == "warn"


def test_statistics_causal_claim_on_observational_design_fails():
    checks = audit_statistics(design="observational", claim="causal")
    assert _status(checks, "scientific.stats.causal_claim") == "fail"
    compatible = audit_statistics(design="experimental", claim="causal")
    assert _status(compatible, "scientific.stats.causal_claim") == "pass"


def test_statistics_log_scale_and_ci():
    log_bad = audit_statistics(log_scale=True, data_min=0)
    assert _status(log_bad, "scientific.stats.log_scale") == "fail"
    ci_bad = audit_statistics(ci=(10.0, 2.0))
    assert _status(ci_bad, "scientific.stats.ci") == "fail"
    clipped = audit_statistics(norm_range=(-1, 1), data_range=(-2, 2))
    assert _status(clipped, "scientific.stats.color_range") == "warn"


def test_geo_crs_validity_and_provenance():
    gpd = pytest.importorskip("geopandas")
    from shapely.geometry import Polygon

    frame = gpd.GeoDataFrame(
        {"name": ["unit"]},
        geometry=[Polygon([(100, 30), (101, 30), (101, 31), (100, 31)])],
        crs="EPSG:4326",
    )
    checks = inspect_geo(
        frame, expected_crs="EPSG:4326", official=True,
        publisher="Test Bureau", license="CC BY 4.0", scale="1:1 000 000",
    )
    assert _status(checks, "scientific.geo.crs") == "pass"
    assert _status(checks, "scientific.geo.crs_matches") == "pass"
    assert _status(checks, "scientific.geo.geometry_valid") == "pass"
    assert _status(checks, "scientific.geo.lonlat_range") == "pass"
    assert _status(checks, "scientific.geo.boundary_provenance") == "pass"

    official_false = inspect_geo(frame, official=False)
    assert _status(official_false, "scientific.geo.boundary_provenance") == "warn"

    planar = inspect_geo(frame, uses_planar_metrics=True)
    assert _status(planar, "scientific.geo.planar_metrics") == "fail"

    invalid = gpd.GeoDataFrame(
        geometry=[Polygon([(0, 0), (1, 1), (1, 0), (0, 1)])], crs="EPSG:4326")
    invalid_checks = inspect_geo(invalid)
    assert _status(invalid_checks, "scientific.geo.geometry_valid") == "warn"


def test_raster_crs_nodata_resolution_and_orientation():
    rasterio = pytest.importorskip("rasterio")
    transform = rasterio.transform.from_origin(500000, 4500000, 30, 30)
    checks = inspect_raster(
        np.ones((10, 10)), crs="EPSG:32650", transform=transform, nodata=-9999,
        expected_resolution=(30, 30),
    )
    assert _status(checks, "scientific.raster.crs") == "pass"
    assert _status(checks, "scientific.raster.nodata") == "pass"
    assert _status(checks, "scientific.raster.resolution") == "pass"
    assert _status(checks, "scientific.raster.resolution_matches") == "pass"
    assert _status(checks, "scientific.raster.orientation") == "pass"

    empty = inspect_raster(np.full((5, 5), -9999.0), crs="EPSG:32650",
                           transform=transform, nodata=-9999)
    assert _status(empty, "scientific.raster.values") == "fail"

    unknown = inspect_raster(np.ones((5, 5)))
    assert _status(unknown, "scientific.raster.crs") == "fail"
    assert _status(unknown, "scientific.raster.resolution") == "not_run"


def test_grid_alignment_detects_shifted_origin():
    rasterio = pytest.importorskip("rasterio")
    a = rasterio.transform.from_origin(500000, 4500000, 30, 30)
    b = rasterio.transform.from_origin(500000, 4500000, 30, 30)
    aligned = inspect_grid_alignment(a, (10, 10), b, (10, 10))
    assert _status(aligned, "scientific.raster.grid") == "pass"

    shifted = rasterio.transform.from_origin(500030, 4500000, 30, 30)
    offset = inspect_grid_alignment(a, (10, 10), shifted, (10, 10))
    assert _status(offset, "scientific.raster.grid") == "warn"
    assert _status(offset, "scientific.raster.shape_match") == "pass"
