"""Optional adapter to the external GeoBoundary project (not vendored).

Audited against geoboundary v0.6.0 (commit 317613f):

* ``GeoBoundary(dataset_root=...).resolve(query, level_hint=...)`` returns all
  candidates and never chooses one.
* ``.fetch(region, source=..., level=..., variant=..., scale=..., output_dir=...)``
  returns a ``BoundaryDataset`` with ``load_frame()``, ``boundary`` and
  ``provenance``.
* ``BoundaryDataset.boundary`` carries source, licence and URL evidence;
  ``provenance`` carries the retrieval timestamp and checksums.

The adapter never imports GeoBoundary at module import time, never downloads
without an explicit ``allow_network=True``, and never chooses among ambiguous
regions. GeoBoundary is an optional dependency; when it is missing, GSVI keeps
running on its own vector reader.
"""
from __future__ import annotations

import importlib.metadata
import importlib.util
import platform
import sys
from pathlib import Path
from typing import Any, Sequence

__all__ = [
    "GeoBoundaryUnavailable",
    "GeoBoundaryNetworkDisabled",
    "GeoBoundaryAmbiguous",
    "GeoBoundaryNotFound",
    "probe",
    "resolve",
    "fetch_boundary",
    "provenance_from_result",
]


class GeoBoundaryUnavailable(RuntimeError):
    """GeoBoundary is not installed or cannot run in this environment."""


class GeoBoundaryNetworkDisabled(RuntimeError):
    """A network operation was requested without allow_network=True."""


class GeoBoundaryAmbiguous(RuntimeError):
    """The query matched zero or several regions; nothing was fetched."""

    def __init__(self, query: str, candidates: list[dict[str, Any]]) -> None:
        super().__init__(
            f"region query {query!r} matched {len(candidates)} candidate(s); "
            "disambiguate before fetching")
        self.query = query
        self.candidates = candidates


class GeoBoundaryNotFound(GeoBoundaryAmbiguous):
    """The query matched no region."""


def _version() -> str | None:
    try:
        return importlib.metadata.version("geoboundary")
    except Exception:
        return None


def probe() -> dict[str, Any]:
    """Report whether GeoBoundary is importable without importing it."""
    found = importlib.util.find_spec("geoboundary") is not None
    python_ok = sys.version_info >= (3, 12)
    geopandas = importlib.util.find_spec("geopandas") is not None
    if not found:
        return {
            "status": "missing",
            "version": _version(),
            "python": platform.python_version(),
            "python_ok": python_ok,
            "geopandas": geopandas,
            "reason": "geoboundary is not installed; GSVI uses its own vector reader",
        }
    if not python_ok:
        return {
            "status": "incompatible",
            "version": _version(),
            "python": platform.python_version(),
            "python_ok": False,
            "geopandas": geopandas,
            "reason": "geoboundary requires Python >= 3.12",
        }
    if not geopandas:
        return {
            "status": "incompatible",
            "version": _version(),
            "python": platform.python_version(),
            "python_ok": True,
            "geopandas": False,
            "reason": "geoboundary requires geopandas",
        }
    return {
        "status": "available",
        "version": _version(),
        "python": platform.python_version(),
        "python_ok": True,
        "geopandas": True,
        "reason": "",
    }


def _require_available() -> None:
    status = probe()
    if status["status"] != "available":
        raise GeoBoundaryUnavailable(status["reason"])


def _require_network(allow_network: bool) -> None:
    if not allow_network:
        raise GeoBoundaryNetworkDisabled(
            "GeoBoundary resolve/fetch may contact remote services; "
            "pass allow_network=True after the user approves the download")


def resolve(
    query: str,
    *,
    level_hint: str | None = None,
    country_hint: str | None = None,
    dataset_root: str | Path | None = None,
    allow_network: bool = False,
) -> list[dict[str, Any]]:
    """Resolve a region name to candidate records; never auto-select."""
    _require_available()
    _require_network(allow_network)
    from geoboundary import GeoBoundary

    with GeoBoundary(dataset_root=dataset_root) as client:
        regions = client.resolve(query, level_hint=level_hint,
                                 country_hint=country_hint)
    return [
        {
            "name": region.name,
            "iso3": region.iso3,
            "level": region.level,
            "source": region.source,
            "fetchable": bool(region.fetchable),
            "path": region.path,
            "id": region.id,
            "bbox": list(region.bbox) if region.bbox else None,
        }
        for region in regions
    ]


