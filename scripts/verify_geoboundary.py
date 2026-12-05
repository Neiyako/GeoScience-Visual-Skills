#!/usr/bin/env python3
"""Reproduce a real GeoBoundary resolve/fetch and verify its evidence.

This script is intentionally opt-in: it downloads boundary data and therefore
requires ``--allow-network``. The cache and output live outside the repository
by default so downloaded data is never committed.

Example:
    .venv/bin/python scripts/verify_geoboundary.py \
        --query Bhutan --iso3 BTN --level ADM1 --allow-network
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from gsvi.geoboundary_adapter import (
    fetch_boundary,
    probe,
    provenance_from_result,
    resolve,
)
from gsvi.geodata import checksum
from gsvi.qa.scientific import inspect_geo


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", default="Bhutan")
    parser.add_argument("--iso3", default="BTN")
    parser.add_argument("--level", default="ADM1")
    parser.add_argument("--variant", default="simplified")
    parser.add_argument("--scale", default="10m")
    parser.add_argument("--dataset-root", default="/tmp/gsvi-geoboundary")
    parser.add_argument("--output-dir", default="/tmp/gsvi-geoboundary/out")
    parser.add_argument("--allow-network", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    status = probe()
    print("probe:", json.dumps(status, ensure_ascii=False))
    if status["status"] != "available":
        print("GeoBoundary is not available; nothing was fetched.", file=sys.stderr)
        return 2
    if not args.allow_network:
        print("Refusing to fetch without --allow-network.", file=sys.stderr)
        return 2

    candidates = resolve(args.query, level_hint=args.level,
                         country_hint=args.iso3,
                         dataset_root=args.dataset_root,
                         allow_network=True)
    print("candidates:", json.dumps(candidates, ensure_ascii=False, indent=2))
    if len(candidates) != 1:
        print("Expected exactly one candidate; disambiguate first.", file=sys.stderr)
        return 2

    result = fetch_boundary(
        args.query, level=args.level, variant=args.variant, scale=args.scale,
        country_hint=args.iso3, output_dir=args.output_dir,
        dataset_root=args.dataset_root, allow_network=True,
    )
    frame = result["frame"]
    provenance = provenance_from_result(result)
    local_sha = checksum(result["dataset_path"])
    sha_match = local_sha == provenance["sha256"]
    checks = inspect_geo(
        frame, name=f"{args.query} {args.level}",
        expected_crs="EPSG:4326", official=False,
        publisher="geoBoundary / geoBoundaries",
        license=provenance["license"], scale=args.scale,
        require_provenance=True,
    )
    summary = {
        "dataset_id": result["dataset_id"],
        "dataset_path": result["dataset_path"],
        "manifest_path": result["manifest_path"],
        "warnings": result["warnings"],
        "features": len(frame),
        "crs": str(frame.crs),
        "bounds": [float(value) for value in frame.total_bounds],
        "geometry_types": frame.geometry.geom_type.value_counts().to_dict(),
        "invalid_geometries": int((~frame.geometry.is_valid).sum()),
        "local_sha256": local_sha,
        "source_sha256": provenance["sha256"],
        "sha256_match": sha_match,
        "provenance": provenance,
        "scientific_checks": [
            {"id": check.id, "status": check.status, "message": check.message}
            for check in checks
        ],
    }
    print("summary:", json.dumps(summary, ensure_ascii=False, indent=2))
    failed = [check for check in checks if check.status == "fail"]
    return 0 if sha_match and not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
