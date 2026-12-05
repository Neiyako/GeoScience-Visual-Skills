"""Data-source registry: declarations, validation, cache health, checksums."""
from __future__ import annotations

import pytest

from gsvi.datasources import (
    REQUIRED_FIELDS,
    check_local_file,
    get_source,
    health_check,
    list_sources,
    load_registry,
    validate_registry,
)


def test_registry_loads_and_declares_required_fields():
    registry = load_registry()
    assert registry["schema"] == "gsvi-data-registry/1"
    sources = list_sources()
    assert len(sources) >= 8
    ids = {source["id"] for source in sources}
    assert {"natural-earth", "geoboundaries", "hydrosheds", "openstreetmap",
            "copernicus-dem", "srtm", "era5"} <= ids
    for source in sources:
        for field in REQUIRED_FIELDS:
            if field == "url" and source.get("access") == "local-file":
                continue
            assert field in source, (source["id"], field)


def test_shipped_registry_has_no_structural_failures():
    issues = validate_registry()
    failures = [issue for issue in issues if issue["severity"] == "fail"]
    assert failures == []


def test_unknown_source_lists_known_ids():
    with pytest.raises(KeyError):
        get_source("does-not-exist")


def test_health_check_never_claims_urls_are_available():
    rows = health_check()
    assert {row["id"] for row in rows} == {source["id"] for source in list_sources()}
    for row in rows:
        assert row["url_status"] == "NOT_RUN"
        assert row["local_status"] in ("cached", "not_cached")
        assert row["license_verified"] is False


def test_check_local_file_detects_checksum_mismatch(tmp_path):
    path = tmp_path / "sample.bin"
    path.write_bytes(b"geoscience")
    from gsvi.geodata import checksum

    digest = checksum(path)
    matched = check_local_file(path, expected_sha256=digest)
    assert matched["status"] == "present"
    assert matched["checksum_matches"] is True
    mismatched = check_local_file(path, expected_sha256="0" * 64)
    assert mismatched["status"] == "checksum_mismatch"
    assert mismatched["checksum_matches"] is False
    missing = check_local_file(tmp_path / "absent.bin")
    assert missing["status"] == "missing"
