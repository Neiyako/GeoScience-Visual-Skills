"""Environment and dependency checks (no network)."""
from __future__ import annotations

import importlib.metadata
import platform
import shutil
import sys
from pathlib import Path
from typing import Any

CORE_PACKAGES = {
    "numpy": "numpy",
    "matplotlib": "matplotlib",
    "PyYAML": "PyYAML",
    "pillow": "pillow",
}
OPTIONAL_PACKAGES = {
    "pandas": "pandas",
    "scipy": "scipy",
    "xarray": "xarray",
    "netCDF4": "netCDF4",
    "geopandas": "geopandas",
    "cartopy": "cartopy",
    "shapely": "shapely",
    "pyproj": "pyproj",
    "rasterio": "rasterio",
    "rioxarray": "rioxarray",
    "pyvista": "pyvista",
    "plotly": "plotly",
    "seaborn": "seaborn",
    "statsmodels": "statsmodels",
    "scikit-learn": "scikit-learn",
    "scikit-image": "scikit-image",
    "pypdf": "pypdf",
    "fonttools": "fonttools",
    "cmocean": "cmocean",
    "colorcet": "colorcet",
    "cmcrameri": "cmcrameri",
}
FONT_NAMES = [
    "Times New Roman", "Arial", "Helvetica", "Comic Sans MS",
    "Source Han Sans SC", "Noto Sans CJK SC", "Songti SC", "STHeiti",
    "PingFang SC", "DejaVu Sans", "STIX Two Text",
]


def _version(package: str) -> str | None:
    try:
        return importlib.metadata.version(package)
    except Exception:
        return None


def check_packages() -> dict[str, Any]:
    core = {name: _version(pkg) for name, pkg in CORE_PACKAGES.items()}
    optional = {name: _version(pkg) for name, pkg in OPTIONAL_PACKAGES.items()}
    missing_core = [name for name, version in core.items() if version is None]
    missing_optional = [name for name, version in optional.items() if version is None]
    return {
        "core": core,
        "optional": optional,
        "missing_core": missing_core,
        "missing_optional": missing_optional,
    }


def check_fonts() -> dict[str, bool]:
    from .fonts import font_available

    return {name: font_available(name) for name in FONT_NAMES}


def check_dirs() -> dict[str, bool]:
    from .paths import ROOT

    dirs = [ROOT, ROOT / "design-presets", ROOT / "palettes", ROOT / "skills"]
    return {str(d.relative_to(ROOT)): d.exists() for d in dirs}


def check_environment(deep: bool = False) -> dict[str, Any]:
    from .engines import detect_all

    packages = check_packages()
    fonts = check_fonts()
    engines = detect_all(deep=deep)
    warnings: list[str] = []
    if packages["missing_core"]:
        warnings.append("missing core packages: " + ", ".join(packages["missing_core"]))
    if packages["missing_optional"]:
        warnings.append("missing optional packages: " + ", ".join(packages["missing_optional"]))
    latin_ok = fonts.get("Times New Roman") or fonts.get("Arial") or fonts.get("DejaVu Sans")
    if not latin_ok:
        warnings.append("no usable Latin font found")
    cjk_ok = any(fonts.get(n) for n in ("Source Han Sans SC", "Noto Sans CJK SC",
                                        "Songti SC", "STHeiti", "PingFang SC"))
    if not cjk_ok:
        warnings.append("no CJK font found; Chinese labels will show tofu boxes")
    return {
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "platform": platform.platform(),
        "packages": packages,
        "fonts": fonts,
        "engines_available": [e["id"] for e in engines if e["status"] == "available"],
        "engines_missing": [e["id"] for e in engines if e["status"] == "missing"],
        "executables": {name: shutil.which(name) for name in ("Rscript", "gmt", "qgis", "blender", "ffmpeg")},
        "dirs": check_dirs(),
        "warnings": warnings,
        "status": "FAIL" if packages["missing_core"] else ("CONDITIONAL_PASS" if warnings else "PASS"),
    }
