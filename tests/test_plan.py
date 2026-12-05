"""Figure Plan: routing, engine choice, QA requirements and honest questions."""
from __future__ import annotations

import json

import pytest

from gsvi.plan import DataProfile, FigurePlan, plan_figure, write_plan


def test_spatial_question_routes_to_cartography_and_geo_qa():
    profile = DataProfile(kind="vector", rows=120, has_space=True, has_crs=True,
                          units={"population": "count"})
    plan = plan_figure("Map the provincial population pattern", data_profile=profile,
                       preset="cartography")
    assert "map" in plan.chart_type
    assert plan.engine == "cartopy"
    assert plan.visual_system == "nature-editorial"
    assert "geo.crs" in plan.qa["scientific"]
    assert "geo.boundary_provenance" in plan.qa["scientific"]
    assert plan.questions == []


def test_spatial_without_crs_asks_before_drawing():
    profile = DataProfile(kind="vector", has_space=True, has_crs=False)
    plan = plan_figure("Map the study area", data_profile=profile)
    assert any("CRS" in question for question in plan.questions)


def test_terrain_defaults_to_25d_and_pyvista_only_when_3d_requested():
    profile = DataProfile(kind="raster", has_space=True, has_crs=True)
    flat = plan_figure("Show terrain relief", data_profile=profile)
    assert flat.dimensions == "2.5D"
    assert flat.engine == "matplotlib"
    assert flat.palette_roles["terrain"] == "gsvi-hypsometric"

    three = plan_figure("Show terrain relief", data_profile=profile, requested_3d=True)
    assert three.dimensions == "3D"
    assert three.engine == "pyvista"
    assert any("third dimension" in item for item in three.assumptions)


def test_distribution_and_model_evaluation_charts():
    distribution = plan_figure(
        "Show the distribution of species richness",
        data_profile=DataProfile(kind="tabular", rows=200, has_time=False),
    )
    assert "histogram" in distribution.chart_type
    assert "stats.sample_size" in distribution.qa["scientific"]

    taylor = plan_figure("Compare models with a Taylor diagram",
                         data_profile=DataProfile(kind="tabular", rows=140))
    assert taylor.chart_type == "Taylor diagram"
    assert "stats.effect_size" in taylor.qa["scientific"]


def test_causal_question_is_flagged_for_statistical_review():
    plan = plan_figure("Show the relationship between warming and yield",
                       data_profile=DataProfile(kind="tabular", rows=90))
    assert "stats.causal_claim" in plan.qa["scientific"]


def test_missing_profile_asks_for_data_inventory():
    plan = plan_figure("Make a summary figure")
    assert any("data kind" in question for question in plan.questions)
    assert plan.visual_system == "cute"
    assert plan.typography["preset"] == "comic"


def test_visual_systems_map_to_presets():
    academic = plan_figure("Show a trend", visual_system="academic")
    assert academic.typography["preset"] == "chinese-academic"
    modern = plan_figure("Show a trend", visual_system="modern-data")
    assert modern.typography["preset"] == "gradient"
    with pytest.raises(ValueError):
        plan_figure("Show a trend", visual_system="neon")


def test_journal_width_and_qa_requirements():
    plan = plan_figure("Show a trend", journal="nature", n_panels=1)
    assert plan.output["width_mm"] == 89.0
    assert "journal_width" in plan.qa["visual"]
    double = plan_figure("Show a trend", journal="nature", n_panels=2)
    assert double.output["width_mm"] == 183.0


def test_plan_roundtrip_and_write(tmp_path):
    plan = plan_figure("Map rainfall", data_profile=DataProfile(
        kind="raster", has_space=True, has_crs=True, units={"rain": "mm"}))
    data = plan.to_dict()
    assert isinstance(data, dict)
    assert FigurePlan.from_dict(data).to_dict() == data
    path = write_plan(plan, tmp_path / "figure-plan.json")
    written = json.loads(path.read_text(encoding="utf-8"))
    assert written["chart_type"] == plan.chart_type
    assert written["qa"]["verdicts"][-1] == "NOT_RUN"