def fetch_boundary(
    query: str,
    *,
    source: str = "geoboundaries",
    level: str = "ADM1",
    variant: str = "simplified",
    scale: str = "10m",
    bbox: Sequence[float] | None = None,
    output_dir: str | Path | None = None,
    dataset_root: str | Path | None = None,
    country_hint: str | None = None,
    allow_network: bool = False,
) -> dict[str, Any]:
    """Fetch exactly one region through GeoBoundary and return frame + evidence.

    ``bbox`` is forwarded to GeoBoundary and is source-dependent: the real
    ``geoboundaries`` source rejects it and asks for ``naturalearth``. Clip
    after fetching with ``gsvi.geodata`` instead of assuming bbox support.

    Raises ``GeoBoundaryNotFound`` for zero candidates and
    ``GeoBoundaryAmbiguous`` for more than one; it never picks a candidate.
    """
    _require_available()
    _require_network(allow_network)
    from geoboundary import GeoBoundary

    with GeoBoundary(dataset_root=dataset_root) as client:
        regions = client.resolve(query, level_hint=level,
                                 country_hint=country_hint)
        candidates = [
            {
                "name": region.name, "iso3": region.iso3, "level": region.level,
                "source": region.source, "fetchable": bool(region.fetchable),
                "path": region.path, "id": region.id,
            }
            for region in regions
        ]
        if not regions:
            raise GeoBoundaryNotFound(query, candidates)
        if len(regions) > 1:
            raise GeoBoundaryAmbiguous(query, candidates)
        dataset = client.fetch(
            regions[0], source=source, level=level, variant=variant,
            scale=scale, bbox=bbox, output_dir=output_dir,
        )
        frame = dataset.load_frame()
        boundary = dataset.boundary.model_dump(mode="json")
        provenance = dataset.provenance.model_dump(mode="json")
        result = {
            "frame": frame,
            "dataset_path": dataset.dataset_path,
            "manifest_path": dataset.manifest_path,
            "dataset_id": dataset.dataset_id,
            "boundary": boundary,
            "provenance": provenance,
            "warnings": list(dataset.warnings),
        }
    try:
        frame.attrs["gsvi_provenance"] = provenance_from_result(result)
    except Exception:
        pass
    return result


def provenance_from_result(result: dict[str, Any]) -> dict[str, Any]:
    """Normalize GeoBoundary evidence to the GSVI provenance vocabulary."""
    boundary = result.get("boundary") or {}
    provenance = result.get("provenance") or {}
    raw_license = boundary.get("license")
    license_details = raw_license if isinstance(raw_license, dict) else None
    license_name = license_details.get("name") if license_details else raw_license
    return {
        "provider": "geoboundary",
        "dataset_id": result.get("dataset_id"),
        "source_id": boundary.get("source_id"),
        "iso3": boundary.get("iso3"),
        "adm_level": boundary.get("adm_level"),
        "name": boundary.get("name"),
        "license": license_name,
        "license_details": license_details,
        "license_url": (license_details or {}).get("url"),
        "attribution": (license_details or {}).get("attribution"),
        "commercial_use": (license_details or {}).get("commercial_use"),
        "redistribution_allowed": (license_details or {}).get(
            "redistribution_allowed"),
        "source_url": boundary.get("source_url"),
        "download_url": boundary.get("download_url"),
        "sha256": boundary.get("sha256") or provenance.get("sha256"),
        "retrieved_at": provenance.get("retrieved_at"),
        "release": provenance.get("release"),
        "snapshot_id": provenance.get("snapshot_id"),
        "official": False,
        "official_reason": "Provider metadata only; geoBoundaries is not a "
                           "national authority and does not by itself establish "
                           "official boundary status or map compliance.",
        "note": "Provider evidence; official status and map compliance remain "
                "the user's responsibility.",
    }
