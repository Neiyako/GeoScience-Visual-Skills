"""Engine status chain and real render probes."""
from __future__ import annotations

import os
import sys

import pytest

from gsvi import engines


@pytest.fixture(autouse=True)
def clear_verification_cache():
    engines._VERIFIED.clear()
    yield
    engines._VERIFIED.clear()


def test_status_chain_distinguishes_registered_installed_and_verified():
    chain = engines.status_chain("matplotlib")
    assert chain["registered"] is True
    assert chain["installed"] is True
    assert chain["executable"] is True
    assert chain["verified"] is False
    assert "statistical" in chain["applicable_tasks"]
    assert "publication" in chain["applicable_tasks"]


def test_missing_engine_is_registered_but_not_installed():
    chain = engines.status_chain("pygmt")
    assert chain["registered"] is True
    if chain["status"] == "missing":
        assert chain["installed"] is False
        assert chain["executable"] is False
        assert chain["verified"] is False


def test_matplotlib_render_probe_is_verified(tmp_path):
    result = engines.probe_render("matplotlib", tmp_dir=tmp_path)
    assert result["status"] == "PASS"
    assert result["verified"] is True
    assert result["evidence"]["bytes"] > 1000
    assert engines.status_chain("matplotlib")["verified"] is True


def test_plotly_probe_produces_json(tmp_path):
    if engines.detect(engines.engine_by_id("plotly"))["status"] != "available":
        pytest.skip("plotly is not installed")
    result = engines.probe_render("plotly", tmp_dir=tmp_path)
    assert result["status"] == "PASS"
    assert result["evidence"]["json_bytes"] > 100


@pytest.mark.skipif(
    sys.platform == "win32" and bool(os.environ.get("CI")),
    reason="offscreen VTK is not guaranteed on the Windows CI runner; verify locally",
)
def test_pyvista_probe_produces_an_image(tmp_path):
    if engines.detect(engines.engine_by_id("pyvista"))["status"] != "available":
        pytest.skip("pyvista is not installed")
    result = engines.probe_render("pyvista", tmp_dir=tmp_path)
    assert result["status"] == "PASS"
    assert result["evidence"]["image_shape"]


def test_unsupported_probe_is_not_run_not_pass():
    result = engines.probe_render("rasterio")
    assert result["status"] == "NOT_RUN"
    assert result["verified"] is False


def test_select_engine_ranks_by_capability_and_availability():
    rows = engines.select_engine("statistical", available_only=True)
    assert rows
    ids = {row["id"] for row in rows}
    assert "matplotlib" in ids
    for row in rows:
        assert row["available"] is True
        assert row["matched_capabilities"]

    map_rows = engines.select_engine("map", language="python", available_only=True)
    assert map_rows
    assert all(row["language"] == "python" for row in map_rows)


def test_unknown_task_and_engine_raise():
    with pytest.raises(ValueError):
        engines.select_engine("teleport")
    with pytest.raises(KeyError):
        engines.engine_by_id("does-not-exist")
