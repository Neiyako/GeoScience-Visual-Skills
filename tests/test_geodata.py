"""Geodata providers: CRS policy, provenance, repair, clipping, raster ops."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pytest

from gsvi.geodata import (
    DependencyUnavailable,
    RasterLayer,
    VectorLayer,
    checksum,
    read_raster,
    read_vector,
)


def _vector_path(tmp_path):
    gpd = pytest.importorskip("geopandas")
    from shapely.geometry import Polygon

    frame = gpd.GeoDataFrame(
        {"name": ["west", "east"], "value": [1.0, 2.0]},
        geometry=[
            Polygon([(100, 30), (101, 30), (101, 31), (100, 31)]),
            Polygon([(101, 30), (102, 30), (102, 31), (101, 31)]),
        ],
        crs="EPSG:4326",
    )
    path = tmp_path / "units.gpkg"
    frame.to_file(path, driver="GPKG")
    return path


def _raster_path(tmp_path):
    rasterio = pytest.importorskip("rasterio")
    from rasterio.transform import from_origin

    path = tmp_path / "dem.tif"
    with rasterio.open(
        path, "w", driver="GTiff", height=20, width=30, count=1,
        dtype="float32", crs="EPSG:32650",
        transform=from_origin(500000, 4500000, 30, 30), nodata=-9999,
    ) as destination:
        destination.write(
            np.arange(600, dtype="float32").reshape(20, 30), 1)
    return path


def test_read_vector_records_provenance_and_crs(tmp_path):
    path = _vector_path(tmp_path)
    layer = read_vector(path)
    assert isinstance(layer, VectorLayer)
    assert layer.provenance["features"] == 2
    assert layer.provenance["crs"] == "EPSG:4326"
    assert layer.provenance["format"] == "GPKG"
    assert layer.provenance["sha256"] == checksum(path)
    assert len(layer.provenance["bounds"]) == 4
    statuses = {c.id: c.status for c in layer.checks()}
    assert statuses["scientific.geo.crs"] == "pass"
    assert statuses["scientific.geo.geometry_valid"] == "pass"


def test_read_vector_reprojects_and_clips(tmp_path):
    path = _vector_path(tmp_path)
    projected = read_vector(path, target_crs="EPSG:3857")
    assert "3857" in str(projected.crs)
    clipped = read_vector(path, bbox=(100, 30, 100.9, 31))
    assert len(clipped.frame) == 1
    assert any(issue["code"] == "clipped" for issue in clipped.issues)


def test_read_vector_repairs_invalid_geometry(tmp_path):
    gpd = pytest.importorskip("geopandas")
    from shapely.geometry import Polygon

    invalid = gpd.GeoDataFrame(
        {"name": ["bowtie"]},
        geometry=[Polygon([(0, 0), (1, 1), (1, 0), (0, 1)])],
        crs="EPSG:4326")
    path = tmp_path / "invalid.geojson"
    invalid.to_file(path, driver="GeoJSON")
    repaired = read_vector(path, repair=True)
    assert any(issue["code"] == "geometry-repaired" for issue in repaired.issues)
    assert bool(repaired.frame.geometry.is_valid.all())


def test_read_vector_rejects_unknown_format_and_missing_file(tmp_path):
    unknown = tmp_path / "file.xyz"
    unknown.write_text("not a vector", encoding="utf-8")
    with pytest.raises(ValueError):
        read_vector(unknown)
    with pytest.raises(FileNotFoundError):
        read_vector(tmp_path / "missing.geojson")


def test_geoparquet_missing_pyarrow_is_reported(tmp_path):
    if importlib.util.find_spec("pyarrow") is not None:
        pytest.skip("pyarrow is installed; missing-dependency path not applicable")
    path = tmp_path / "layer.parquet"
    path.write_bytes(b"not a parquet file")
    with pytest.raises(DependencyUnavailable):
        read_vector(path)


def test_write_vector_roundtrip(tmp_path):
    layer = read_vector(_vector_path(tmp_path))
    output = tmp_path / "out.geojson"
    layer.write(output)
    again = read_vector(output)
    assert len(again.frame) == len(layer.frame)
    assert again.provenance["format"] == "GeoJSON"


def test_read_raster_records_transform_nodata_and_checks(tmp_path):
    path = _raster_path(tmp_path)
    layer = read_raster(path)
    assert isinstance(layer, RasterLayer)
    assert layer.resolution() == (30.0, 30.0)
    assert layer.nodata == -9999.0
    assert layer.provenance["sha256"] == checksum(path)
    statuses = {c.id: c.status for c in layer.checks()}
    assert statuses["scientific.raster.crs"] == "pass"
    assert statuses["scientific.raster.nodata"] == "pass"
    assert statuses["scientific.raster.orientation"] == "pass"
    assert "scientific.raster.resolution_matches" not in statuses


def test_raster_hillshade_clip_and_reproject(tmp_path):
    layer = read_raster(_raster_path(tmp_path))
    shade = layer.hillshade(multidirectional=True)
    assert shade.shape == layer.values.shape
    assert float(shade.min()) >= 0.0 and float(shade.max()) <= 1.0
    clipped = layer.clip((500000, 4499700, 500900, 4500000))
    assert clipped.values.shape[0] < layer.values.shape[0]
    projected = layer.to_crs("EPSG:3857")
    assert "3857" in str(projected.crs)
    assert projected.values.shape == layer.values.shape


def test_raster_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_raster(tmp_path / "missing.tif")
