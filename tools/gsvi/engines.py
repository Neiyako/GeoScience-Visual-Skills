"""Engine capability registry: what each plotting tool is actually good at.

The registry is descriptive, not promotional. Installation status is probed at
query time and reported honestly (available / missing / runtime-only / unknown).
"""
from __future__ import annotations

import importlib.metadata
import importlib.util
import platform
import shutil
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

import yaml

from .paths import ENGINE_REGISTRY


@dataclass(frozen=True)
class Engine:
    id: str
    name: str
    language: str
    category: str
    summary: str
    capabilities: tuple[str, ...]
    gradient: str
    three_d: str
    formats_out: tuple[str, ...]
    install: dict[str, Any]
    docs: str
    license: str = "See upstream"
    notes: str = ""


def _read_registry(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict) or "engines" not in data:
        raise ValueError(f"{path}: expected an 'engines' list")
    return data


@lru_cache(maxsize=4)
def _load_cached(path_str: str) -> tuple[Engine, ...]:
    data = _read_registry(Path(path_str))
    engines = []
    seen = set()
    for row in data["engines"]:
        eid = str(row["id"])
        if eid in seen:
            raise ValueError(f"duplicate engine id {eid!r}")
        seen.add(eid)
        engines.append(
            Engine(
                id=eid,
                name=str(row.get("name", eid)),
                language=str(row.get("language", "")),
                category=str(row.get("category", "")),
                summary=str(row.get("summary", "")),
                capabilities=tuple(row.get("capabilities", [])),
                gradient=str(row.get("gradient", "none")),
                three_d=str(row.get("three_d", "none")),
                formats_out=tuple(row.get("formats_out", [])),
                install=dict(row.get("install", {})),
                docs=str(row.get("docs", "")),
                license=str(row.get("license", "See upstream")),
                notes=str(row.get("notes", "")),
            )
        )
    return tuple(engines)


def load_registry(path: str | Path | None = None) -> list[Engine]:
    return list(_load_cached(str(Path(path or ENGINE_REGISTRY).resolve())))


def _python_status(install: dict[str, Any]) -> dict[str, Any]:
    module = install.get("module") or install.get("package")
    package = install.get("package") or module
    if not module:
        return {"status": "unknown", "error": "no python module declared"}
    try:
        found = importlib.util.find_spec(str(module)) is not None
    except Exception as exc:
        return {"status": "unknown", "error": f"{type(exc).__name__}: {exc}"}
    if not found:
        return {"status": "missing", "module": module}
    version = None
    try:
        version = importlib.metadata.version(str(package))
    except Exception:
        pass
    return {"status": "available", "module": module, "version": version}


def _cli_status(install: dict[str, Any]) -> dict[str, Any]:
    command = install.get("command")
    paths = [Path(p).expanduser() for p in install.get("paths", [])]
    found_path = next((str(p) for p in paths if p.exists()), None)
    found = shutil.which(str(command)) if command else None
    return {
        "status": "available" if (found or found_path) else "missing",
        "command": command,
        "which": found,
        "app_path": found_path,
    }


def _r_status(install: dict[str, Any], deep: bool) -> dict[str, Any]:
    rscript = shutil.which("Rscript")
    if not rscript:
        return {"status": "missing", "command": "Rscript"}
    package = install.get("package")
    if not deep:
        return {"status": "unknown", "command": rscript, "package": package,
                "note": "run with deep=True to probe the R package"}
    try:
        result = subprocess.run(
            [rscript, "-e", f'cat(requireNamespace("{package}", quietly=TRUE))'],
            capture_output=True, text=True, timeout=10,
        )
        ok = result.stdout.strip().lower() == "true"
        return {"status": "available" if ok else "missing", "command": rscript,
                "package": package, "stdout": result.stdout.strip()}
    except Exception as exc:
        return {"status": "unknown", "error": f"{type(exc).__name__}: {exc}"}


def _node_status(install: dict[str, Any]) -> dict[str, Any]:
    node = shutil.which("node")
    if not node:
        return {"status": "missing", "command": "node"}
    return {"status": "runtime_only", "command": node,
            "package": install.get("package"),
            "note": "Node runtime found; browser/package resolution is project-specific"}


def detect(engine: Engine, deep: bool = False) -> dict[str, Any]:
    kind = str(engine.install.get("type", "")).lower()
    if kind == "python":
        status = _python_status(engine.install)
    elif kind == "r":
        status = _r_status(engine.install, deep)
    elif kind == "node":
        status = _node_status(engine.install)
    elif kind in ("cli", "app"):
        status = _cli_status(engine.install)
    else:
        status = {"status": "unknown", "error": f"unknown install type {kind!r}"}
    return {"id": engine.id, "name": engine.name, "language": engine.language,
            "category": engine.category, **status}


