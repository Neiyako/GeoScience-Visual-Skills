"""Visual-regression primitives."""
from __future__ import annotations

import numpy as np
from PIL import Image

from gsvi.regression import capture_baseline, compare_dirs, compare_images, dhash, hamming


def _save(path, array):
    Image.fromarray(array.astype(np.uint8)).save(path)
    return path


def test_identical_images_pass(tmp_path):
    rng = np.random.default_rng(3)
    array = rng.integers(0, 255, (300, 400, 3), dtype=np.uint8)
    a = _save(tmp_path / "a.png", array)
    b = _save(tmp_path / "b.png", array.copy())
    result = compare_images(a, b)
    assert result["verdict"] == "PASS"
    assert result["ssim"] == 1.0
    assert result["dhash_distance"] == 0


def test_inverted_image_fails(tmp_path):
    rng = np.random.default_rng(4)
    array = rng.integers(0, 255, (300, 400, 3), dtype=np.uint8)
    a = _save(tmp_path / "a.png", array)
    b = _save(tmp_path / "b.png", 255 - array)
    assert compare_images(a, b)["verdict"] == "FAIL"


def test_missing_file_fails(tmp_path):
    a = _save(tmp_path / "a.png", np.zeros((20, 20, 3), dtype=np.uint8))
    result = compare_images(a, tmp_path / "missing.png")
    assert result["verdict"] == "FAIL"
    assert "missing file" in result["error"]


def test_dhash_distance_bounds(tmp_path):
    rng = np.random.default_rng(5)
    a = _save(tmp_path / "a.png", rng.integers(0, 255, (64, 64, 3), dtype=np.uint8))
    b = _save(tmp_path / "b.png", rng.integers(0, 255, (64, 64, 3), dtype=np.uint8))
    assert 0 <= hamming(dhash(a), dhash(b)) <= 64


def test_capture_and_compare_dirs(tmp_path):
    source = tmp_path / "source"
    baseline = tmp_path / "baseline"
    source.mkdir()
    _save(source / "one.png", np.full((50, 50, 3), 120, dtype=np.uint8))
    capture = capture_baseline(source, baseline)
    assert len(capture["copied"]) == 1
    report = compare_dirs(baseline, source)
    assert report["count"] == 1
    assert report["comparisons"][0]["verdict"] == "PASS"
    assert report["verdict"] == "PASS"


def test_compare_dirs_exclude(tmp_path):
    baseline = tmp_path / "baseline"
    current = tmp_path / "current"
    (baseline / "output").mkdir(parents=True)
    (current / "output").mkdir(parents=True)
    (current / "real" / "output").mkdir(parents=True)
    array = np.full((40, 40, 3), 90, dtype=np.uint8)
    _save(baseline / "output" / "one.png", array)
    _save(current / "output" / "one.png", array.copy())
    _save(current / "real" / "output" / "extra.png", array.copy())
    report = compare_dirs(baseline, current)
    assert report["verdict"] == "PASS"
    assert report["extra_current_images"] == ["real/output/extra.png"]
    excluded = compare_dirs(baseline, current, exclude=("real",))
    assert excluded["verdict"] == "PASS"
    assert excluded["count"] == 1
    assert excluded["extra_current_images"] == []
