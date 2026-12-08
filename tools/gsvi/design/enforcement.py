"""Policy application, safe auto-correction and the STRICT delivery gate."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from ..qa.report import Check, aggregate
from .auditor import _panel_texts, _text_roles, _visible_texts, _weight_name
from .levels import (
    DeliveryRejected,
    DesignComplianceError,
    DesignPolicy,
    EnforcementLevel,
    EnforcementResult,
)
from .tokens import DesignTokens

__all__ = [
    "auto_correct_figure",
    "enforce_design",
    "quarantine_outputs",
    "raise_for_result",
]


def _violations(checks: Sequence[Check]) -> list[Check]:
    return [c for c in checks
            if c.status in ("fail", "warn")
            or (c.status == "not_run" and c.required)]


def enforce_design(checks: Sequence[Check], policy: DesignPolicy) -> EnforcementResult:
    """Apply an enforcement policy to a list of design checks."""
    report = aggregate(list(checks), {"level": policy.level.value})
    violations = _violations(checks)
    rejected: list[dict[str, Any]] = []
    applied: list[dict[str, Any]] = []
    for item in violations:
        row = item.as_dict()
        exception = policy.exception_for(item.id)
        if exception is not None:
            applied.append({**exception.as_dict(), "check_id": item.id})
        else:
            rejected.append(row)
    accepted = not rejected
    notes = [f"design verdict {report['verdict']} at {policy.level.value}"]
    if applied:
        notes.append(f"{len(applied)} documented exception(s) applied")
    if rejected:
        notes.append(f"{len(rejected)} violation(s) not covered by an exception")
    return EnforcementResult(
        level=policy.level,
        verdict=report["verdict"],
        accepted=accepted,
        violations=[item.as_dict() for item in violations],
        applied_exceptions=applied,
        rejected=rejected,
        notes=notes,
    )


def raise_for_result(result: EnforcementResult, checks: Sequence[Check],
                     policy: DesignPolicy) -> None:
    if result.accepted:
        return
    report = aggregate(list(checks), {"level": policy.level.value})
    ids = [row["id"] for row in result.rejected]
    raise DesignComplianceError(
        f"design compliance rejected at {policy.level.value}: "
        + ", ".join(ids[:8]) + ("..." if len(ids) > 8 else ""),
        report=report,
        violations=result.rejected,
        level=policy.level,
    )


def _set_spines(ax, tokens: DesignTokens) -> None:
    wanted = set(str(x) for x in tokens.axes.get("spines", ["left", "bottom"]))
    for name, spine in ax.spines.items():
        spine.set_visible(name in wanted)
        if name in wanted:
            spine.set_color(tokens.axes_edgecolor)
            spine.set_linewidth(float(tokens.axes.get("linewidth_pt", 0.6)))


def _fix_text_family(texts, tokens: DesignTokens) -> list[str]:
    fixes: list[str] = []
    family = list(tokens.fonts.rc_family)
    for text in texts:
        try:
            current = list(text.get_fontfamily())
        except Exception:
            current = []
        first = str(current[0]) if current else ""
        if not tokens.fonts.first_family_allowed(first, str(text.get_text())):
            text.set_fontfamily(family)
            fixes.append(f"font family -> {tokens.fonts.primary_latin}")
    return fixes


def _fix_text_sizes(texts, roles, tokens: DesignTokens) -> list[str]:
    expected = {
        "title": tokens.fonts.title_size,
        "label": tokens.fonts.label_size,
        "tick": tokens.fonts.tick_size,
        "legend": tokens.fonts.legend_size,
        "panel": tokens.fonts.panel_size,
    }
    minimum = float(tokens.constitution.fonts.get("min_size_pt", 6.0))
    fixes: list[str] = []
    for text in texts:
        role = roles.get(id(text))
        target = expected.get(role)
        size = float(text.get_fontsize())
        if target is not None and abs(size - target) > 0.51:
            text.set_fontsize(target)
            fixes.append(f"{role} size -> {target:g} pt")
        elif size < minimum:
            text.set_fontsize(minimum)
            fixes.append(f"minimum size -> {minimum:g} pt")
    return fixes


def _fix_text_weights(texts, roles, tokens: DesignTokens) -> list[str]:
    expected = {
        "title": tokens.fonts.title_weight,
        "panel": tokens.fonts.panel_weight,
        "label": tokens.fonts.label_weight,
        "tick": "normal",
        "legend": "normal",
    }
    fixes: list[str] = []
    for text in texts:
        role = roles.get(id(text))
        wanted = expected.get(role)
        if wanted is not None and _weight_name(text) != str(wanted).lower():
            text.set_fontweight(wanted)
            fixes.append(f"{role} weight -> {wanted}")
    return fixes


def auto_correct_figure(
    fig,
    tokens: DesignTokens,
    checks: Sequence[Check],
) -> tuple[list[str], list[str]]:
    """Apply only safe, non-semantic corrections.

    Fonts, sizes, weights, backgrounds, frames, ticks, grids and legends are
    safe to snap to tokens. Data colours, gradients and figure size are never
    silently changed: they carry encoding or layout meaning. The caller must
    re-audit and raise if anything remains.
    """
    failed = {item.id for item in _violations(checks)}
    fixes: list[str] = []
    unfixable: list[str] = []

    texts = _visible_texts(fig)
    roles = _text_roles(fig)
    if failed & {"design.font_family_declared", "design.font_family_known",
                 "design.font_actual_file"}:
        fixes += _fix_text_family(texts, tokens)
    if failed & {"design.font_sizes", "design.font_role_sizes"}:
        fixes += _fix_text_sizes(texts, roles, tokens)
    if "design.font_weights" in failed:
        fixes += _fix_text_weights(texts, roles, tokens)

    if "design.background" in failed:
        fig.patch.set_facecolor(tokens.background)
        fixes.append(f"figure background -> {tokens.background}")
    if "design.axes_background" in failed:
        for ax in fig.axes:
            if hasattr(ax, "_colorbar"):
                continue
            color = tokens.axes_facecolor
            if ax.__class__.__name__ == "GeoAxes" or hasattr(ax, "gridlines"):
                color = str(tokens.map.get("water", color))
            ax.set_facecolor(color)
            fixes.append(f"axes background -> {color}")
    if "design.axes_frame" in failed:
        for ax in fig.axes:
            if hasattr(ax, "_colorbar"):
                continue
            _set_spines(ax, tokens)
            fixes.append("spines -> preset")
    if "design.axes_ticks" in failed:
        for ax in fig.axes:
            if hasattr(ax, "_colorbar"):
                continue
            ax.tick_params(
                direction=tokens.axes.get("tick_direction", "out"),
                length=float(tokens.axes.get("tick_length_pt", 3.0)),
                width=float(tokens.axes.get("tick_width_pt", 0.6)),
            )
            fixes.append("ticks -> preset")
    if "design.axes_grid" in failed:
        enabled = bool(tokens.axes.get("grid", False))
        for ax in fig.axes:
            if hasattr(ax, "_colorbar"):
                continue
            if enabled:
                ax.grid(True, color=tokens.grid_color,
                        linewidth=float(tokens.axes.get("grid_linewidth_pt", 0.4)),
                        alpha=float(tokens.axes.get("grid_alpha", 0.8)))
            else:
                ax.grid(False)
            fixes.append(f"grid -> {'on' if enabled else 'off'}")
    if "design.legend" in failed:
        for ax in fig.axes:
            legend = ax.get_legend()
            if legend is None:
                continue
            legend.set_frame_on(bool(tokens.legend.get("frame", False)))
            legend.get_frame().set_edgecolor(
                str(tokens.legend.get("edgecolor", "#cccccc")))
            fixes.append("legend frame -> preset")
    if "design.colorbar" in failed:
        for ax in fig.axes:
            cb = getattr(ax, "_colorbar", None)
            if cb is None:
                continue
            cb.outline.set_visible(bool(tokens.colorbar.get("outline", False)))
            for label in cb.ax.get_yticklabels() + cb.ax.get_xticklabels():
                label.set_fontsize(float(tokens.colorbar.get(
                    "tick_labelsize", tokens.fonts.tick_size)))
            for label in (cb.ax.yaxis.label, cb.ax.xaxis.label):
                label.set_fontsize(float(tokens.colorbar.get(
                    "label_size", tokens.fonts.label_size)))
            fixes.append("colorbar -> preset")
    if "design.panel_labels" in failed:
        for text in _panel_texts(texts, roles, tokens):
            text.set_fontsize(tokens.fonts.panel_size)
            text.set_fontweight(tokens.fonts.panel_weight)
            if text.axes is not None:
                text.set_position(tuple(tokens.panels.get(
                    "label_position", [-0.10, 1.02])))
            fixes.append("panel labels -> preset")

    for check_id in failed:
        if check_id in {
            "design.font_availability",
            "design.colors_approved",
            "design.gradient_approved",
            "design.gradient_interpolation",
            "design.gradient_required",
            "design.palette_roles",
            "design.figure_size",
            "design.layout",
            "design.theme_initialized",
            "design.adapter_initialized",
            "design.rc_matches_tokens",
            "design.tokens_present",
        }:
            unfixable.append(check_id)

    # De-duplicate while keeping order.
    fixes = list(dict.fromkeys(fixes))
    unfixable = list(dict.fromkeys(unfixable))
    return fixes, unfixable


def quarantine_outputs(stem: str | Path, files: Iterable[str | Path]) -> Path:
    """Move a rejected output set to ``.gsvi-rejected/<stem>/``.

    Returns the quarantine directory. The delivery stem is left without any
    artifact, sidecar or report, so a failed STRICT run cannot be mistaken for
    a delivered figure.
    """
    stem = Path(stem)
    rejected = stem.parent / ".gsvi-rejected" / stem.name
    rejected.mkdir(parents=True, exist_ok=True)
    candidates: list[Path] = [Path(f) for f in files]
    for suffix in (".meta.json", ".qa.json", ".visual-qa.json",
                   ".scientific-qa.json", ".design-qa.json"):
        candidates.append(stem.with_suffix(suffix))
    moved: list[Path] = []
    for path in candidates:
        if not path.exists():
            continue
        target = rejected / path.name
        try:
            os.replace(path, target)
            moved.append(target)
        except Exception as exc:
            raise DeliveryRejected(
                f"could not quarantine {path}: {type(exc).__name__}: {exc}",
                rejected_dir=str(rejected),
                files=[str(p) for p in moved],
            ) from exc
    return rejected
