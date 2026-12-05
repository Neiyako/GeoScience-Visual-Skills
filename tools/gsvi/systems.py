"""Four visual systems: routing between research purpose and shipped presets.

A system is a named design direction (cute, academic, nature-editorial,
modern-data). It selects an executable preset; it does not add a second copy of
font or palette values. The preset remains the single source of truth.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .paths import VISUAL_SYSTEMS
from .presets import Preset, load_preset

__all__ = [
    "SYSTEM_IDS",
    "load_systems",
    "list_systems",
    "get_system",
    "default_preset",
    "preset_for",
    "validate_systems",
]

SYSTEM_IDS = ("cute", "academic", "nature-editorial", "modern-data")


def load_systems(path: str | Path | None = None) -> dict[str, Any]:
    path = Path(path or VISUAL_SYSTEMS)
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict) or data.get("schema") != "gsvi-visual-systems/1":
        raise ValueError(f"{path}: unsupported visual-system schema")
    systems = data.get("systems")
    if not isinstance(systems, dict) or not systems:
        raise ValueError(f"{path}: expected a non-empty 'systems' mapping")
    missing = [system for system in SYSTEM_IDS if system not in systems]
    if missing:
        raise ValueError(f"{path}: missing systems {missing}")
    return data


def list_systems(path: str | Path | None = None) -> list[dict[str, Any]]:
    data = load_systems(path)
    return [{"id": system_id, **data["systems"][system_id]}
            for system_id in SYSTEM_IDS]


def get_system(system_id: str, path: str | Path | None = None) -> dict[str, Any]:
    data = load_systems(path)
    if system_id not in data["systems"]:
        raise KeyError(
            f"unknown visual system {system_id!r}; known: {', '.join(SYSTEM_IDS)}")
    return {"id": system_id, **data["systems"][system_id]}


def default_preset(system_id: str, path: str | Path | None = None) -> str:
    system = get_system(system_id, path)
    preset = str(system.get("default_preset", "")).strip()
    if not preset:
        raise ValueError(f"visual system {system_id!r} has no default preset")
    return preset


def preset_for(system_id: str, preset: str | None = None,
               path: str | Path | None = None) -> Preset:
    system = get_system(system_id, path)
    chosen = preset or default_preset(system_id, path)
    allowed = list(system.get("presets") or [])
    if chosen not in allowed:
        raise ValueError(
            f"preset {chosen!r} does not belong to visual system {system_id!r}; "
            f"allowed: {allowed}")
    return load_preset(chosen)


def validate_systems(path: str | Path | None = None) -> list[dict[str, Any]]:
    """Check that every declared preset loads and the default is listed."""
    issues: list[dict[str, Any]] = []
    for system in list_systems(path):
        system_id = system["id"]
        presets = list(system.get("presets") or [])
        if not presets:
            issues.append({"system": system_id, "field": "presets",
                           "severity": "fail", "message": "no presets declared"})
            continue
        if system.get("default_preset") not in presets:
            issues.append({"system": system_id, "field": "default_preset",
                           "severity": "fail",
                           "message": "default_preset is not in presets"})
        for preset_id in presets:
            try:
                load_preset(preset_id)
            except Exception as exc:
                issues.append({"system": system_id, "field": "presets",
                               "severity": "fail",
                               "message": f"preset {preset_id!r} failed: {exc}"})
        for section in ("fonts", "palettes", "layout"):
            if not isinstance(system.get(section), dict):
                issues.append({"system": system_id, "field": section,
                               "severity": "warn",
                               "message": f"{section} is not a mapping"})
    return issues
