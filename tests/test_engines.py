"""Engine registry coverage and detection honesty."""
from __future__ import annotations

import pytest

from gsvi.engines import detect, detect_all, environment_summary, load_registry, query


def test_registry_has_forty_engines():
    engines = load_registry()
    assert len(engines) >= 40
    assert len({e.id for e in engines}) == len(engines)


def test_every_engine_has_provenance_and_capabilities():
    for engine in load_registry():
        assert engine.name and engine.summary
        assert engine.capabilities
        assert engine.license
        assert engine.docs


def test_matplotlib_is_available_and_has_runtime_version():
    engine = next(e for e in load_registry() if e.id == "matplotlib")
    row = detect(engine)
    assert row["status"] == "available"
    assert row["version"]


def test_missing_engine_is_not_reported_available():
    engine = next(e for e in load_registry() if e.id == "pygmt")
    row = detect(engine)
    assert row["status"] in ("missing", "runtime_only", "unknown")
    if not row["module"]:
        assert row["status"] != "available"


def test_query_filters_capability_and_language():
    rows = query(capability="gradient", language="python")
    assert rows
    assert all("gradient" in row["capabilities"] for row in rows)
    assert all(row["language"] == "python" for row in rows)


def test_query_three_d_strength():
    rows = query(three_d="strong")
    assert len(rows) >= 8
    assert all(row["three_d"] == "strong" for row in rows)


def test_detect_all_returns_statuses():
    rows = detect_all()
    assert len(rows) >= 40
    assert {row["status"] for row in rows} <= {"available", "missing", "runtime_only", "unknown"}


def test_environment_summary_is_honest():
    summary = environment_summary()
    assert {"platform", "python", "engines"} <= set(summary)
    assert len(summary["engines"]) >= 40
    by_id = {row["id"]: row for row in summary["engines"]}
    assert by_id["matplotlib"]["status"] == "available"
    assert by_id["pygmt"]["status"] == "missing"
