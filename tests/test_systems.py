"""Four visual systems: presets, defaults, validation and plan integration."""
from __future__ import annotations

import pytest

from gsvi.plan import plan_figure
from gsvi.presets import load_preset
from gsvi.systems import (
    SYSTEM_IDS,
    default_preset,
    get_system,
    list_systems,
    load_systems,
    preset_for,
    validate_systems,
)


def test_four_systems_are_declared():
    data = load_systems()
    assert data["schema"] == "gsvi-visual-systems/1"
    systems = list_systems()
    assert [system["id"] for system in systems] == list(SYSTEM_IDS)
    for system in systems:
        assert system["name"]
        assert system["description"]
        assert system["presets"]
        assert system["fonts"]["latin"]
        assert system["palettes"]["sequential"]
        assert system["layout"]["panel_label"] in ("lowercase", "uppercase")


def test_every_default_preset_loads_and_validates():
    issues = validate_systems()
    failures = [issue for issue in issues if issue["severity"] == "fail"]
    assert failures == []
    for system_id in SYSTEM_IDS:
        preset = load_preset(default_preset(system_id))
        assert preset.id == default_preset(system_id)
        assert preset_for(system_id).id == preset.id


def test_preset_for_rejects_cross_system_preset():
    with pytest.raises(ValueError):
        preset_for("academic", "gradient")
    with pytest.raises(KeyError):
        get_system("neon")


def test_plan_uses_the_system_default_preset():
    for system_id in SYSTEM_IDS:
        plan = plan_figure("Show a trend", visual_system=system_id)
        assert plan.typography["preset"] == default_preset(system_id)
        assert plan.visual_system == system_id


def test_plan_resolves_preset_to_its_system():
    plan = plan_figure("Show a trend", preset="cartography")
    assert plan.visual_system == "nature-editorial"
    plan = plan_figure("Show a trend", preset="3d")
    assert plan.visual_system == "modern-data"
