"""GeoBoundary adapter: optional dependency, network gate, ambiguity refusal."""
from __future__ import annotations

import sys
import types

import pandas as pd
import pytest

from gsvi import geoboundary_adapter as adapter


def test_probe_reports_a_status_without_importing():
    status = adapter.probe()
    assert status["status"] in ("available", "missing", "incompatible")
    assert isinstance(status["reason"], str)
    if status["status"] == "missing":
        assert "geoboundary" in status["reason"]


def test_network_is_disabled_by_default(monkeypatch):
    monkeypatch.setattr(adapter, "probe", lambda: {"status": "available", "reason": ""})
    with pytest.raises(adapter.GeoBoundaryNetworkDisabled):
        adapter.fetch_boundary("Beijing", allow_network=False)
    with pytest.raises(adapter.GeoBoundaryNetworkDisabled):
        adapter.resolve("Beijing", allow_network=False)


def test_missing_dependency_raises_unavailable(monkeypatch):
    monkeypatch.setattr(adapter, "probe",
                        lambda: {"status": "missing", "reason": "not installed"})
    with pytest.raises(adapter.GeoBoundaryUnavailable):
        adapter.fetch_boundary("Beijing", allow_network=True)


class _FakeRegion:
    name = "Region A"
    iso3 = "AAA"
    level = "ADM1"
    source = "fake"
    fetchable = True
    path = None
    id = "1"
    bbox = None


class _FakeBoundary:
    def model_dump(self, mode="json"):
        return {
            "source_id": "fake", "iso3": "AAA", "adm_level": "ADM1",
            "name": "Region A",
            "license": {"name": "MIT", "url": "https://example.test/licence",
                        "attribution": "Example credit",
                        "commercial_use": True, "redistribution_allowed": True},
            "source_url": "https://example.test",
            "download_url": "https://example.test/data", "sha256": "abc123",
        }


class _FakeProvenance:
    def model_dump(self, mode="json"):
        return {"retrieved_at": "2026-01-01T00:00:00Z", "sha256": "abc123",
                "release": "v1", "snapshot_id": "snap"}


class _FakeDataset:
    dataset_path = "/tmp/dataset"
    manifest_path = "/tmp/dataset/manifest.json"
    dataset_id = "fake-dataset"
    boundary = _FakeBoundary()
    provenance = _FakeProvenance()
    warnings = ["fixture"]

    def load_frame(self):
        frame = pd.DataFrame({"name": ["Region A"]})
        frame.attrs["source"] = "fake"
        return frame


class _FakeClient:
    regions = [_FakeRegion()]

    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def resolve(self, query, **kwargs):
        return list(self.regions)

    def fetch(self, region, **kwargs):
        return _FakeDataset()


def _install_fake_module(monkeypatch, client):
    module = types.ModuleType("geoboundary")
    module.GeoBoundary = lambda **kwargs: client(**kwargs)
    module.__version__ = "0.6.0"
    monkeypatch.setitem(sys.modules, "geoboundary", module)
    monkeypatch.setattr(adapter, "probe", lambda: {
        "status": "available", "version": "0.6.0", "reason": ""})


def test_fetch_returns_frame_provenance_and_normalises_evidence(monkeypatch):
    _install_fake_module(monkeypatch, lambda **kwargs: _FakeClient(**kwargs))
    result = adapter.fetch_boundary(
        "Region A", level="ADM1", allow_network=True, output_dir="/tmp/out")
    assert list(result["frame"]["name"]) == ["Region A"]
    assert result["dataset_id"] == "fake-dataset"
    assert result["warnings"] == ["fixture"]
    provenance = adapter.provenance_from_result(result)
    assert provenance["provider"] == "geoboundary"
    assert provenance["license"] == "MIT"
    assert provenance["license_url"] == "https://example.test/licence"
    assert provenance["license_details"]["attribution"] == "Example credit"
    assert provenance["sha256"] == "abc123"
    assert provenance["official"] is False
    assert "not a national authority" in provenance["official_reason"]


def test_fetch_forwards_country_hint_and_bbox(monkeypatch):
    calls = {}

    class Recording(_FakeClient):
        def resolve(self, query, **kwargs):
            calls["resolve"] = kwargs
            return list(self.regions)

        def fetch(self, region, **kwargs):
            calls["fetch"] = kwargs
            return _FakeDataset()

    _install_fake_module(monkeypatch, lambda **kwargs: Recording(**kwargs))
    adapter.fetch_boundary("Region A", allow_network=True,
                           country_hint="AAA", bbox=(1, 2, 3, 4))
    assert calls["resolve"]["country_hint"] == "AAA"
    assert calls["fetch"]["bbox"] == (1, 2, 3, 4)


def test_ambiguous_query_fetches_nothing(monkeypatch):
    class TwoRegions(_FakeClient):
        regions = [_FakeRegion(), _FakeRegion()]
        fetched = False

        def fetch(self, region, **kwargs):
            type(self).fetched = True
            return _FakeDataset()

    _install_fake_module(monkeypatch, lambda **kwargs: TwoRegions(**kwargs))
    with pytest.raises(adapter.GeoBoundaryAmbiguous) as excinfo:
        adapter.fetch_boundary("Region", allow_network=True)
    assert len(excinfo.value.candidates) == 2
    assert TwoRegions.fetched is False


def test_empty_query_raises_not_found(monkeypatch):
    class NoRegions(_FakeClient):
        regions = []

    _install_fake_module(monkeypatch, lambda **kwargs: NoRegions(**kwargs))
    with pytest.raises(adapter.GeoBoundaryNotFound):
        adapter.fetch_boundary("Nowhere", allow_network=True)


def test_real_sdk_surface_when_installed():
    if adapter.probe()["status"] != "available":
        pytest.skip("geoboundary is not installed; real integration is NOT_RUN")
    import geoboundary

    assert hasattr(geoboundary, "GeoBoundary")
    assert hasattr(geoboundary, "BoundaryDataset")
    assert getattr(geoboundary, "__version__", None) == "0.6.0"
    client = geoboundary.GeoBoundary()
    assert hasattr(client, "resolve") and hasattr(client, "fetch")
    assert hasattr(client, "__enter__") and hasattr(client, "__exit__")
