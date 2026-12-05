"""Example suite contracts: coverage, provenance, outputs and QA sidecars."""
from __future__ import annotations

import json
import py_compile

import pytest

STATISTICAL = [
    "01_gradient_bar.py",
    "02_gradient_line.py",
    "03_gradient_scatter.py",
    "04_gradient_violin.py",
    "05_gradient_correlation.py",
    "06_uncertainty_forecast.py",
    "07_taylor_diagram.py",
    "08_hovmoller.py",
    "09_journal_palette_panel.py",
]
CARTOGRAPHY = [
    "01_admin_units.py",
    "02_rivers_lakes.py",
    "03_dem.py",
    "04_hillshade_slope.py",
    "05_precipitation.py",
    "06_temperature_anomaly.py",
    "07_multi_region.py",
    "08_inset_locator.py",
]
TERRAIN = ["01_relief_map.py", "02_slope_aspect.py", "03_profiles.py"]
MULTIDIMENSIONAL = [
    "01_2p5d_terrain.py",
    "02_3d_dem.py",
    "03_isosurface.py",
    "04_volume_rendering.py",
    "05_animation.py",
]
EXCELLENT = ["01_panel_2x2.py", "02_panel_2x3.py"]
BAD = ["01_bad_vs_good.py"]


def _scripts(root, group, names):
    return [root / "examples" / group / name for name in names]


def test_statistical_examples_exist(root):
    for path in _scripts(root, "statistical", STATISTICAL):
        assert path.exists(), path


def test_cartography_examples_exist(root):
    for path in _scripts(root, "cartography", CARTOGRAPHY):
        assert path.exists(), path


def test_terrain_examples_exist(root):
    for path in _scripts(root, "terrain", TERRAIN):
        assert path.exists(), path


def test_multidimensional_examples_exist(root):
    for path in _scripts(root, "multidimensional", MULTIDIMENSIONAL):
        assert path.exists(), path


@pytest.mark.parametrize("group,names", [
    ("statistical", STATISTICAL),
    ("cartography", CARTOGRAPHY),
    ("terrain", TERRAIN),
    ("multidimensional", MULTIDIMENSIONAL),
    ("excellent", EXCELLENT),
    ("bad-practices", BAD),
])
def test_examples_compile(root, group, names):
    for path in _scripts(root, group, names):
        py_compile.compile(str(path), doraise=True)
        text = path.read_text(encoding="utf-8")
        assert text.lstrip().startswith('"""'), f"{path.name} lacks a module docstring"
        assert "save_figure" in text or "save_pyvista" in text or "save_image" in text


NETWORK_MARKERS = ("requests.get", "urlopen(", "cfeature.", "cartopy.feature",
                   "natural_earth", "contextily.add_basemap")


@pytest.mark.parametrize("group,names", [
    ("statistical", STATISTICAL),
    ("cartography", CARTOGRAPHY),
    ("terrain", TERRAIN),
    ("multidimensional", MULTIDIMENSIONAL),
    ("excellent", EXCELLENT),
])
def test_examples_do_not_download(root, group, names):
    for path in _scripts(root, group, names):
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped.startswith(("import ", "from ")):
                continue
            for marker in NETWORK_MARKERS:
                assert marker not in stripped, f"{path.name} imports {marker}"


NO_PDF = {
    "multidimensional": {"02_3d_dem", "03_isosurface", "04_volume_rendering"},
}


def test_outputs_and_qa_sidecars(root):
    groups = {
        "statistical": STATISTICAL,
        "cartography": CARTOGRAPHY,
        "terrain": TERRAIN,
        "multidimensional": MULTIDIMENSIONAL,
        "excellent": EXCELLENT,
    }
    missing = []
    bad = []
    for group, names in groups.items():
        for name in names:
            stem = name[:-3]
            png = root / "examples" / group / "output" / f"{stem}.png"
            pdf = root / "examples" / group / "output" / f"{stem}.pdf"
            qa = root / "examples" / group / "output" / f"{stem}.qa.json"
            required = [png, qa]
            if stem not in NO_PDF.get(group, set()):
                required.append(pdf)
            for path in required:
                if not path.exists():
                    missing.append(str(path.relative_to(root)))
            if qa.exists():
                report = json.loads(qa.read_text(encoding="utf-8"))
                if report.get("verdict") in ("FAIL", "INSUFFICIENT_EVIDENCE", "NOT_RUN"):
                    bad.append((str(qa.relative_to(root)), report.get("verdict")))
    assert not missing, missing
    assert not bad, bad


def test_templates_exist(root):
    template_root = root / "templates"
    files = sorted(p.name for p in template_root.glob("*/start.py"))
    assert len(files) >= 5