def detect_all(deep: bool = False) -> list[dict[str, Any]]:
    return [detect(engine, deep=deep) for engine in load_registry()]


def query(
    capability: str | None = None,
    language: str | None = None,
    category: str | None = None,
    gradient: str | None = None,
    three_d: str | None = None,
    available_only: bool = False,
    deep: bool = False,
) -> list[dict[str, Any]]:
    rows = []
    for engine in load_registry():
        if capability and capability not in engine.capabilities:
            continue
        if language and engine.language != language:
            continue
        if category and engine.category != category:
            continue
        if gradient and engine.gradient != gradient:
            continue
        if three_d and engine.three_d != three_d:
            continue
        row = detect(engine, deep=deep)
        row.update({
            "summary": engine.summary,
            "capabilities": list(engine.capabilities),
            "gradient": engine.gradient,
            "three_d": engine.three_d,
            "formats_out": list(engine.formats_out),
            "docs": engine.docs,
            "license": engine.license,
            "notes": engine.notes,
        })
        if available_only and row["status"] not in ("available", "runtime_only"):
            continue
        rows.append(row)
    return rows


TASK_CAPABILITIES: dict[str, tuple[str, ...]] = {
    "statistical": ("statistical", "distribution", "uncertainty", "publication"),
    "map": ("maps", "maps-with-cartopy", "spatial", "cartography", "raster"),
    "3d": ("3d", "volume", "isosurface", "point-cloud"),
    "interactive": ("interactive", "web"),
    "animation": ("animation",),
    "gradient": ("gradient", "gradients"),
    "large-raster": ("raster", "big-data", "datashader"),
    "publication": ("publication", "vector-output"),
}

_VERIFIED: dict[str, dict[str, Any]] = {}


def engine_by_id(engine_id: str) -> Engine:
    for engine in load_registry():
        if engine.id == engine_id:
            return engine
    known = ", ".join(engine.id for engine in load_registry())
    raise KeyError(f"unknown engine {engine_id!r}; known: {known}")


def tasks_for(engine: Engine | str) -> list[str]:
    """Which task families this engine declares support for."""
    engine = engine_by_id(engine) if isinstance(engine, str) else engine
    tasks = []
    for task, capabilities in TASK_CAPABILITIES.items():
        if any(capability in engine.capabilities for capability in capabilities):
            tasks.append(task)
    return tasks


def status_chain(engine_id: str, *, deep: bool = False) -> dict[str, Any]:
    """Report registered → installed → executable → verified → applicable.

    ``verified`` is true only after ``probe_render`` produced a real artefact in
    this process. Import success alone is never reported as verified.
    """
    engine = engine_by_id(engine_id)
    detected = detect(engine, deep=deep)
    installed = detected["status"] in ("available", "runtime_only")
    executable = detected["status"] == "available"
    verification = _VERIFIED.get(engine.id)
    return {
        "id": engine.id,
        "name": engine.name,
        "registered": True,
        "installed": installed,
        "executable": executable,
        "verified": bool(verification and verification.get("verified")),
        "applicable_tasks": tasks_for(engine),
        "status": detected["status"],
        "version": detected.get("version"),
        "verification": verification,
    }


