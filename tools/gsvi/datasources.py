"""Data-source registry: declared provenance, cache policy and health checks.

The registry is declarative. It does not download anything and it does not mark
a source as available because a URL exists. ``health_check`` reports local
cache presence and leaves URL verification as ``NOT_RUN`` unless a caller
performs an explicit, approved network probe.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .geodata import checksum
from .paths import DATA_SOURCES, ROOT

__all__ = [
    "REQUIRED_FIELDS",
    "load_registry",
    "list_sources",
    "get_source",
    "validate_registry",
    "check_local_file",
    "health_check",
]

REQUIRED_FIELDS = (
    "id", "name", "data_type", "publisher", "url", "license",
    "coverage", "temporal", "resolution", "version", "updated",
    "access", "verification",
)


def load_registry(path: str | Path | None = None) -> dict[str, Any]:
    path = Path(path or DATA_SOURCES)
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict) or "sources" not in data:
        raise ValueError(f"{path}: expected a 'sources' list")
    if data.get("schema") != "gsvi-data-registry/1":
        raise ValueError(f"{path}: unsupported schema {data.get('schema')!r}")
    return data


def list_sources(path: str | Path | None = None) -> list[dict[str, Any]]:
    return list(load_registry(path)["sources"])


def get_source(source_id: str, path: str | Path | None = None) -> dict[str, Any]:
    for source in list_sources(path):
        if source.get("id") == source_id:
            return source
    known = ", ".join(sorted(str(s.get("id")) for s in list_sources(path)))
    raise KeyError(f"unknown data source {source_id!r}; known: {known}")


def validate_registry(path: str | Path | None = None) -> list[dict[str, Any]]:
    """Return per-source issues; missing required fields are failures."""
    issues: list[dict[str, Any]] = []
    seen = set()
    for source in list_sources(path):
        source_id = source.get("id")
        if source_id in seen:
            issues.append({"source": source_id, "field": "id", "severity": "fail",
                           "message": "duplicate source id"})
        seen.add(source_id)
        for field in REQUIRED_FIELDS:
            if field not in source or source[field] in (None, ""):
                if field == "url" and source.get("access") == "local-file":
                    continue
                issues.append({"source": source_id, "field": field, "severity": "fail",
                               "message": f"missing required field {field!r}"})
        if source.get("verification") not in ("NOT_RUN", "PASS", "FAIL",
                                              "INSUFFICIENT_EVIDENCE"):
            issues.append({"source": source_id, "field": "verification",
                           "severity": "warn",
                           "message": "use the five-state verification vocabulary"})
        if source.get("license_verified") is True:
            issues.append({"source": source_id, "field": "license_verified",
                           "severity": "warn",
                           "message": "licence verification needs a recorded probe"})
    return issues


def check_local_file(
    path: str | Path,
    *,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    path = Path(path)
    if not path.exists():
        return {"status": "missing", "path": str(path)}
    digest = checksum(path)
    result = {
        "status": "present",
        "path": str(path),
        "size_bytes": int(path.stat().st_size),
        "sha256": digest,
        "checksum_matches": None,
    }
    if expected_sha256:
        result["checksum_matches"] = digest.lower() == str(expected_sha256).lower()
        if not result["checksum_matches"]:
            result["status"] = "checksum_mismatch"
    return result


def _cached_files(source: dict[str, Any], root: Path | None = None) -> list[str]:
    cache = str(source.get("cache") or "").strip()
    if not cache:
        return []
    base = Path(root or ROOT) / cache
    if not base.exists():
        return []
    return sorted(str(path.relative_to(Path(root or ROOT)))
                  for path in base.rglob("*") if path.is_file())[:50]


def health_check(*, root: str | Path | None = None,
                 path: str | Path | None = None) -> list[dict[str, Any]]:
    """Report cache presence and declared verification for every source.

    URL status is always ``NOT_RUN`` here: this function performs no network
    access. Callers may probe explicitly and record the result themselves.
    """
    root_path = Path(root or ROOT)
    rows = []
    for source in list_sources(path):
        cached = _cached_files(source, root_path)
        rows.append({
            "id": source.get("id"),
            "name": source.get("name"),
            "declared_verification": source.get("verification"),
            "license": source.get("license"),
            "license_verified": bool(source.get("license_verified")),
            "local_cache": cached,
            "local_status": "cached" if cached else "not_cached",
            "url_status": "NOT_RUN",
            "url": source.get("url"),
        })
    return rows
