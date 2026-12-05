"""CLI wiring for plan, systems, sources and engine probes."""
from __future__ import annotations

import json

from gsvi import cli


def test_plan_command_emits_json(capsys):
    code = cli.main(["plan", "Show a trend", "--rows", "120",
                     "--time", "--json"])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["chart_type"]
    assert data["qa"]["scientific"]
    assert data["typography"]["preset"]


def test_systems_command_lists_four_systems(capsys):
    code = cli.main(["systems", "--json"])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data["systems"]) == 4
    assert {system["id"] for system in data["systems"]} == {
        "cute", "academic", "nature-editorial", "modern-data"}
    assert data["issues"] == []


def test_sources_command_reports_health_without_network(capsys):
    code = cli.main(["sources", "--health", "--json"])
    assert code == 0
    rows = json.loads(capsys.readouterr().out)
    assert rows
    assert all(row["url_status"] == "NOT_RUN" for row in rows)


def test_verify_engine_status_command(capsys):
    code = cli.main(["verify-engine", "matplotlib", "--status"])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["registered"] is True
    assert "applicable_tasks" in data