def probe_render(engine_id: str, *, tmp_dir: str | Path | None = None) -> dict[str, Any]:
    """Run a minimal real render for engines with a supported probe.

    Engines without a probe return ``verified: false, status: NOT_RUN``. A
    failed probe is ``FAIL``, never a pass.
    """
    import tempfile
    import time

    engine = engine_by_id(engine_id)
    started = time.time()
    directory = Path(tmp_dir or tempfile.mkdtemp(prefix="gsvi-engine-probe-"))
    directory.mkdir(parents=True, exist_ok=True)
    try:
        if engine_id == "matplotlib":
            import matplotlib

            matplotlib.use("Agg")
            import matplotlib.pyplot as plt

            fig, ax = plt.subplots(figsize=(1.2, 0.8))
            ax.plot([0, 1], [0, 1])
            path = directory / "probe.png"
            fig.savefig(path, dpi=72)
            plt.close(fig)
            ok = path.exists() and path.stat().st_size > 1000
            evidence = {"file": str(path), "bytes": path.stat().st_size}
        elif engine_id == "seaborn":
            import matplotlib

            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            import seaborn as sns

            fig, ax = plt.subplots(figsize=(1.2, 0.8))
            sns.lineplot(x=[0, 1], y=[0, 1], ax=ax)
            path = directory / "probe.png"
            fig.savefig(path, dpi=72)
            plt.close(fig)
            ok = path.exists() and path.stat().st_size > 1000
            evidence = {"file": str(path), "bytes": path.stat().st_size}
        elif engine_id == "plotly":
            import plotly.graph_objects as go

            figure = go.Figure(go.Scatter(x=[0, 1], y=[0, 1]))
            payload = figure.to_json()
            ok = len(payload) > 100
            evidence = {"json_bytes": len(payload)}
        elif engine_id == "pyvista":
            import pyvista as pv

            plotter = pv.Plotter(off_screen=True)
            plotter.add_mesh(pv.Sphere())
            image = plotter.screenshot(return_img=True)
            plotter.close()
            ok = image is not None and getattr(image, "size", 0) > 0
            evidence = {"image_shape": list(image.shape) if image is not None else None}
        elif engine_id == "cartopy":
            import matplotlib

            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            import cartopy.crs as ccrs

            fig = plt.figure(figsize=(1.4, 0.9))
            ax = fig.add_subplot(projection=ccrs.PlateCarree())
            ax.set_global()
            path = directory / "probe.png"
            fig.savefig(path, dpi=72)
            plt.close(fig)
            ok = path.exists() and path.stat().st_size > 1000
            evidence = {"file": str(path), "bytes": path.stat().st_size}
        elif engine_id == "geopandas":
            import matplotlib

            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            import geopandas as gpd
            from shapely.geometry import Point

            frame = gpd.GeoDataFrame(geometry=[Point(0, 0).buffer(1)],
                                     crs="EPSG:4326")
            fig, ax = plt.subplots(figsize=(1.2, 0.8))
            frame.plot(ax=ax)
            path = directory / "probe.png"
            fig.savefig(path, dpi=72)
            plt.close(fig)
            ok = path.exists() and path.stat().st_size > 1000
            evidence = {"file": str(path), "bytes": path.stat().st_size}
        else:
            return {
                "id": engine_id,
                "verified": False,
                "status": "NOT_RUN",
                "reason": "no render probe implemented for this engine",
                "duration_s": None,
            }
        result = {
            "id": engine_id,
            "verified": bool(ok),
            "status": "PASS" if ok else "FAIL",
            "evidence": evidence,
            "duration_s": round(time.time() - started, 3),
        }
        if ok:
            _VERIFIED[engine_id] = result
        return result
    except Exception as exc:
        return {
            "id": engine_id,
            "verified": False,
            "status": "FAIL",
            "error": f"{type(exc).__name__}: {exc}",
            "duration_s": round(time.time() - started, 3),
        }


def select_engine(task: str, *, language: str | None = None,
                  available_only: bool = True,
                  limit: int = 5) -> list[dict[str, Any]]:
    """Rank engines for a task by declared capability and live availability."""
    if task not in TASK_CAPABILITIES:
        raise ValueError(
            f"unknown task {task!r}; known: {', '.join(sorted(TASK_CAPABILITIES))}")
    rows = []
    for engine in load_registry():
        matched = [capability for capability in TASK_CAPABILITIES[task]
                   if capability in engine.capabilities]
        if not matched:
            continue
        if language and engine.language != language:
            continue
        detected = detect(engine)
        available = detected["status"] == "available"
        if available_only and not available:
            continue
        rows.append({
            "id": engine.id,
            "name": engine.name,
            "language": engine.language,
            "status": detected["status"],
            "available": available,
            "matched_capabilities": matched,
            "score": len(matched) * 2 + (1 if available else 0),
        })
    rows.sort(key=lambda row: (-row["score"], row["id"]))
    return rows[:limit]


def matrix_markdown(deep: bool = False) -> str:
    rows = query(deep=deep)
    categories = []
    for row in rows:
        if row["category"] not in categories:
            categories.append(row["category"])
    lines = ["# Engine capability matrix", "",
             "| Engine | Language | Gradients | 3D | Static export | Status |",
             "|---|---|---|---|---|---|"]
    for category in categories:
        lines.append(f"| **{category}** | | | | | |")
        for row in rows:
            if row["category"] != category:
                continue
            lines.append(
                f"| {row['name']} | {row['language']} | {row['gradient']} | "
                f"{row['three_d']} | {', '.join(row['formats_out'])} | {row['status']} |"
            )
    lines.append("")
    lines.append("Status is probed on this machine; `unknown` means the probe was not run "
                 "(e.g. an R package without `--deep`).")
    return "\n".join(lines)


def environment_summary(deep: bool = False) -> dict[str, Any]:
    return {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "engines": detect_all(deep=deep),
    }
