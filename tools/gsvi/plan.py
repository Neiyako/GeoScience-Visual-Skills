"""Structured Figure Plan: the handoff between scientific intent and rendering.

The visual-director skill describes a workflow in prose. This module makes the
same decisions machine-readable: a plan records the research question, the
chart and statistics, colour and type roles, layout, engine, output spec and
the QA requirements. It also states assumptions and the questions that must be
answered before a scientifically ambiguous figure is produced.

The planner is deliberately conservative. If a critical fact (CRS, time axis,
sample size, uncertainty) is missing, it asks rather than inventing it.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

__all__ = [
    "DataProfile",
    "FigurePlan",
    "plan_figure",
    "write_plan",
]

VISUAL_SYSTEMS = ("cute", "academic", "nature-editorial", "modern-data")

_CHART_RULES = (
    ("model_evaluation", ("taylor", "target diagram", "model comparison", "模型评估")),
    ("distribution", ("distribution", "histogram", "density", "分布", "核密度")),
    ("relationship", ("correlation", "relationship", "scatter", "相关", "关系")),
    ("comparison", ("compare", "comparison", "difference between", "对比", "比较")),
    ("trend", ("trend", "time series", "change over time", "趋势", "时间序列")),
    ("composition", ("composition", "share", "proportion", "构成", "占比")),
    ("uncertainty", ("uncertainty", "confidence", "interval", "不确定性", "置信区间")),
    ("spatial", ("map", "spatial", "geographic", "地图", "空间")),
    ("terrain", ("terrain", "dem", "hillshade", "elevation", "地形", "高程")),
    ("volume", ("3d", "volume", "isosurface", "三维", "体渲染")),
)


def _classify(question: str) -> str:
    text = question.lower()
    for label, tokens in _CHART_RULES:
        if any(token in text for token in tokens):
            return label
    return "relationship"


@dataclass(frozen=True)
class DataProfile:
    """What the data actually is, supplied by the caller or a provider."""

    kind: str = "tabular"          # tabular | array | raster | vector | volume | dataset
    rows: int | None = None
    columns: tuple[str, ...] = ()
    has_time: bool | None = None
    has_space: bool | None = None
    has_crs: bool | None = None
    units: Mapping[str, str] = field(default_factory=dict)
    missing_fraction: float | None = None
    uncertainty: bool | None = None
    n_groups: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "rows": self.rows,
            "columns": list(self.columns),
            "has_time": self.has_time,
            "has_space": self.has_space,
            "has_crs": self.has_crs,
            "units": dict(self.units),
            "missing_fraction": self.missing_fraction,
            "uncertainty": self.uncertainty,
            "n_groups": self.n_groups,
        }


@dataclass
class FigurePlan:
    question: str
    figure_goal: str
    visual_system: str
    chart_type: str
    statistical_method: str | None
    dimensions: str              # 2D | 2.5D | 3D | animated
    data_mapping: dict[str, str]
    coordinate_axes: dict[str, str]
    colour_encoding: dict[str, str]
    palette_roles: dict[str, str]
    typography: dict[str, Any]
    legend: dict[str, str]
    layout: dict[str, Any]
    engine: str
    engine_fallback: list[str]
    output: dict[str, Any]
    qa: dict[str, list[str]]
    assumptions: list[str] = field(default_factory=list)
    questions: list[str] = field(default_factory=list)
    data_profile: DataProfile | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        if self.data_profile is None:
            data["data_profile"] = None
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> FigurePlan:
        payload = dict(data)
        profile = payload.pop("data_profile", None)
        if profile is not None:
            profile = DataProfile(
                kind=profile.get("kind", "tabular"),
                rows=profile.get("rows"),
                columns=tuple(profile.get("columns") or ()),
                has_time=profile.get("has_time"),
                has_space=profile.get("has_space"),
                has_crs=profile.get("has_crs"),
                units=profile.get("units") or {},
                missing_fraction=profile.get("missing_fraction"),
                uncertainty=profile.get("uncertainty"),
                n_groups=profile.get("n_groups"),
            )
        return cls(data_profile=profile, **payload)


def _system_for(preset: str | None, requested: str | None) -> str:
    from .systems import list_systems

    if requested:
        known = {system["id"] for system in list_systems()}
        if requested not in known:
            raise ValueError(f"visual_system must be one of {tuple(sorted(known))}")
        return requested
    if preset:
        for system in list_systems():
            if preset in (system.get("presets") or []):
                return system["id"]
        raise ValueError(f"preset {preset!r} does not belong to a visual system")
    return "cute"


def plan_figure(
    question: str,
    *,
    data_profile: DataProfile | None = None,
    audience: str = "journal",
    visual_system: str | None = None,
    preset: str | None = None,
    journal: str | None = None,
    n_panels: int = 1,
    requested_3d: bool = False,
    formats: Sequence[str] = ("png", "pdf"),
    width_mm: float | None = None,
    dpi: int = 300,
    engine: str | None = None,
    statistical_method: str | None = None,
    colour_encoding: Mapping[str, str] | None = None,
) -> FigurePlan:
    """Build a conservative figure plan from a scientific question and data."""
    if not str(question).strip():
        raise ValueError("question must be a non-empty string")
    family = _classify(question)
    assumptions: list[str] = []
    questions: list[str] = []

    profile = data_profile
    spatial = bool(profile and profile.has_space)
    has_crs = bool(profile and profile.has_crs)
    temporal = bool(profile and profile.has_time)
    if spatial and not has_crs:
        questions.append("Which CRS / projection should the spatial data use?")
    if profile and profile.units is not None and not profile.units:
        assumptions.append("No units declared; dimensional checks are NOT_RUN.")
    if profile and profile.rows is not None and profile.rows < 30:
        assumptions.append(f"Only {profile.rows} rows; inferential claims need a sample-size check.")

    if family == "spatial" or (family != "terrain" and spatial):
        chart_type = "choropleth / point map" if profile and profile.kind == "vector" else "spatial field map"
        distance = "2D"
        engine_choice = "cartopy"
        fallbacks = ["matplotlib", "geopandas"]
        stats = statistical_method or "spatial aggregation (state the aggregation rule)"
        axes = {"x": "longitude (°E)", "y": "latitude (°N)"}
        color = dict(colour_encoding or {"role": "sequential", "palette": "batlow"})
        qa_scientific = ["geo.crs", "geo.lonlat_range", "geo.geometry_valid",
                         "geo.boundary_provenance", "raster.nodata", "units"]
    elif family == "terrain":
        chart_type = "hillshade / elevation map"
        distance = "2.5D" if not requested_3d else "3D"
        engine_choice = "matplotlib" if distance == "2.5D" else "pyvista"
        fallbacks = ["matplotlib", "pyvista"]
        stats = statistical_method or "terrain metrics (slope, aspect, TRI, TPI)"
        axes = {"x": "easting (m)", "y": "northing (m)", "z": "elevation (m)"}
        color = dict(colour_encoding or {"role": "terrain", "palette": "gsvi-hypsometric"})
        qa_scientific = ["geo.crs", "raster.resolution", "raster.orientation",
                         "raster.nodata", "stats.interpolation"]
        if distance == "3D":
            assumptions.append("The third dimension encodes elevation; state the vertical "
                               "exaggeration and keep the camera parameters.")
    elif family == "volume" or (requested_3d and family not in ("distribution", "composition")):
        chart_type = "3D surface / isosurface / volume"
        distance = "3D"
        engine_choice = "pyvista"
        fallbacks = ["matplotlib"]
        stats = statistical_method or "scalar-field visualisation (state thresholds)"
        axes = {"x": "x (units)", "y": "y (units)", "z": "z (units)"}
        color = dict(colour_encoding or {"role": "sequential", "palette": "cividis"})
        qa_scientific = ["array.finite", "array.constant", "units", "stats.color_range"]
        assumptions.append("3D is used only because the third dimension encodes a real variable.")
    elif family == "model_evaluation":
        chart_type = "Taylor diagram"
        distance = "2D"
        engine_choice = "matplotlib"
        fallbacks = ["seaborn"]
        stats = statistical_method or "Taylor statistics (correlation, standard deviation, RMS)"
        axes = {"x": "correlation (angular)", "y": "standard deviation (radial)"}
        color = dict(colour_encoding or {"role": "qualitative", "palette": "okabe-ito"})
        qa_scientific = ["stats.sample_size", "stats.effect_size", "units"]
    elif family == "distribution":
        chart_type = "histogram / violin / ECDF"
        distance = "2D"
        engine_choice = "matplotlib"
        fallbacks = ["seaborn"]
        stats = statistical_method or "distribution summary (state estimator and bin rule)"
        axes = {"x": "value (unit)", "y": "density / count"}
        color = dict(colour_encoding or {"role": "sequential", "palette": "batlow"})
        qa_scientific = ["data.missing", "data.outliers", "array.constant", "stats.sample_size", "units"]
    elif family == "composition":
        chart_type = "stacked area / bar"
        distance = "2D"
        engine_choice = "matplotlib"
        fallbacks = ["seaborn"]
        stats = statistical_method or "composition shares (state denominator)"
        axes = {"x": "time / category", "y": "share (%)"}
        color = dict(colour_encoding or {"role": "qualitative", "palette": "okabe-ito"})
        qa_scientific = ["data.shape", "data.missing", "units"]
        assumptions.append("Shares must sum to a stated denominator.")
    elif family == "trend":
        chart_type = "line / time-series decomposition"
        distance = "2D"
        engine_choice = "matplotlib"
        fallbacks = ["seaborn", "plotly"]
        stats = statistical_method or "trend estimator (state method and uncertainty)"
        axes = {"x": "time (unit)", "y": "value (unit)"}
        color = dict(colour_encoding or {"role": "sequential", "palette": "batlow"})
        qa_scientific = ["time.order", "data.missing", "stats.uncertainty", "units"]
    elif family == "uncertainty":
        chart_type = "interval / fan chart"
        distance = "2D"
        engine_choice = "matplotlib"
        fallbacks = ["seaborn"]
        stats = statistical_method or "interval estimate (state confidence level and method)"
        axes = {"x": "time / category", "y": "estimate (unit)"}
        color = dict(colour_encoding or {"role": "sequential", "palette": "batlow"})
        qa_scientific = ["stats.ci", "stats.uncertainty", "units"]
    elif family == "comparison":
        chart_type = "bar / box / error-bar comparison"
        distance = "2D"
        engine_choice = "matplotlib"
        fallbacks = ["seaborn"]
        stats = statistical_method or "group comparison (state test, effect size, correction)"
        axes = {"x": "group", "y": "response (unit)"}
        color = dict(colour_encoding or {"role": "qualitative", "palette": "okabe-ito"})
        qa_scientific = ["stats.sample_size", "stats.effect_size",
                         "stats.multiple_comparisons", "units"]
    else:  # relationship
        chart_type = "scatter / correlation matrix"
        distance = "2D"
        engine_choice = "matplotlib"
        fallbacks = ["seaborn"]
        stats = statistical_method or "correlation (state coefficient, n and uncertainty)"
        axes = {"x": "predictor (unit)", "y": "response (unit)"}
        color = dict(colour_encoding or {"role": "sequential", "palette": "batlow"})
        qa_scientific = ["stats.sample_size", "stats.causal_claim", "data.outliers", "units"]

    if profile is None:
        questions.append("What are the data kind, dimensions, units and missingness?")
    if family in ("trend", "uncertainty") and not temporal:
        questions.append("Which column is the time axis, and is it monotonic?")
    if (family in ("distribution", "comparison", "relationship")) and profile and profile.rows is None:
        questions.append("What is the sample size?")

    system = _system_for(preset, visual_system)
    from .systems import default_preset as _default_preset

    preset_id = preset or _default_preset(system)
    if journal and system == "cute":
        assumptions.append(
            f"{journal} target was requested but the cute font system is active; "
            "switch every preset's font stack to a formal theme before submission.")

    width = width_mm
    if width is None:
        width = {"nature": 183.0 if n_panels > 1 else 89.0,
                 "science": 183.0 if n_panels > 1 else 55.0,
                 "agu": 190.0}.get(journal or "", 183.0 if n_panels > 1 else 89.0)
    height = width * 0.62 if n_panels == 1 else width * 0.78
    if distance == "3D":
        height = width * 0.66

    palette_roles = {"categorical": "okabe-ito", "sequential": "batlow",
                     "diverging": "vik", "cyclic": "twilight"}
    if system == "cute":
        palette_roles.update({"categorical": "gsvi-pastel", "sequential": "batlow"})
    if family in ("spatial", "terrain"):
        palette_roles["terrain"] = "gsvi-hypsometric"

    qa_visual = ["font_size_variety", "type_hierarchy", "legend_occlusion",
                 "panel_spacing", "whitespace_balance", "canvas_ratio",
                 "grayscale_separation", "cvd_separation", "text_contrast"]
    if journal:
        qa_visual += ["journal_width", "journal_dpi", "journal_format"]

    return FigurePlan(
        question=str(question).strip(),
        figure_goal=f"Support the decision stated in: {question.strip()}",
        visual_system=system,
        chart_type=chart_type,
        statistical_method=stats,
        dimensions=distance,
        data_mapping={"x": "independent variable", "y": "dependent variable",
                      "colour": color["role"], "facet": "group (if present)"},
        coordinate_axes=axes,
        colour_encoding=color,
        palette_roles=palette_roles,
        typography={"preset": preset_id, "minimum_pt": 5.0,
                    "unit_style": "thin space before units, ° attached"},
        legend={"position": "inside axes if space allows; otherwise below",
                "direct_labels_when": "<= 4 categories"},
        layout={"panels": n_panels,
                "panel_labels": "[a, b, c, d]" if n_panels > 1 else [],
                "shared_colorbar": n_panels > 1},
        engine=engine or engine_choice,
        engine_fallback=[e for e in fallbacks if e != (engine or engine_choice)],
        output={"formats": list(formats), "dpi": int(dpi),
                "width_mm": float(width), "height_mm": round(float(height), 1),
                "width_rule": "single 89 mm / double 183 mm unless the venue differs"},
        qa={"scientific": qa_scientific, "visual": qa_visual,
            "verdicts": ["PASS", "CONDITIONAL_PASS", "FAIL",
                         "INSUFFICIENT_EVIDENCE", "NOT_RUN"]},
        assumptions=assumptions,
        questions=questions,
        data_profile=profile,
    )


def write_plan(plan: FigurePlan | Mapping[str, Any], path: str | Path) -> Path:
    """Write a figure plan as UTF-8 JSON next to the output."""
    data = plan.to_dict() if isinstance(plan, FigurePlan) else dict(plan)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n",
                    encoding="utf-8")
    return path
