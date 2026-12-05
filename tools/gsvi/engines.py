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
