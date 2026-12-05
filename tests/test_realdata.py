"""Real-data loaders stay local, offline and minimal."""
from __future__ import annotations

import inspect

import numpy as np
import pytest

from gsvi import realdata


def test_vector_roundtrip(tmp_path):
    gpd = pytest.importorskip("geopandas")
    from shapely.geometry import Point

    frame = gpd.GeoDataFrame(
        {"name": ["a", "b"], "value": [1.5, 2.5]},
        geometry=[Point(116.4, 39.9), Point(121.5, 31.2)],
        crs="EPSG:4326",
    )
    path = tmp_path / "points.geojson"
    assert realdata.write_vector(frame, path) == path
    assert path.exists()

    loaded = realdata.read_vector(path)
    assert len(loaded) == 2
    assert loaded.crs.to_epsg() == 4326
    assert {"name", "value", "geometry"} <= set(loaded.columns)
    assert list(loaded["name"]) == ["a", "b"]


def test_read_hgt_rejects_truncated_tile(tmp_path):
    path = tmp_path / "N45E006.hgt"
    np.array([1, 2], dtype=">i2").tofile(path)
    with pytest.raises(ValueError, match=r"expected 12967201 samples, got 2"):
        realdata.read_hgt(path)


def test_module_has_no_network_download_helpers():
    source = inspect.getsource(realdata)
    assert "urlopen" not in source
    assert "requests" not in source
