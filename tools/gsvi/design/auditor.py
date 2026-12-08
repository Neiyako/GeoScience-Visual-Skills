"""Design Compliance Auditor.

The auditor inspects what was actually rendered, not what the source declared.
It works on three evidence surfaces:

- a live Matplotlib figure (actual resolved font files, artist colours, cmap
  types, background, frames, legends, layout);
- SVG and PDF artifacts (embedded font names, text/fill/stroke colours,
  gradient stops, page geometry);
- PNG/TIFF artifacts (background, dominant colour membership, opacity).

Checks are emitted in the ``design`` category. They are independent of the
scientific and visual QA categories; a design PASS is not a scientific PASS.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import numpy as np

from ..colorspace import delta_e76, rgb_to_lab, rgb_to_hex
from ..qa.report import Check, aggregate, check
from .levels import DesignPolicy
from .tokens import DesignTokens, _normalize_hex, contains_cjk, normalize_family

__all__ = [
    "audit_artifact",
    "audit_artifacts",
    "audit_batch",
    "audit_figure",
    "design_report",
]

_RASTER_SUFFIXES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".gif"}
_MPL_RC_KEYS = (
    "font.family",
    "font.size",
    "axes.titlesize",
    "axes.labelsize",
    "xtick.labelsize",
    "ytick.labelsize",
    "legend.fontsize",
    "figure.facecolor",
    "axes.facecolor",
    "axes.edgecolor",
    "axes.linewidth",
    "axes.grid",
    "image.cmap",
    "mathtext.fontset",
    "svg.fonttype",
    "pdf.fonttype",
    "savefig.transparent",
)
_PANEL_LETTERS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
_QUALITATIVE_ROLES = ("categorical",)
# Matplotlib's default categorical palette. A figure that "looks fine" but kept
# these colours has bypassed the preset; detect them even when a visually close
# approved colour would pass the raster tolerance.
_MPL_DEFAULT_PALETTE = {
    "tab:blue": "#1f77b4",
    "tab:orange": "#ff7f0e",
    "tab:green": "#2ca02c",
    "tab:red": "#d62728",
    "tab:purple": "#9467bd",
    "tab:brown": "#8c564b",
    "tab:pink": "#e377c2",
    # tab:gray is deliberately omitted: neutral greys occur in text
    # antialiasing and are not by themselves evidence of a palette bypass.
    "tab:olive": "#bcbd22",
    "tab:cyan": "#17becf",
}


def _status(ok: bool | None, warn: bool = False) -> str:
    if ok is None:
        return "not_run"
    if ok:
        return "pass"
    return "warn" if warn else "fail"


def _check(check_id: str, ok: bool | None, message: str, *, warn: bool = False,
           evidence: Mapping[str, Any] | None = None,
           required: bool = True) -> Check:
    return Check(
        id=check_id,
        category="design",
        status=_status(ok, warn=warn),
        message=message,
        evidence=dict(evidence or {}),
        required=required,
    )


# --------------------------------------------------------------------------- live figure


def _visible_texts(fig) -> list:
    from matplotlib.text import Text

    return [t for t in fig.findobj(Text)
            if t.get_visible() and str(t.get_text()).strip()]


def _text_roles(fig) -> dict[int, str]:
    roles: dict[int, str] = {}
    for ax in fig.axes:
        cb = getattr(ax, "_colorbar", None)
        if cb is not None:
            for t in cb.ax.get_yticklabels() + cb.ax.get_xticklabels():
                if str(t.get_text()).strip():
                    roles[id(t)] = "tick"
            roles[id(cb.ax.yaxis.label)] = "label"
            roles[id(cb.ax.xaxis.label)] = "label"
            continue
        for t in (ax.get_xticklabels() + ax.get_yticklabels()
                  + ax.get_xticklabels(minor=True) + ax.get_yticklabels(minor=True)):
            if str(t.get_text()).strip():
                roles[id(t)] = "tick"
        roles[id(ax.xaxis.label)] = "label"
        roles[id(ax.yaxis.label)] = "label"
        roles[id(ax.title)] = "title"
        legend = ax.get_legend()
        if legend is not None:
            for t in legend.get_texts():
                roles[id(t)] = "legend"
            roles[id(legend.get_title())] = "legend"
        for t in ax.texts:
            roles.setdefault(id(t), "annotation")
    suptitle = getattr(fig, "_suptitle", None)
    if suptitle is not None:
        roles[id(suptitle)] = "title"
    return roles


def _panel_texts(texts, roles, tokens: DesignTokens) -> list:
    """Identify panel-letter candidates by content, not by already-correct style.

    Filtering on the token size/weight first would let a wrong-size or
    wrong-weight letter hide from the audit entirely.
    """
    found = []
    for t in texts:
        text = str(t.get_text()).strip()
        if len(text) != 1 or text not in _PANEL_LETTERS:
            continue
        if roles.get(id(t)) in ("tick", "label", "legend", "title"):
            continue
        if getattr(t, "axes", None) is None:
            continue
        found.append(t)
    return found


def _weight_name(text_obj) -> str:
    try:
        value = text_obj.get_fontweight()
    except Exception:
        return "normal"
    if isinstance(value, (int, float)):
        return "bold" if float(value) >= 600 else "normal"
    return str(value).strip().lower()


def _font_file(text_obj) -> str | None:
    import warnings

    from matplotlib import font_manager as fm

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return str(fm.findfont(text_obj.get_fontproperties(), fallback_to_default=False))
    except Exception:
        return None


def _file_family(path: str) -> str | None:
    return _file_family_cached(path)


@lru_cache(maxsize=256)
def _file_family_cached(path: str) -> str | None:
    from matplotlib import font_manager as fm

    try:
        return fm.FontProperties(fname=path).get_name()
    except Exception:
        return None


def _check_theme(fig, tokens: DesignTokens, require_theme: bool) -> list[Check]:
    checks: list[Check] = []
    fingerprint = getattr(fig, "_gsvi_design", None)
    adapter = getattr(fig, "_gsvi_adapter", None)
    if require_theme:
        if not fingerprint:
            checks.append(_check(
                "design.theme_initialized", False,
                "figure was not created through a DesignSession/rendering adapter",
                evidence={"expected_fingerprint": tokens.fingerprint,
                          "adapter": adapter},
            ))
        elif str(fingerprint) != tokens.fingerprint:
            checks.append(_check(
                "design.theme_initialized", False,
                "figure token fingerprint does not match this session",
                evidence={"actual": fingerprint, "expected": tokens.fingerprint},
            ))
        else:
            checks.append(_check(
                "design.theme_initialized", True,
                "figure carries the current design fingerprint",
                evidence={"fingerprint": fingerprint, "adapter": adapter},
            ))
        checks.append(_check(
            "design.adapter_initialized", adapter in ("matplotlib", "seaborn"),
            f"rendering adapter is {adapter!r}" if adapter
            else "no rendering adapter recorded on the figure",
            evidence={"adapter": adapter},
        ))
    else:
        checks.append(_check(
            "design.theme_initialized", None,
            "theme-initialization evidence unavailable for an externally supplied figure",
            required=False,
        ))

    if not require_theme:
        return checks
    if not bool(getattr(fig, "_gsvi_rc_active", False)):
        checks.append(_check(
            "design.rc_matches_tokens", None,
            "global rc context is not active; figure-level token checks still apply",
            required=False,
        ))
        return checks
    import matplotlib

    expected = tokens.expected_rc()
    mismatches: list[dict[str, Any]] = []
    for key in _MPL_RC_KEYS:
        if key not in expected:
            continue
        actual = matplotlib.rcParams.get(key)
        want = expected[key]
        if key == "axes.prop_cycle":
            actual = list(actual.by_key().get("color", []))
            want = list(want.by_key().get("color", []))
        if isinstance(want, (list, tuple)):
            want = list(want)
            actual = list(actual) if isinstance(actual, (list, tuple)) else actual
        if actual != want:
            mismatches.append({"rc": key, "actual": actual, "expected": want})
    checks.append(_check(
        "design.rc_matches_tokens", not mismatches,
        f"{len(mismatches)} rcParam(s) differ from the token set" if mismatches
        else "rcParams match the token set",
        evidence={"mismatches": mismatches[:12]},
    ))
    return checks


def _check_fonts(fig, tokens: DesignTokens, texts, roles) -> list[Check]:
    checks: list[Check] = []
    bad_first: list[dict[str, Any]] = []
    unknown: list[dict[str, Any]] = []
    bad_file: list[dict[str, Any]] = []
    for t in texts:
        text = str(t.get_text())
        try:
            families = list(t.get_fontfamily())
        except Exception:
            families = []
        if not families:
            bad_first.append({"text": text[:40], "families": []})
            continue
        first = str(families[0])
        if not tokens.fonts.first_family_allowed(first, text):
            bad_first.append({"text": text[:40], "first": first,
                              "primary_latin": tokens.fonts.primary_latin,
                              "primary_cjk": tokens.fonts.primary_cjk})
        for family in families:
            if not tokens.fonts.family_known(str(family)):
                unknown.append({"text": text[:40], "family": str(family)})
        if "$" in text:
            # Mathtext uses the configured math fontset; its glyph files are not
            # the text family. The fontset itself is checked through rcParams.
            continue
        path = _font_file(t)
        if path is None:
            continue
        family = _file_family(path)
        if family:
            allowed_primary = {
                normalize_family(tokens.fonts.primary_latin),
                normalize_family(tokens.fonts.primary_cjk),
            }
            if normalize_family(family) not in allowed_primary:
                bad_file.append({
                    "text": text[:40],
                    "declared": first,
                    "file_family": family,
                    "file": path,
                })
        elif path not in tokens.fonts.allowed_files:
            bad_file.append({
                "text": text[:40],
                "declared": first,
                "file": path,
                "allowed_sample": sorted(tokens.fonts.allowed_files)[:4],
            })

    checks.append(_check(
        "design.font_family_declared", not bad_first,
        f"{len(bad_first)} text object(s) do not use the approved primary face" if bad_first
        else "every text object declares the approved primary face first",
        evidence={"violations": bad_first[:10],
                  "primary_latin": tokens.fonts.primary_latin,
                  "primary_cjk": tokens.fonts.primary_cjk},
    ))
    checks.append(_check(
        "design.font_family_known", not unknown,
        f"{len(unknown)} declaration(s) use a family outside the preset chain" if unknown
        else "all declared families are in the preset chain",
        evidence={"violations": unknown[:10],
                  "allowed": sorted(tokens.fonts.allowed_families)},
    ))
    checks.append(_check(
        "design.font_actual_file", not bad_file,
        f"{len(bad_file)} text object(s) resolved to an unapproved font file" if bad_file
        else "every resolvable text object maps to an approved font file",
        evidence={"violations": bad_file[:10]},
    ))

    availability_ok = (tokens.fonts.resolved_latin.family is not None
                       and tokens.fonts.resolved_cjk.family is not None)
    fixed_ok = (
        normalize_family(tokens.fonts.primary_latin)
        == normalize_family(tokens.constitution.fixed_latin)
        and normalize_family(tokens.fonts.primary_cjk)
        == normalize_family(tokens.constitution.fixed_cjk)
    )
    if tokens.user_font_override or tokens.custom:
        fixed_ok = True
    checks.append(_check(
        "design.font_availability", availability_ok and fixed_ok and not tokens.fonts.fallback_used,
        (
            "fixed primary faces resolved"
            if fixed_ok and availability_ok and not tokens.fonts.fallback_used
            else "font fallback is in use; the fixed primary face did not resolve"
        ),
        warn=tokens.fonts.fallback_used,
        evidence={
            "latin": tokens.fonts.resolved_latin.as_dict(),
            "cjk": tokens.fonts.resolved_cjk.as_dict(),
            "fixed_latin": tokens.constitution.fixed_latin,
            "fixed_cjk": tokens.constitution.fixed_cjk,
            "user_font_override": dict(tokens.user_font_override),
        },
    ))

    sizes = sorted({round(float(t.get_fontsize()), 2) for t in texts})
    hard_min = float(tokens.constitution.fonts.get("hard_min_size_pt", 4.5))
    min_pt = float(tokens.constitution.fonts.get("min_size_pt", 6.0))
    below = [{"text": str(t.get_text())[:40], "size": round(float(t.get_fontsize()), 2)}
             for t in texts if float(t.get_fontsize()) < min_pt]
    hard_below = [row for row in below if row["size"] < hard_min]
    too_many = len(sizes) > int(tokens.constitution.fonts.get("max_distinct_sizes", 6))
    hierarchy = (max(sizes) / min(sizes)) if sizes and min(sizes) > 0 else 0.0
    hierarchy_ok = hierarchy >= float(tokens.constitution.fonts.get("hierarchy_ratio_min", 1.25))
    checks.append(_check(
        "design.font_sizes", not below and not too_many and hierarchy_ok,
        (
            f"{len(below)} text object(s) below {min_pt:g} pt" if below
            else (f"{len(sizes)} distinct sizes exceed the token budget" if too_many
                  else (f"type hierarchy ratio {hierarchy:.2f} is too weak"
                        if not hierarchy_ok else f"type sizes pass ({sizes})"))
        ),
        evidence={"sizes_pt": sizes, "below_min": below[:10],
                  "hard_min_pt": hard_min, "min_pt": min_pt,
                  "hierarchy_ratio": round(float(hierarchy), 3)},
    ))

    expected = {
        "title": tokens.fonts.title_size,
        "label": tokens.fonts.label_size,
        "tick": tokens.fonts.tick_size,
        "legend": tokens.fonts.legend_size,
        "panel": tokens.fonts.panel_size,
    }
    wrong_role: list[dict[str, Any]] = []
    for t in texts:
        role = roles.get(id(t))
        if role not in expected:
            continue
        actual = float(t.get_fontsize())
        if abs(actual - expected[role]) > 0.51:
            wrong_role.append({"role": role, "text": str(t.get_text())[:40],
                               "size": round(actual, 2),
                               "expected": round(expected[role], 2)})
    checks.append(_check(
        "design.font_role_sizes", not wrong_role,
        f"{len(wrong_role)} text object(s) use the wrong size for their role" if wrong_role
        else "title, label, tick, legend and panel sizes match their tokens",
        evidence={"violations": wrong_role[:10]},
    ))

    expected_weights = {
        "title": tokens.fonts.title_weight,
        "panel": tokens.fonts.panel_weight,
        "label": tokens.fonts.label_weight,
        "tick": "normal",
        "legend": "normal",
    }
    wrong_weight: list[dict[str, Any]] = []
    for t in texts:
        role = roles.get(id(t))
        if role not in expected_weights:
            continue
        expected_weight = str(expected_weights[role]).lower()
        actual_weight = _weight_name(t)
        if actual_weight != expected_weight:
            wrong_weight.append({"role": role, "text": str(t.get_text())[:40],
                                 "weight": actual_weight, "expected": expected_weight})
    checks.append(_check(
        "design.font_weights", not wrong_weight,
        f"{len(wrong_weight)} text object(s) use the wrong weight" if wrong_weight
        else "title/panel bold and body normal match the tokens",
        evidence={"violations": wrong_weight[:10]},
    ))
    return checks


def _iter_artist_colors(fig) -> Iterable[tuple[str, Any, str]]:
    """Yield (artist_kind, colour, description) for visible artist colours."""
    yield "figure", fig.patch.get_facecolor(), "figure background"
    for ax in fig.axes:
        cb = getattr(ax, "_colorbar", None)
        if cb is not None:
            if cb.outline.get_visible():
                yield "colorbar", cb.outline.get_edgecolor(), "colorbar outline"
            for t in cb.ax.get_yticklabels() + cb.ax.get_xticklabels():
                if t.get_visible():
                    yield "text", t.get_color(), "colorbar tick label"
            for label in (cb.ax.yaxis.label, cb.ax.xaxis.label):
                if label.get_visible():
                    yield "text", label.get_color(), "colorbar label"
            continue
        if ax.patch.get_visible():
            yield "axes", ax.patch.get_facecolor(), "axes face"
            yield "axes", ax.patch.get_edgecolor(), "axes edge"
        for spine in ax.spines.values():
            if spine.get_visible():
                yield "spine", spine.get_edgecolor(), "spine"
        for axis in (ax.xaxis, ax.yaxis):
            for tick in (list(axis.get_major_ticks()) + list(axis.get_minor_ticks())):
                if tick.tick1line.get_visible():
                    yield "tick", tick.tick1line.get_color(), "tick line"
                if tick.tick2line.get_visible():
                    yield "tick", tick.tick2line.get_color(), "tick line"
                if tick.label1.get_visible():
                    yield "text", tick.label1.get_color(), "tick label"
                if tick.label2.get_visible():
                    yield "text", tick.label2.get_color(), "tick label"
        for line in list(ax.get_xgridlines()) + list(ax.get_ygridlines()):
            if line.get_visible():
                yield "grid", line.get_color(), "grid line"
        for line in ax.lines:
            if not line.get_visible():
                continue
            yield "line", line.get_color(), "data line"
            yield "marker", line.get_markerfacecolor(), "marker face"
            yield "marker", line.get_markeredgecolor(), "marker edge"
        for patch in ax.patches:
            if not patch.get_visible():
                continue
            yield "patch", patch.get_facecolor(), "patch face"
            yield "patch", patch.get_edgecolor(), "patch edge"
        for collection in ax.collections:
            if not collection.get_visible():
                continue
            try:
                for color in np.asarray(collection.get_facecolors()):
                    yield "collection", tuple(color), "collection face"
            except Exception:
                pass
            try:
                for color in np.asarray(collection.get_edgecolors()):
                    yield "collection", tuple(color), "collection edge"
            except Exception:
                pass
        for text in ax.texts:
            if text.get_visible():
                yield "text", text.get_color(), "annotation"
        legend = ax.get_legend()
        if legend is not None and legend.get_visible():
            frame = legend.get_frame()
            if legend.get_frame_on():
                yield "legend", frame.get_facecolor(), "legend frame face"
                yield "legend", frame.get_edgecolor(), "legend frame edge"
            for text in legend.get_texts():
                yield "text", text.get_color(), "legend text"
        for table in getattr(ax, "tables", []):
            for cell in table.get_celld().values():
                yield "table", cell.get_facecolor(), "table cell face"
                yield "table", cell.get_edgecolor(), "table cell edge"
    for text in fig.texts:
        if text.get_visible():
            yield "text", text.get_color(), "figure text"


def _check_colors(fig, tokens: DesignTokens) -> list[Check]:
    unauthorized: dict[str, dict[str, Any]] = {}
    allowed_count = 0
    for kind, color, description in _iter_artist_colors(fig):
        normalized = _normalize_hex(color)
        if normalized is None:
            continue
        ok, distance, nearest = tokens.is_allowed_color(normalized)
        if ok:
            allowed_count += 1
            continue
        entry = unauthorized.setdefault(normalized, {
            "color": normalized,
            "distance_delta_e": round(float(distance), 2),
            "nearest": nearest,
            "count": 0,
            "examples": [],
        })
        entry["count"] += 1
        if len(entry["examples"]) < 4:
            entry["examples"].append(f"{kind}: {description}")
    rows = sorted(unauthorized.values(), key=lambda row: row["count"], reverse=True)
    return [_check(
        "design.colors_approved", not rows,
        (
            f"{len(rows)} unapproved artist colour(s): "
            + ", ".join(row["color"] for row in rows[:6])
            if rows else f"all {allowed_count} visible artist colours are token members"
        ),
        evidence={"unapproved": rows[:12],
                  "allowed_colour_count": len(tokens.allowed_color_hexes),
                  "tolerance_delta_e": tokens.artist_tolerance},
    )]


def _color_equal(actual: Any, expected: str, tolerance: float) -> bool:
    normalized = _normalize_hex(actual)
    if normalized is None:
        return False
    if normalized == _normalize_hex(expected):
        return True
    from matplotlib.colors import to_rgb

    actual_rgb = np.asarray(to_rgb(normalized))
    expected_rgb = np.asarray(to_rgb(expected))
    return float(delta_e76(rgb_to_lab(actual_rgb), rgb_to_lab(expected_rgb))) <= tolerance


def _check_background(fig, tokens: DesignTokens) -> list[Check]:
    checks: list[Check] = []
    from matplotlib.colors import to_hex, to_rgb

    def distance(a, b) -> float:
        try:
            return float(delta_e76(rgb_to_lab(np.asarray(to_rgb(a))),
                                   rgb_to_lab(np.asarray(to_rgb(b)))))
        except Exception:
            return 999.0

    bg = fig.patch.get_facecolor()
    bg_ok = distance(bg, tokens.background) <= tokens.artist_tolerance
    checks.append(_check(
        "design.background", bg_ok,
        f"figure background {to_hex(bg)} matches token {tokens.background}" if bg_ok
        else f"figure background {to_hex(bg)} != token {tokens.background}",
        evidence={"actual": to_hex(bg), "expected": tokens.background,
                  "delta_e": round(distance(bg, tokens.background), 2)},
    ))

    bad_axes = []
    map_colors = [str(v) for v in tokens.map.values() if isinstance(v, str)]
    for ax in fig.axes:
        if hasattr(ax, "_colorbar"):
            continue
        actual = ax.patch.get_facecolor()
        wanted = tokens.axes_facecolor
        is_geo = ax.__class__.__name__ == "GeoAxes" or hasattr(ax, "gridlines")
        ok = distance(actual, wanted) <= tokens.artist_tolerance
        if not ok and is_geo:
            ok = any(distance(actual, value) <= tokens.artist_tolerance for value in map_colors)
        if not ok:
            bad_axes.append({"axes": ax.get_title()[:40], "actual": to_hex(actual),
                             "expected": wanted})
    checks.append(_check(
        "design.axes_background", not bad_axes,
        f"{len(bad_axes)} axes background(s) do not match the token" if bad_axes
        else "all axes backgrounds match the token (or a map layer token)",
        evidence={"violations": bad_axes[:8], "map_tokens": map_colors},
    ))
    return checks


def _check_axes_frame(fig, tokens: DesignTokens) -> list[Check]:
    config = tokens.axes
    wanted_spines = set(str(x) for x in config.get("spines", ["left", "bottom"]))
    wrong_spines: list[dict[str, Any]] = []
    wrong_ticks: list[dict[str, Any]] = []
    wrong_grid: list[dict[str, Any]] = []
    for ax in fig.axes:
        if hasattr(ax, "_colorbar"):
            continue
        actual_spines = {name for name, spine in ax.spines.items() if spine.get_visible()}
        if actual_spines != wanted_spines:
            wrong_spines.append({"axes": ax.get_title()[:40],
                                 "actual": sorted(actual_spines),
                                 "expected": sorted(wanted_spines)})
        for name, spine in ax.spines.items():
            if not spine.get_visible():
                continue
            if not _color_equal(spine.get_edgecolor(), tokens.axes_edgecolor,
                                tokens.artist_tolerance):
                wrong_spines.append({"axes": ax.get_title()[:40], "spine": name,
                                     "color": _normalize_hex(spine.get_edgecolor())})
            width = float(spine.get_linewidth())
            if abs(width - float(config.get("linewidth_pt", 0.6))) > 0.06:
                wrong_spines.append({"axes": ax.get_title()[:40], "spine": name,
                                     "linewidth": width})
        for axis, name in ((ax.xaxis, "x"), (ax.yaxis, "y")):
            for tick in axis.get_major_ticks():
                direction = getattr(tick, "_tickdir", None)
                length = float(tick.tick1line.get_markersize())
                width = float(tick.tick1line.get_markeredgewidth())
                expected_length = float(config.get("tick_length_pt", 3.0))
                expected_width = float(config.get("tick_width_pt", 0.6))
                expected_direction = str(config.get("tick_direction", "out"))
                if direction is not None and direction != expected_direction:
                    wrong_ticks.append({"axes": ax.get_title()[:40], "axis": name,
                                        "direction": direction,
                                        "expected": expected_direction})
                if abs(length - expected_length) > 0.6:
                    wrong_ticks.append({"axes": ax.get_title()[:40], "axis": name,
                                        "length": length, "expected": expected_length})
                if abs(width - expected_width) > 0.06:
                    wrong_ticks.append({"axes": ax.get_title()[:40], "axis": name,
                                        "width": width, "expected": expected_width})
                break
        grid_on = bool(config.get("grid", False))
        visible_grid = any(line.get_visible() for line in ax.get_xgridlines())
        if grid_on != visible_grid:
            wrong_grid.append({"axes": ax.get_title()[:40], "grid": visible_grid,
                               "expected": grid_on})
        if visible_grid:
            for line in ax.get_xgridlines()[:1]:
                if not _color_equal(line.get_color(), tokens.grid_color,
                                    tokens.artist_tolerance):
                    wrong_grid.append({"axes": ax.get_title()[:40], "grid_color":
                                       _normalize_hex(line.get_color())})
                if abs(float(line.get_linewidth())
                       - float(config.get("grid_linewidth_pt", 0.4))) > 0.06:
                    wrong_grid.append({"axes": ax.get_title()[:40], "grid_width":
                                       float(line.get_linewidth())})
    checks = [
        _check("design.axes_frame", not wrong_spines,
               f"{len(wrong_spines)} spine/edge deviation(s)" if wrong_spines
               else "spines, edge colour and line width match the preset",
               evidence={"violations": wrong_spines[:10]}),
        _check("design.axes_ticks", not wrong_ticks,
               f"{len(wrong_ticks)} tick length/width deviation(s)" if wrong_ticks
               else "tick length and width match the preset",
               evidence={"violations": wrong_ticks[:10]}),
        _check("design.axes_grid", not wrong_grid,
               f"{len(wrong_grid)} grid deviation(s)" if wrong_grid
               else "grid presence and colour match the preset",
               evidence={"violations": wrong_grid[:10]}),
    ]
    return checks


def _check_legend_colorbar(fig, tokens: DesignTokens) -> list[Check]:
    legend_cfg = tokens.legend
    colorbar_cfg = tokens.colorbar
    wrong_legend: list[dict[str, Any]] = []
    wrong_colorbar: list[dict[str, Any]] = []
    for ax in fig.axes:
        cb = getattr(ax, "_colorbar", None)
        if cb is not None:
            outline_wanted = bool(colorbar_cfg.get("outline", False))
            if bool(cb.outline.get_visible()) != outline_wanted:
                wrong_colorbar.append({"axes": ax.get_title()[:40],
                                       "outline": bool(cb.outline.get_visible()),
                                       "expected": outline_wanted})
            for tick in cb.ax.get_yticklabels() + cb.ax.get_xticklabels():
                if str(tick.get_text()).strip():
                    expected = float(colorbar_cfg.get(
                        "tick_labelsize", tokens.fonts.tick_size))
                    if abs(float(tick.get_fontsize()) - expected) > 0.51:
                        wrong_colorbar.append({"axes": ax.get_title()[:40],
                                               "tick_size": float(tick.get_fontsize()),
                                               "expected": expected})
                    break
            for label in (cb.ax.yaxis.label, cb.ax.xaxis.label):
                if str(label.get_text()).strip():
                    expected = float(colorbar_cfg.get(
                        "label_size", tokens.fonts.label_size))
                    if abs(float(label.get_fontsize()) - expected) > 0.51:
                        wrong_colorbar.append({"axes": ax.get_title()[:40],
                                               "label_size": float(label.get_fontsize()),
                                               "expected": expected})
            continue
        legend = ax.get_legend()
        if legend is None or not legend.get_visible():
            continue
        frame_wanted = bool(legend_cfg.get("frame", False))
        if bool(legend.get_frame_on()) != frame_wanted:
            wrong_legend.append({"axes": ax.get_title()[:40],
                                 "frame": bool(legend.get_frame_on()),
                                 "expected": frame_wanted})
        if frame_wanted:
            expected_edge = str(legend_cfg.get("edgecolor", "#cccccc"))
            if not _color_equal(legend.get_frame().get_edgecolor(), expected_edge,
                                tokens.artist_tolerance):
                wrong_legend.append({"axes": ax.get_title()[:40],
                                     "edgecolor": _normalize_hex(
                                         legend.get_frame().get_edgecolor()),
                                     "expected": expected_edge})
    return [
        _check("design.legend", not wrong_legend,
               f"{len(wrong_legend)} legend frame deviation(s)" if wrong_legend
               else "legend frames, edges and text sizes match the preset",
               evidence={"violations": wrong_legend[:10]}),
        _check("design.colorbar", not wrong_colorbar,
               f"{len(wrong_colorbar)} colorbar deviation(s)" if wrong_colorbar
               else "colorbar outline and label sizes match the preset",
               evidence={"violations": wrong_colorbar[:10]}),
    ]


def _qualitative_palette_ids(tokens: DesignTokens) -> set[str]:
    from ..palettes import get_palette

    ids: set[str] = set()
    for pid in tokens.palette_ids.values():
        try:
            if get_palette(pid).kind == "qualitative":
                ids.add(normalize_family(pid))
                ids.add(normalize_family(f"gsvi_{pid}"))
        except Exception:
            continue
    return ids


def _colormap_is_continuous(cmap, max_categories: int = 8) -> bool:
    """Separate a sequential/diverging ramp from a categorical swatch list.

    Matplotlib 3.6+ stores many continuous colormaps (viridis, magma, ...) as
    ``ListedColormap`` with 256 entries, so ``isinstance(ListedColormap)`` alone
    would mistake them for qualitative palettes.
    """
    from matplotlib.colors import ListedColormap

    if not isinstance(cmap, ListedColormap):
        return True
    return int(getattr(cmap, "N", 0)) > max(32, max_categories * 4)


def _check_gradients(fig, tokens: DesignTokens, require_gradient: bool) -> list[Check]:
    qualitative = _qualitative_palette_ids(tokens)
    max_categories = int(tokens.constitution.palettes.get(
        "max_qualitative_categories", 8))
    approved = {normalize_family(name) for name in tokens.allowed_cmap_names}
    gradients: list[dict[str, Any]] = []
    bad: list[dict[str, Any]] = []
    interpolated_qualitative: list[dict[str, Any]] = []
    for ax in fig.axes:
        if hasattr(ax, "_colorbar"):
            continue
        for image in ax.images:
            cmap = image.get_cmap()
            name = str(getattr(cmap, "name", "unknown"))
            normalized = normalize_family(name)
            continuous = _colormap_is_continuous(cmap, max_categories)
            gradients.append({"name": name, "continuous": continuous,
                              "artist": "image", "axes": ax.get_title()[:40]})
            if normalized in qualitative and continuous:
                interpolated_qualitative.append({"name": name, "artist": "image"})
            if normalized not in approved:
                bad.append({"name": name, "artist": "image",
                            "axes": ax.get_title()[:40]})
        for collection in ax.collections:
            getter = getattr(collection, "get_cmap", None)
            if getter is None:
                continue
            array_getter = getattr(collection, "get_array", None)
            if array_getter is not None:
                try:
                    if array_getter() is None:
                        continue  # no data-driven colour mapping
                except Exception:
                    pass
            try:
                cmap = getter()
            except Exception:
                continue
            if cmap is None:
                continue
            name = str(getattr(cmap, "name", "unknown"))
            normalized = normalize_family(name)
            continuous = _colormap_is_continuous(cmap, max_categories)
            gradients.append({"name": name, "continuous": continuous,
                              "artist": type(collection).__name__,
                              "axes": ax.get_title()[:40]})
            if normalized in qualitative and continuous:
                interpolated_qualitative.append({"name": name,
                                                 "artist": type(collection).__name__})
            if normalized not in approved:
                bad.append({"name": name, "artist": type(collection).__name__,
                            "axes": ax.get_title()[:40]})
    continuous_gradients = [row for row in gradients if row["continuous"]]
    checks = [
        _check("design.gradient_approved", not bad,
               f"{len(bad)} unapproved colormap(s) in use" if bad
               else (f"{len(continuous_gradients)} continuous colormap(s) are token members"
                     if continuous_gradients else "no continuous colormap in use"),
               evidence={"unapproved": bad[:10],
                          "approved": sorted(tokens.allowed_cmap_names)}),
        _check("design.gradient_interpolation", not interpolated_qualitative,
               f"{len(interpolated_qualitative)} qualitative palette(s) were interpolated"
               if interpolated_qualitative
               else "no qualitative palette was interpolated into a gradient",
               evidence={"violations": interpolated_qualitative[:10]}),
    ]
    if require_gradient:
        checks.append(_check(
            "design.gradient_required", bool(continuous_gradients),
            "gradient encoding was required but no approved continuous colormap is present"
            if not continuous_gradients else f"{len(continuous_gradients)} gradient artist(s) present",
            evidence={"gradients": gradients[:10]},
        ))
    else:
        checks.append(_check(
            "design.gradient_required", None,
            "gradient encoding was not declared for this figure",
            required=False,
        ))
    return checks


def _visible_layout_axes(fig) -> list:
    axes = []
    for ax in fig.axes:
        if not ax.get_visible() or hasattr(ax, "_colorbar"):
            continue
        position = ax.get_position()
        if position.width < 0.12 or position.height < 0.12:
            continue
        axes.append(ax)
    return axes


def _check_layout(fig, tokens: DesignTokens, texts, roles) -> list[Check]:
    checks: list[Check] = []
    width_mm = float(fig.get_size_inches()[0]) * 25.4
    height_mm = float(fig.get_size_inches()[1]) * 25.4
    wanted_w = float(tokens.figure.get("width_mm", width_mm))
    wanted_h = float(tokens.figure.get("height_mm", height_mm))
    size_ok = abs(width_mm - wanted_w) <= 1.0 and abs(height_mm - wanted_h) <= 1.0
    checks.append(_check(
        "design.figure_size", size_ok,
        f"figure is {width_mm:.1f} x {height_mm:.1f} mm vs token "
        f"{wanted_w:.1f} x {wanted_h:.1f} mm",
        evidence={"actual_mm": [round(width_mm, 1), round(height_mm, 1)],
                  "token_mm": [wanted_w, wanted_h]},
    ))

    axes = _visible_layout_axes(fig)
    if axes:
        positions = [ax.get_position() for ax in axes]
        x0 = min(p.x0 for p in positions)
        x1 = max(p.x1 for p in positions)
        y0 = min(p.y0 for p in positions)
        y1 = max(p.y1 for p in positions)
        area = float((x1 - x0) * (y1 - y0))
        low, high = tokens.constitution.layout.get("axes_area_fraction", [0.25, 0.95])
        area_ok = float(low) <= area <= float(high)
        checks.append(_check(
            "design.layout", area_ok,
            f"axes cover {area:.0%} of the canvas" if area_ok
            else f"axes cover {area:.0%} of the canvas, outside "
                 f"{float(low):.0%}-{float(high):.0%}",
            evidence={"axes_area_fraction": round(area, 3),
                      "allowed": [low, high]},
        ))
    else:
        checks.append(_check("design.layout", None,
                             "no visible layout axes", required=False))

    panels = _panel_texts(texts, roles, tokens)
    if panels:
        position = tokens.panels.get("label_position", [-0.10, 1.02])
        expected_size = float(tokens.panels.get("label_size", tokens.fonts.panel_size))
        expected_weight = tokens.fonts.panel_weight
        wrong = []
        cases = set()
        for text in panels:
            cases.add("lower" if str(text.get_text()).islower() else "upper")
            row = {"text": str(text.get_text())}
            bad = False
            if text.axes is not None:
                x, y = text.get_position()
                if abs(float(x) - float(position[0])) > 0.06 or abs(float(y) - float(position[1])) > 0.06:
                    row.update({"position": [x, y], "expected_position": list(position)})
                    bad = True
            try:
                size = float(text.get_fontsize())
            except Exception:
                size = None
            if size is None or abs(size - expected_size) > 0.51:
                row.update({"size": size, "expected_size": expected_size})
                bad = True
            weight = _weight_name(text)
            if weight != expected_weight:
                row.update({"weight": weight, "expected_weight": expected_weight})
                bad = True
            if bad:
                wrong.append(row)
        mixed = len(cases) > 1
        checks.append(_check(
            "design.panel_labels", not wrong and not mixed,
            (
                "panel letters mix lowercase and uppercase conventions" if mixed
                else (f"{len(wrong)} panel letter(s) violate the token style"
                      if wrong else f"{len(panels)} panel letter(s) follow the convention")
            ),
            evidence={"violations": wrong[:8], "cases": sorted(cases),
                      "expected_position": list(position),
                      "expected_size_pt": expected_size,
                      "expected_weight": expected_weight},
        ))
    else:
        checks.append(_check(
            "design.panel_labels", None,
            "no panel letters in this figure",
            required=False,
        ))
    return checks


def _check_palette_roles(fig, tokens: DesignTokens) -> list[Check]:
    from matplotlib.colors import to_hex

    categorical = {normalize_family(c) for c in tokens.categorical_colors}
    used: set[str] = set()
    for _kind, color, _description in _iter_artist_colors(fig):
        normalized = _normalize_hex(color)
        if normalized and normalize_family(normalized) in categorical:
            used.add(normalized)
    max_categories = int(tokens.constitution.palettes.get(
        "max_qualitative_categories", 8))
    ok = len(used) <= max_categories
    return [_check(
        "design.palette_roles", ok,
        f"{len(used)} categorical colour(s) in use" if ok
        else f"{len(used)} categorical colours exceed the {max_categories}-category limit",
        evidence={"categorical_used": sorted(used),
                  "max_qualitative_categories": max_categories,
                  "palette_ids": dict(tokens.palette_ids)},
    )]


def audit_figure(
    fig,
    tokens: DesignTokens,
    *,
    policy: DesignPolicy | None = None,
    require_theme: bool = True,
) -> list[Check]:
    """Inspect a live figure against the token set and the Constitution."""
    policy = policy or DesignPolicy(level=tokens.level)
    try:
        fig.canvas.draw()
    except Exception as exc:
        return [_check(
            "design.figure_renderable", None,
            f"could not draw figure: {type(exc).__name__}: {exc}",
            evidence={"error": f"{type(exc).__name__}: {exc}"},
        )]
    texts = _visible_texts(fig)
    roles = _text_roles(fig)
    checks: list[Check] = []
    checks += _check_theme(fig, tokens, require_theme)
    checks += _check_fonts(fig, tokens, texts, roles)
    checks += _check_colors(fig, tokens)
    checks += _check_background(fig, tokens)
    checks += _check_axes_frame(fig, tokens)
    checks += _check_legend_colorbar(fig, tokens)
    checks += _check_gradients(fig, tokens, policy.require_gradient)
    checks += _check_layout(fig, tokens, texts, roles)
    checks += _check_palette_roles(fig, tokens)
    return checks


# --------------------------------------------------------------------------- SVG


_NS = "{http://www.w3.org/2000/svg}"
_SKIP_COLOR = {"none", "transparent", "currentcolor", "inherit", "context-fill",
               "context-stroke", "url", ""}


def _local(tag: str) -> str:
    return tag.split("}")[-1]


def _parse_style(value: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for chunk in str(value).split(";"):
        if ":" not in chunk:
            continue
        key, val = chunk.split(":", 1)
        out[key.strip().lower()] = val.strip()
    return out


def _svg_color(value: str, tokens: DesignTokens) -> str | None:
    text = str(value).strip()
    if text.lower() in _SKIP_COLOR or text.lower().startswith("url("):
        return None
    if text.startswith("rgb(") or text.startswith("rgba("):
        inner = text[text.index("(") + 1:text.rindex(")")]
        parts = [x.strip() for x in inner.split(",")]
        try:
            rgb = [float(x[:-1]) / 100 if x.endswith("%") else float(x) / 255
                   for x in parts[:3]]
            return rgb_to_hex(np.asarray(rgb))
        except Exception:
            return None
        return None
    return _normalize_hex(text)


def _svg_font_size(value: str) -> float | None:
    text = str(value).strip().lower()
    match = re.match(r"^([0-9.]+)\s*(px|pt|em|rem|%)?$", text)
    if not match:
        return None
    number = float(match.group(1))
    unit = match.group(2) or "px"
    if unit in ("px", "pt"):
        return number
    return None


def _audit_svg(path: Path, tokens: DesignTokens,
               policy: DesignPolicy) -> list[Check]:
    try:
        tree = ET.parse(path)
    except Exception as exc:
        return [_check(
            "design.svg_parse", None,
            f"cannot parse SVG: {type(exc).__name__}: {exc}",
            evidence={"error": str(exc)},
        )]
    root = tree.getroot()
    elements = list(root.iter())

    families: list[dict[str, Any]] = []
    colors: dict[str, dict[str, Any]] = {}
    gradients: list[dict[str, Any]] = []
    font_sizes: list[float] = []
    missing_font: list[str] = []
    text_count = 0

    for element in elements:
        tag = _local(element.tag)
        if tag == "text":
            text_count += 1
        attrs = dict(element.attrib)
        style = _parse_style(attrs.get("style", ""))
        merged = {**attrs, **style}
        family = merged.get("font-family")
        if family:
            text = "".join(element.itertext())
            cleaned = [part.strip().strip("'\"") for part in str(family).split(",")]
            cleaned = [part for part in cleaned if part]
            families.append({"text": text[:40], "families": cleaned})
        size = merged.get("font-size")
        if size:
            parsed = _svg_font_size(size)
            if parsed is not None:
                font_sizes.append(parsed)
        for key in ("fill", "stroke", "stop-color", "color"):
            value = merged.get(key)
            if not value:
                continue
            normalized = _svg_color(value, tokens)
            if normalized is None:
                continue
            entry = colors.setdefault(normalized, {"color": normalized, "count": 0,
                                                   "attrs": set()})
            entry["count"] += 1
            entry["attrs"].add(key)
        if tag in ("linearGradient", "radialGradient"):
            stops = []
            for child in element:
                if _local(child.tag) != "stop":
                    continue
                child_style = _parse_style(child.attrib.get("style", ""))
                stop_color = child_style.get("stop-color", child.attrib.get("stop-color"))
                offset = child_style.get("offset", child.attrib.get("offset", "0"))
                normalized = _svg_color(stop_color or "", tokens)
                try:
                    offset_value = float(str(offset).rstrip("%")) / (
                        100.0 if str(offset).endswith("%") else 1.0)
                except Exception:
                    offset_value = 0.0
                stops.append({"offset": offset_value, "color": normalized})
            gradients.append({"id": element.attrib.get("id", ""), "stops": stops})

    checks: list[Check] = []

    # Fonts ---------------------------------------------------------------
    bad_families: list[dict[str, Any]] = []
    unknown_families: list[dict[str, Any]] = []
    for row in families:
        if not row["families"]:
            bad_families.append(row)
            continue
        first = row["families"][0]
        if not tokens.fonts.first_family_allowed(first, row["text"]):
            bad_families.append(row)
        for family in row["families"]:
            if not tokens.fonts.family_known(family):
                unknown_families.append({"text": row["text"], "family": family})
    if text_count and not families:
        missing_font = ["<text> elements carry no font-family declaration"]
    if text_count == 0:
        checks.append(_check(
            "design.svg_fonts", None,
            "SVG contains no live text (outlined); font identity is not inspectable",
            required=False,
        ))
    else:
        checks.append(_check(
            "design.svg_fonts", not bad_families and not missing_font and not unknown_families,
            (
                f"{len(bad_families)} tspan/text element(s) use a non-primary face"
                if bad_families else
                ("SVG text has no font-family declaration" if missing_font
                 else (f"{len(unknown_families)} family name(s) outside the preset chain"
                       if unknown_families else
                       f"{len(families)} font declaration(s) use the approved primary face"))
            ),
            evidence={"violations": bad_families[:10],
                      "unknown": unknown_families[:10],
                      "primary_latin": tokens.fonts.primary_latin,
                      "primary_cjk": tokens.fonts.primary_cjk,
                      "missing": missing_font},
        ))

    # Colours -------------------------------------------------------------
    unapproved: list[dict[str, Any]] = []
    for color, entry in colors.items():
        ok, distance, nearest = tokens.is_allowed_color(
            color, tolerance=tokens.svg_tolerance)
        if not ok:
            unapproved.append({"color": color, "count": entry["count"],
                               "attrs": sorted(entry["attrs"]),
                               "distance_delta_e": round(float(distance), 2),
                               "nearest": nearest})
    unapproved.sort(key=lambda row: row["count"], reverse=True)
    checks.append(_check(
        "design.svg_colors", not unapproved,
        f"{len(unapproved)} unapproved SVG colour(s)" if unapproved
        else f"all {len(colors)} SVG fill/stroke/stop colours are token members",
        evidence={"unapproved": unapproved[:12],
                  "tolerance_delta_e": tokens.svg_tolerance},
    ))

    # Gradients -----------------------------------------------------------
    bad_stops: list[dict[str, Any]] = []
    unordered: list[dict[str, Any]] = []
    qualitative = _qualitative_palette_ids(tokens)
    categorical = {_normalize_hex(c) for c in tokens.categorical_colors}
    interpolated: list[dict[str, Any]] = []
    for gradient in gradients:
        offsets = [stop["offset"] for stop in gradient["stops"]]
        if offsets != sorted(offsets):
            unordered.append(gradient)
        for stop in gradient["stops"]:
            color = stop["color"]
            if color is None:
                continue
            ok, distance, nearest = tokens.is_allowed_color(
                color, tolerance=tokens.constitution.gradients.get(
                    "stop_tolerance_delta_e", 3.0))
            if not ok:
                bad_stops.append({"gradient": gradient["id"], "color": color,
                                  "offset": stop["offset"],
                                  "distance_delta_e": round(float(distance), 2),
                                  "nearest": nearest})
        stop_colors = {stop["color"] for stop in gradient["stops"] if stop["color"]}
        if len(stop_colors) >= 2 and stop_colors and stop_colors <= categorical:
            interpolated.append({"gradient": gradient["id"],
                                 "colors": sorted(stop_colors)})
    checks.append(_check(
        "design.svg_gradients", not bad_stops and not unordered and not interpolated,
        (
            f"{len(bad_stops)} gradient stop(s) outside the approved set" if bad_stops
            else ("a gradient has unordered stop offsets" if unordered
                  else ("a qualitative categorical palette was interpolated"
                        if interpolated else
                        f"{len(gradients)} gradient definition(s) are compliant"))
        ),
        evidence={"gradients": len(gradients), "bad_stops": bad_stops[:10],
                  "unordered": [g["id"] for g in unordered],
                  "interpolated": interpolated[:8]},
        required=bool(gradients) or policy.require_gradient,
    ))
    if policy.require_gradient:
        checks.append(_check(
            "design.gradient_required", bool(gradients),
            "gradient encoding was required but the SVG has no gradient definition"
            if not gradients else f"{len(gradients)} SVG gradient(s) present",
            evidence={"gradients": len(gradients)},
        ))

    # Typography ----------------------------------------------------------
    if font_sizes:
        unique = sorted({round(x, 2) for x in font_sizes})
        min_pt = float(tokens.constitution.fonts.get("min_size_pt", 6.0))
        below = [x for x in unique if x < min_pt]
        too_many = len(unique) > int(tokens.constitution.fonts.get("max_distinct_sizes", 6))
        hierarchy = (max(unique) / min(unique)) if min(unique) > 0 else 0.0
        hierarchy_ok = hierarchy >= float(
            tokens.constitution.fonts.get("hierarchy_ratio_min", 1.25))
        checks.append(_check(
            "design.svg_typography", not below and not too_many and hierarchy_ok,
            (
                f"{len(below)} SVG font size(s) below {min_pt:g} pt" if below
                else (f"{len(unique)} SVG sizes exceed the token budget" if too_many
                      else (f"SVG type hierarchy ratio {hierarchy:.2f} is too weak"
                            if not hierarchy_ok else f"SVG sizes pass ({unique})"))
            ),
            evidence={"sizes_pt": unique, "below_min": below},
        ))
    else:
        checks.append(_check(
            "design.svg_typography", None,
            "SVG has no resolvable font-size attributes", required=False))

    # Background ----------------------------------------------------------
    viewbox = None
    try:
        viewbox = [float(x) for x in str(root.attrib.get("viewBox", "")).replace(",", " ").split()]
    except Exception:
        viewbox = None
    background = None
    if viewbox and len(viewbox) == 4:
        vx, vy, vw, vh = viewbox
        for element in elements:
            tag = _local(element.tag)
            style = _parse_style(element.attrib.get("style", ""))
            fill = style.get("fill", element.attrib.get("fill"))
            if not fill:
                continue
            if tag == "rect":
                try:
                    x = float(element.attrib.get("x", 0))
                    y = float(element.attrib.get("y", 0))
                    width = float(element.attrib.get("width", 0))
                    height = float(element.attrib.get("height", 0))
                except Exception:
                    continue
                if (width >= vw * 0.95 and height >= vh * 0.95
                        and x <= vx + vw * 0.05 and y <= vy + vh * 0.05):
                    background = fill
                    break
            elif tag == "path":
                # Matplotlib writes the figure background as a full-canvas
                # <path>, not a <rect>. Parse the coordinate pairs and accept a
                # path whose bounds cover the viewBox.
                numbers = [float(x) for x in re.findall(
                    r"-?\d+(?:\.\d+)?", element.attrib.get("d", ""))]
                if len(numbers) < 6:
                    continue
                xs = numbers[0::2]
                ys = numbers[1::2]
                if (min(xs) <= vx + vw * 0.02 and max(xs) >= vx + vw * 0.98
                        and min(ys) <= vy + vh * 0.02 and max(ys) >= vy + vh * 0.98):
                    background = fill
                    break
    if background:
        normalized = _svg_color(background, tokens)
        ok, distance, nearest = tokens.is_allowed_color(
            normalized or background, tolerance=tokens.svg_tolerance)
        exact = normalized == _normalize_hex(tokens.background)
        checks.append(_check(
            "design.svg_background", exact,
            f"SVG background {normalized} matches token {tokens.background}" if exact
            else f"SVG background {normalized} != token {tokens.background}",
            evidence={"actual": normalized, "expected": tokens.background,
                      "nearest_allowed": nearest, "delta_e": round(float(distance), 2)},
        ))
    elif _normalize_hex(tokens.background) == "#ffffff":
        checks.append(_check(
            "design.svg_background", True,
            "no background rect; the token background is white (viewer default)",
            evidence={"expected": tokens.background, "rect": None},
        ))
    else:
        checks.append(_check(
            "design.svg_background", False,
            f"no background rect; the token background {tokens.background} is not represented",
            evidence={"expected": tokens.background, "rect": None},
        ))

    checks.append(_check(
        "design.svg_present", path.stat().st_size > 500,
        f"SVG written ({path.stat().st_size / 1024:.1f} KiB)",
        evidence={"bytes": path.stat().st_size},
    ))
    return checks


# --------------------------------------------------------------------------- PDF


def _normalize_base_font(name: str) -> str:
    text = re.sub(r"^[A-Z]{6}\+", "", str(name))
    normalized = normalize_family(text)
    # PostScript names carry style suffixes (PSMT, PS-BoldMT, -Regular, ...).
    # Strip the longest first, then repeat for combinations.
    pattern = re.compile(
        r"(psbolditalicmt|psboldobliquemt|psboldmt|psitalicmt|psmt|"
        r"bolditalicmt|boldmt|italicmt|bolditalic|boldoblique|"
        r"semibold|bold|italic|oblique|regular|light|medium|black|"
        r"condensed|mt|ps)$"
    )
    for _ in range(3):
        stripped = pattern.sub("", normalized)
        if stripped == normalized:
            break
        normalized = stripped
    return normalized


_PDF_DELIMITERS = b" \t\r\n\f\x00()<>[]{}/%"


def _pdf_tokens(data: bytes):
    """Yield ``(kind, value)`` tokens from a PDF content stream."""
    i = 0
    length = len(data)
    while i < length:
        char = data[i:i + 1]
        if char in b" \t\r\n\f\x00":
            i += 1
            continue
        if char == b"%":
            end = data.find(b"\n", i)
            i = length if end < 0 else end + 1
            continue
        if char == b"(":
            depth = 1
            j = i + 1
            while j < length and depth:
                current = data[j:j + 1]
                if current == b"\\":
                    j += 2
                    continue
                if current == b"(":
                    depth += 1
                elif current == b")":
                    depth -= 1
                j += 1
            yield "string", data[i:j]
            i = j
            continue
        if char == b"<":
            if data[i:i + 2] == b"<<":
                end = data.find(b">>", i + 2)
                j = length if end < 0 else end + 2
            else:
                end = data.find(b">", i + 1)
                j = length if end < 0 else end + 1
            yield "string", data[i:j]
            i = j
            continue
        if char == b"/":
            j = i + 1
            while j < length and data[j:j + 1] not in _PDF_DELIMITERS:
                j += 1
            yield "name", data[i:j].decode("latin-1")
            i = j
            continue
        if char in b"[]":
            yield "delim", char.decode("latin-1")
            i += 1
            continue
        number = re.match(rb"[+-]?(?:\d+\.\d*|\.\d+|\d+)", data[i:])
        if number:
            raw = number.group(0)
            try:
                yield "number", float(raw)
            except ValueError:
                yield "number", None
            i += len(raw)
            continue
        j = i
        while j < length and data[j:j + 1] not in _PDF_DELIMITERS:
            j += 1
        if j == i:
            j = i + 1
        yield "op", data[i:j].decode("latin-1")
        i = j


def _pdf_rgb(values: Sequence[float]) -> tuple[float, float, float] | None:
    values = [min(1.0, max(0.0, float(v))) for v in values]
    if len(values) == 1:
        return values[0], values[0], values[0]
    if len(values) == 3:
        return values[0], values[1], values[2]
    if len(values) == 4:
        c, m, y, k = values
        return (1 - c) * (1 - k), (1 - m) * (1 - k), (1 - y) * (1 - k)
    return None


def _pdf_color_evidence(data: bytes) -> dict[str, Any]:
    """Extract painted vector colours, shading and image use from a PDF stream.

    Only colours active at a painting operator are recorded; a colour set and
    never used (a common PDF default) is not evidence of non-compliance.
    """
    try:
        from matplotlib.colors import to_hex
    except Exception:
        return {"colors": [], "shading": False, "images": False,
                "unsupported": [], "fonts": {}, "error": "matplotlib unavailable"}
    data = re.sub(rb"\bBI\b.*?\bEI\b", b" ", data, flags=re.S)
    fill: tuple[float, float, float] | None = None
    stroke: tuple[float, float, float] | None = None
    stack: list[tuple[Any, Any]] = []
    operands: list[Any] = []
    colors: dict[str, dict[str, Any]] = {}
    shading = False
    images = False
    unsupported: set[str] = set()
    fonts: dict[str, int] = {}

    def use(color, op_name: str) -> None:
        if color is None:
            return
        hex_color = to_hex(color, keep_alpha=False)
        row = colors.setdefault(hex_color, {"color": hex_color, "uses": 0,
                                            "operators": set()})
        row["uses"] += 1
        row["operators"].add(op_name)

    fill_ops = {"f", "F", "f*"}
    stroke_ops = {"S", "s"}
    both_ops = {"B", "B*", "b", "b*"}
    text_ops = {"Tj", "TJ", "'", '"'}

    for kind, value in _pdf_tokens(data):
        if kind != "op":
            operands.append(value)
            continue
        op = value
        numbers = [x for x in operands if isinstance(x, float)]
        names = [x for x in operands if isinstance(x, str) and x.startswith("/")]
        if op == "q":
            stack.append((fill, stroke))
        elif op == "Q":
            if stack:
                fill, stroke = stack.pop()
        elif op == "rg":
            fill = _pdf_rgb(numbers[-3:]) if len(numbers) >= 3 else fill
        elif op == "RG":
            stroke = _pdf_rgb(numbers[-3:]) if len(numbers) >= 3 else stroke
        elif op == "g":
            fill = _pdf_rgb(numbers[-1:]) if numbers else fill
        elif op == "G":
            stroke = _pdf_rgb(numbers[-1:]) if numbers else stroke
        elif op == "k":
            fill = _pdf_rgb(numbers[-4:]) if len(numbers) >= 4 else fill
        elif op == "K":
            stroke = _pdf_rgb(numbers[-4:]) if len(numbers) >= 4 else stroke
        elif op in ("sc", "scn", "SC", "SCN"):
            color = _pdf_rgb(numbers[-4:]) if numbers else None
            if color is None:
                unsupported.add("pattern")
            elif op in ("sc", "scn"):
                fill = color
            else:
                stroke = color
        elif op in ("cs", "CS"):
            space = str(names[-1]) if names else "?"
            if space.lstrip("/") not in ("DeviceRGB", "DeviceGray", "DeviceCMYK",
                                          "Pattern"):
                unsupported.add(space)
        elif op in fill_ops:
            use(fill, op)
        elif op in stroke_ops:
            use(stroke, op)
        elif op in both_ops:
            use(fill, op)
            use(stroke, op)
        elif op in text_ops:
            use(fill, op)
        elif op == "sh":
            shading = True
        elif op == "Do":
            images = True
        elif op == "Tf":
            font_name = names[-1] if names else None
            if font_name:
                fonts[font_name] = fonts.get(font_name, 0) + 1
        operands = []
    rows = []
    for row in colors.values():
        rows.append({"color": row["color"], "uses": row["uses"],
                     "operators": sorted(row["operators"])})
    rows.sort(key=lambda item: item["uses"], reverse=True)
    return {"colors": rows, "shading": shading, "images": images,
            "unsupported": sorted(unsupported), "fonts": fonts}


def _audit_pdf(path: Path, tokens: DesignTokens, *,
               policy: DesignPolicy,
               live_font_audited: bool,
               font_evidence: bool = False,
               color_evidence: bool = False,
               gradient_evidence: bool = False) -> list[Check]:
    try:
        from pypdf import PdfReader
    except Exception as exc:
        return [_check("design.pdf_readable", None, f"pypdf unavailable: {exc}",
                       evidence={"error": str(exc)}, required=not live_font_audited)]
    try:
        from ..qa.pdf import _font_rows, _page_resources
    except Exception:
        _font_rows = None
        _page_resources = None
    try:
        reader = PdfReader(str(path))
        pages = list(reader.pages)
    except Exception as exc:
        return [_check("design.pdf_readable", False,
                       f"cannot parse PDF: {type(exc).__name__}: {exc}",
                       evidence={"error": str(exc)})]
    checks: list[Check] = []
    if not pages:
        return [_check("design.pdf_pages", False, "PDF has no pages")]

    page = pages[0]
    width_mm = float(page.mediabox.width) * 25.4 / 72.0
    height_mm = float(page.mediabox.height) * 25.4 / 72.0
    wanted_w = float(tokens.figure.get("width_mm", width_mm))
    wanted_h = float(tokens.figure.get("height_mm", height_mm))
    size_ok = abs(width_mm - wanted_w) <= 1.0 and abs(height_mm - wanted_h) <= 1.0
    checks.append(_check(
        "design.pdf_page_size", size_ok,
        f"PDF page is {width_mm:.1f} x {height_mm:.1f} mm vs token "
        f"{wanted_w:.1f} x {wanted_h:.1f} mm",
        evidence={"actual_mm": [round(width_mm, 1), round(height_mm, 1)],
                  "token_mm": [wanted_w, wanted_h]},
    ))

    fonts: list[dict[str, Any]] = []
    font_resources: dict[str, str] = {}
    content_parts: list[bytes] = []
    for pdf_page in pages:
        try:
            content_parts.append(pdf_page.get_contents().get_data())
        except Exception:
            pass
        resources = _page_resources(pdf_page) if _page_resources else None
        if not resources:
            continue
        font_dict = resources.get("/Font")
        if not font_dict:
            continue
        try:
            items = font_dict.items()
        except Exception:
            continue
        for name, ref in items:
            try:
                font = ref.get_object() if hasattr(ref, "get_object") else ref
                row = _font_rows(font)
            except Exception:
                continue
            if row["base_font"] not in {x["base_font"] for x in fonts}:
                fonts.append(row)
            font_resources[str(name)] = row["base_font"]

    page_text = ""
    try:
        page_text = "".join((page.extract_text() or "") for page in pages)
    except Exception:
        pass
    has_cjk = contains_cjk(page_text)
    content = b"\n".join(content_parts)
    pdf_evidence = _pdf_color_evidence(content)
    used_fonts: dict[str, int] = {}
    for resource_name, count in pdf_evidence.get("fonts", {}).items():
        base = font_resources.get(resource_name)
        if not base:
            continue
        normalized = _normalize_base_font(base)
        if normalized:
            used_fonts[normalized] = used_fonts.get(normalized, 0) + int(count)

    if not fonts:
        checks.append(_check(
            "design.pdf_fonts", None,
            "PDF embeds no inspectable font resources (vector-outlined or raster)",
            required=not (live_font_audited or font_evidence),
        ))
    else:
        allowed = {normalize_family(name) for name in tokens.fonts.allowed_families}
        allowed |= {normalize_family(name) for name in tokens.fonts.allowed_math_families}
        primary = normalize_family(tokens.fonts.primary_latin)
        cjk_primary = normalize_family(tokens.fonts.primary_cjk)
        unauthorized = []
        primary_found = False
        cjk_found = False
        for row in fonts:
            normalized = _normalize_base_font(row["base_font"])
            if not normalized:
                continue
            if normalized == primary:
                primary_found = True
            if normalized == cjk_primary:
                cjk_found = True
            if normalized not in allowed:
                unauthorized.append({**row, "normalized": normalized})
        primary_used = (primary in used_fonts) if used_fonts else primary_found
        cjk_used = (cjk_primary in used_fonts) if used_fonts else cjk_found
        cjk_ok = (not has_cjk) or cjk_found or cjk_used
        fonts_ok = not unauthorized and primary_used and cjk_ok
        checks.append(_check(
            "design.pdf_fonts", fonts_ok,
            (
                f"{len(unauthorized)} embedded font(s) outside the approved chain"
                if unauthorized else
                ("the fixed primary Latin face is not used for any text; a fallback rendered"
                 if not primary_used else
                 ("CJK text is present but the fixed CJK face is not embedded"
                  if not cjk_ok else
                  f"{len(fonts)} embedded font(s) are approved and the primary face is used"))
            ),
            evidence={"fonts": [{"base_font": row["base_font"],
                                 "normalized": _normalize_base_font(row["base_font"]),
                                 "embedded": row["embedded"]} for row in fonts[:20]],
                      "unauthorized": unauthorized[:10],
                      "primary_expected": tokens.fonts.primary_latin,
                      "primary_found": primary_found,
                      "primary_used": primary_used,
                      "cjk_expected": tokens.fonts.primary_cjk,
                      "cjk_found": cjk_found,
                      "cjk_used": cjk_used,
                      "has_cjk_text": has_cjk,
                      "font_usage": dict(sorted(used_fonts.items(),
                                                key=lambda item: item[1], reverse=True)[:20])},
        ))

    pdf_colors = pdf_evidence.get("colors", [])
    unauthorized_colors = []
    for row in pdf_colors:
        ok, distance, nearest = tokens.is_allowed_color(
            row["color"], tolerance=tokens.artist_tolerance)
        if not ok:
            unauthorized_colors.append({**row, "distance_delta_e": round(float(distance), 2),
                                        "nearest": nearest})
    if pdf_colors:
        checks.append(_check(
            "design.pdf_colors", not unauthorized_colors,
            (
                f"{len(unauthorized_colors)} painted PDF colour(s) outside the token set"
                if unauthorized_colors else
                f"{len(pdf_colors)} painted PDF colour(s) are token members"
            ),
            evidence={"colors": pdf_colors[:20],
                      "unauthorized": unauthorized_colors[:10],
                      "unsupported_color_spaces": pdf_evidence.get("unsupported", [])[:10],
                      "tolerance_delta_e": tokens.artist_tolerance},
        ))
    else:
        checks.append(_check(
            "design.pdf_colors", None,
            "PDF has no inspectable vector colour operators (raster-only or outlined text)",
            required=not (live_font_audited or color_evidence),
        ))

    gradient_present = bool(pdf_evidence.get("shading") or pdf_evidence.get("images"))
    if policy.require_gradient:
        checks.append(_check(
            "design.pdf_gradients", gradient_present,
            "gradient encoding was required but the PDF contains no shading or image XObject"
            if not gradient_present
            else "PDF contains shading or image XObject evidence for a gradient",
            evidence={"shading_operator": bool(pdf_evidence.get("shading")),
                      "image_xobject": bool(pdf_evidence.get("images"))},
        ))
    else:
        checks.append(_check(
            "design.pdf_gradients", True if gradient_present else None,
            "PDF contains shading or image XObject evidence" if gradient_present
            else "PDF contains no shading operator or image XObject",
            evidence={"shading_operator": bool(pdf_evidence.get("shading")),
                      "image_xobject": bool(pdf_evidence.get("images"))},
            required=False,
        ))

    subject = ""
    try:
        metadata = reader.metadata
        if metadata:
            subject = str(metadata.get("/Subject", ""))
    except Exception:
        subject = ""
    provenance = f"preset={tokens.id}" in subject
    checks.append(_check(
        "design.pdf_provenance", provenance,
        "PDF metadata records the preset" if provenance
        else "PDF metadata does not record the design preset",
        warn=True,
        evidence={"subject": subject[:200]},
    ))
    return checks


# --------------------------------------------------------------------------- raster


def _audit_raster(path: Path, tokens: DesignTokens, *,
                  live_font_audited: bool,
                  policy: DesignPolicy,
                  font_evidence: bool = False,
                  gradient_evidence: bool = False) -> list[Check]:
    try:
        from PIL import Image
    except Exception as exc:
        return [_check("design.png_readable", None, f"Pillow unavailable: {exc}",
                       evidence={"error": str(exc)})]
    try:
        with Image.open(path) as source:
            image = source.convert("RGB")
            rgba = source.convert("RGBA")
            alpha_min = int(np.asarray(rgba.getchannel("A")).min())
            array = np.asarray(image, dtype=float) / 255.0
            corners = np.asarray([
                array[0, 0], array[0, -1], array[-1, 0], array[-1, -1],
            ])
    except Exception as exc:
        return [_check("design.png_readable", False,
                       f"cannot read raster: {type(exc).__name__}: {exc}",
                       evidence={"error": str(exc)})]

    checks: list[Check] = []
    from matplotlib.colors import to_rgb

    def distance(a, b) -> float:
        try:
            return float(delta_e76(rgb_to_lab(np.asarray(a, dtype=float)),
                                   rgb_to_lab(np.asarray(to_rgb(b), dtype=float))))
        except Exception:
            return 999.0

    corner_tolerance = tokens.artist_tolerance
    corner_ok = all(
        distance(corner, tokens.background) <= corner_tolerance
        for corner in corners
    )
    map_colors = [str(v) for v in tokens.map.values() if isinstance(v, str)]
    if not corner_ok and map_colors:
        corner_ok = all(
            any(distance(corner, color) <= corner_tolerance for color in map_colors)
            for corner in corners
        )
    checks.append(_check(
        "design.png_background", corner_ok,
        "raster corners match the token background" if corner_ok
        else "raster corners do not match the token background",
        evidence={"corners": [rgb_to_hex(row) for row in corners],
                  "expected": tokens.background,
                  "map_tokens": map_colors[:6],
                  "tolerance_delta_e": corner_tolerance},
    ))

    if alpha_min < 255:
        checks.append(_check(
            "design.png_opaque", False,
            f"raster has transparency (alpha min {alpha_min}); journal delivery "
            "expects an opaque background",
            evidence={"alpha_min": alpha_min},
        ))
    else:
        checks.append(_check(
            "design.png_opaque", True, "raster is fully opaque",
            evidence={"alpha_min": alpha_min},
        ))

    from matplotlib.colors import to_rgb

    pixels = np.asarray(image, dtype=np.int16)
    if pixels.shape[0] * pixels.shape[1] > 2_000_000:
        pixels = pixels[::2, ::2]
    total = int(pixels.shape[0] * pixels.shape[1])

    # Quantized exact-colour bins catch solid strokes and fills without
    # treating every antialias blend as an independent palette colour. A
    # dominant-cluster centroid is too coarse for a 0.9 pt line and too loose
    # for an arbitrary dark stroke.
    quantized = np.clip(pixels, 0, 255) // 8
    keys = (quantized[..., 0].astype(np.uint32) * 1024
            + quantized[..., 1].astype(np.uint32) * 32
            + quantized[..., 2].astype(np.uint32))
    unique, counts = np.unique(keys.ravel(), return_counts=True)
    minimum = max(500, int(total * 0.001))
    flat = pixels.reshape(-1, 3)
    flat_keys = keys.ravel()
    allowed_rgb = np.asarray([to_rgb(color) for color in tokens.allowed_color_hexes])
    backgrounds = np.asarray([
        to_rgb(color) for color in
        {tokens.background, tokens.axes_facecolor}
        if color
    ], dtype=float)

    def is_antialias_blend(rgb: tuple[float, float, float],
                           threshold: float = 0.02) -> bool:
        """True only for a tint between the canvas and an approved artist colour.

        Restricting one segment endpoint to the page/axes background avoids
        treating an arbitrary colour that happens to sit between two palette
        samples as an antialias blend.
        """
        point = np.asarray(rgb, dtype=float)
        for background in backgrounds:
            vectors = allowed_rgb - background
            lengths = np.sum(vectors * vectors, axis=1)
            valid = lengths > 1e-9
            if not np.any(valid):
                continue
            t = np.clip(
                np.sum((point - background) * vectors[valid], axis=1)
                / lengths[valid], 0.0, 1.0)
            projected = background + vectors[valid] * t[:, None]
            if float(np.min(np.linalg.norm(projected - point, axis=1))) <= threshold:
                return True
        return False

    rows = []
    unauthorized = []
    unapproved_weight = 0.0
    for key, count in zip(unique, counts):
        if int(count) < minimum:
            continue
        key = int(key)
        exact = flat[flat_keys == key]
        exact_colors, exact_counts = np.unique(exact, axis=0, return_counts=True)
        modal = exact_colors[int(np.argmax(exact_counts))]
        rgb = tuple(float(value) / 255.0 for value in modal)
        hex_color = rgb_to_hex(rgb)
        ok, delta, nearest = tokens.is_allowed_color(
            hex_color, tolerance=tokens.artist_tolerance)
        if not ok and is_antialias_blend(rgb):
            # A text or line edge blended against the background is not a
            # separate palette entry.
            continue
        row = {"color": hex_color, "pixels": int(count),
               "weight": round(int(count) / max(total, 1), 4),
               "distance_delta_e": round(float(delta), 2), "nearest": nearest,
               "allowed": ok}
        rows.append(row)
        if not ok:
            unapproved_weight += float(count) / max(total, 1)
            unauthorized.append(row)
    rows.sort(key=lambda row: row["pixels"], reverse=True)
    unauthorized.sort(key=lambda row: row["pixels"], reverse=True)
    max_fraction = float(tokens.constitution.colors.get(
        "max_unapproved_ink_fraction_png", 0.05))
    palette_ok = not unauthorized and unapproved_weight <= max_fraction
    checks.append(_check(
        "design.png_palette", palette_ok,
        (
            f"{len(unauthorized)} unapproved solid colour(s), "
            f"{unapproved_weight:.1%} of the raster" if unauthorized
            else "all significant solid colour bins are token members"
        ),
        evidence={"clusters": rows[:16], "unapproved": unauthorized[:10],
                  "unapproved_weight": round(unapproved_weight, 4),
                  "max_unapproved_fraction": max_fraction,
                  "minimum_pixels": minimum,
                  "tolerance_delta_e": tokens.artist_tolerance},
    ))

    # Known-default detection: exact Matplotlib tab colours are reported even
    # if a solid bin is small.
    default_minimum = max(300, int(total * 0.0008))
    defaults = []
    for name, hex_color in _MPL_DEFAULT_PALETTE.items():
        target = (np.asarray(to_rgb(hex_color)) * 255).astype(np.int16)
        count = int(np.all(np.abs(pixels - target) <= 3, axis=-1).sum())
        if count < default_minimum:
            continue
        allowed, distance, nearest = tokens.is_allowed_color(
            hex_color, tolerance=tokens.artist_tolerance)
        if allowed:
            continue
        defaults.append({"name": name, "color": hex_color, "pixels": count,
                         "fraction": round(count / max(total, 1), 4),
                         "distance_delta_e": round(float(distance), 2),
                         "nearest": nearest})
    defaults.sort(key=lambda row: row["pixels"], reverse=True)
    checks.append(_check(
        "design.png_default_palette", not defaults,
        (
            "matplotlib default palette colour(s) detected: "
            + ", ".join(row["name"] for row in defaults[:6])
            if defaults else "no matplotlib default palette colours detected"
        ),
        evidence={"detections": defaults[:10], "minimum_pixels": default_minimum},
    ))

    checks.append(_check(
        "design.png_fonts", None,
        "raster pixels cannot prove font identity; live figure, SVG or PDF evidence "
        "is required",
        required=not (live_font_audited or font_evidence),
    ))
    checks.append(_check(
        "design.png_typography", None,
        "raster pixels cannot prove font sizes; live figure or SVG evidence is required",
        required=not (live_font_audited or font_evidence),
    ))
    if policy.require_gradient:
        checks.append(_check(
            "design.gradient_required", None,
            "gradient presence cannot be proven from raster pixels alone",
            required=not (live_font_audited or gradient_evidence),
        ))
    return checks


# --------------------------------------------------------------------------- public API


def audit_artifact(
    path: str | Path,
    tokens: DesignTokens,
    *,
    policy: DesignPolicy | None = None,
    live_font_audited: bool = False,
    font_evidence: bool = False,
    color_evidence: bool = False,
    gradient_evidence: bool = False,
) -> list[Check]:
    """Inspect one rendered artifact against the token set.

    ``*_evidence`` says another artifact in the same delivery covers that
    dimension; it makes the corresponding ``not_run`` non-blocking. It is not
    a pass and is never used to claim the missing check succeeded.
    """
    policy = policy or DesignPolicy(level=tokens.level)
    path = Path(path)
    if not path.exists():
        return [_check("design.artifact_exists", False, f"missing artifact: {path}",
                       evidence={"path": str(path)})]
    suffix = path.suffix.lower()
    if suffix == ".svg":
        return _audit_svg(path, tokens, policy)
    if suffix == ".pdf":
        return _audit_pdf(path, tokens, policy=policy,
                          live_font_audited=live_font_audited,
                          font_evidence=font_evidence,
                          color_evidence=color_evidence,
                          gradient_evidence=gradient_evidence)
    if suffix in _RASTER_SUFFIXES:
        return _audit_raster(path, tokens, live_font_audited=live_font_audited,
                             policy=policy, font_evidence=font_evidence,
                             gradient_evidence=gradient_evidence)
    return [_check(
        "design.artifact_supported", None,
        f"no design inspector for {suffix or 'extensionless'} artifacts",
        required=not (live_font_audited or font_evidence or color_evidence),
    )]


def audit_artifacts(
    paths: Sequence[str | Path],
    tokens: DesignTokens,
    *,
    policy: DesignPolicy | None = None,
    live_font_audited: bool = False,
) -> list[Check]:
    paths = [Path(p) for p in paths]
    suffixes = {p.suffix.lower() for p in paths}
    has_svg = ".svg" in suffixes
    has_pdf = ".pdf" in suffixes
    has_raster = bool(suffixes & _RASTER_SUFFIXES)
    checks: list[Check] = []
    for path in paths:
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            checks += audit_artifact(
                path, tokens, policy=policy, live_font_audited=live_font_audited,
                font_evidence=has_svg,
                color_evidence=has_svg or has_raster,
                gradient_evidence=has_svg,
            )
        elif suffix in _RASTER_SUFFIXES:
            checks += audit_artifact(
                path, tokens, policy=policy, live_font_audited=live_font_audited,
                font_evidence=has_svg or has_pdf,
                gradient_evidence=has_svg,
            )
        else:
            checks += audit_artifact(path, tokens, policy=policy,
                                     live_font_audited=live_font_audited)
    return checks


def _sidecar_design(item: Mapping[str, Any] | str | Path) -> tuple[dict[str, Any] | None, str]:
    if isinstance(item, Mapping):
        data = dict(item)
        return data, str(data.get("figure", data.get("title", "<mapping>")))
    path = Path(item)
    if path.suffix == ".json":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None, str(path)
        return data, str(path)
    candidate = path.with_name(path.stem + ".meta.json")
    if candidate.exists():
        try:
            data = json.loads(candidate.read_text(encoding="utf-8"))
        except Exception:
            return None, str(path)
        return data, str(path)
    return None, str(path)


def audit_batch(
    items: Sequence[Mapping[str, Any] | str | Path],
    *,
    policy: DesignPolicy | None = None,
) -> list[Check]:
    """Compare the design fingerprints of two or more delivered figures."""
    policy = policy or DesignPolicy()
    records: list[dict[str, Any]] = []
    missing: list[str] = []
    for item in items:
        data, label = _sidecar_design(item)
        if data is None:
            missing.append(label)
            continue
        design = data.get("design")
        if not isinstance(design, Mapping) or not design.get("fingerprint"):
            missing.append(label)
            continue
        records.append({"label": label, "sidecar": data, "design": design})
    checks: list[Check] = []
    checks.append(_check(
        "design.batch_evidence", not missing,
        f"{len(missing)} item(s) lack a design sidecar" if missing
        else f"{len(records)} item(s) carry design evidence",
        evidence={"missing": missing[:10]},
    ))
    if len(records) < 2:
        checks.append(_check(
            "design.batch_size", None,
            "fewer than two figures; cross-figure consistency is not applicable",
            required=False,
        ))
        return checks

    def values(getter) -> list[tuple[str, Any]]:
        out = []
        for record in records:
            try:
                out.append((record["label"], getter(record)))
            except Exception:
                out.append((record["label"], None))
        return out

    def has_evidence(value: Any) -> bool:
        if value is None or value == "" or value == {}:
            return False
        if isinstance(value, Mapping):
            return any(has_evidence(item) for item in value.values())
        if isinstance(value, (list, tuple, set)):
            return any(has_evidence(item) for item in value)
        return True

    def compare(check_id: str, label: str, getter, *, required: bool = True) -> Check:
        rows = values(getter)
        missing_rows = [name for name, value in rows if not has_evidence(value)]
        unique = []
        for _name, value in rows:
            key = json.dumps(value, sort_keys=True, default=str)
            if key not in unique:
                unique.append(key)
        ok = not missing_rows and len(unique) <= 1
        return _check(
            check_id, ok if not missing_rows else None,
            (
                f"{label} differs across figures" if len(unique) > 1
                else (f"{label} evidence missing for {len(missing_rows)} figure(s)"
                      if missing_rows else f"{label} is consistent across {len(rows)} figures")
            ),
            evidence={"values": [{"figure": name, "value": value}
                                 for name, value in rows],
                      "missing": missing_rows[:10]},
            required=required,
        )

    checks.append(compare(
        "design.batch_preset", "preset",
        lambda record: record["design"].get("preset") or record["sidecar"].get("preset")))
    checks.append(compare(
        "design.batch_fonts", "resolved fonts",
        lambda record: {
            "latin": (record["design"].get("fonts") or {}).get("resolved_latin", {}).get("resolved"),
            "cjk": (record["design"].get("fonts") or {}).get("resolved_cjk", {}).get("resolved"),
            "math": (record["design"].get("fonts") or {}).get("math"),
        }))
    checks.append(compare(
        "design.batch_palettes", "palette roles",
        lambda record: record["design"].get("palette_ids")
        or record["sidecar"].get("palettes")))
    checks.append(compare(
        "design.batch_typography", "typography",
        lambda record: (record["design"].get("fonts") or {}).get("sizes")))
    checks.append(compare(
        "design.batch_background", "background",
        lambda record: {
            "background": record["design"].get("background"),
            "axes": record["design"].get("axes_facecolor"),
        }))
    checks.append(compare(
        "design.batch_fingerprint", "token fingerprint",
        lambda record: record["design"].get("fingerprint")))
    return checks


def design_report(checks: Sequence[Check],
                  context: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Aggregate design checks into the project's five-verdict vocabulary."""
    return aggregate(list(checks), dict(context or {}))
