"""Pre-save inspection of a Matplotlib figure.

These checks are structural and conservative. They can prove the presence of a
problem (text outside the canvas, 4 pt labels, missing units); they cannot prove
that a figure is scientifically correct. Treat pass as "no structural defect
found", not "publication ready".
"""
from __future__ import annotations

from itertools import combinations
from typing import Any, Sequence

from .report import Check, check

_EPS = 2.0


def _has_data(ax) -> bool:
    return bool(
        getattr(ax, "lines", [])
        or getattr(ax, "collections", [])
        or getattr(ax, "images", [])
        or getattr(ax, "patches", [])
        or getattr(ax, "tables", [])
    )


def _is_geoaxes(ax) -> bool:
    return ax.__class__.__name__ == "GeoAxes" or hasattr(ax, "gridlines")


def _text_outside_figure(text, fig_bbox) -> bool:
    try:
        bbox = text.get_window_extent()
    except Exception:
        return False
    return (
        bbox.x1 < -_EPS
        or bbox.y1 < -_EPS
        or bbox.x0 > fig_bbox.width + _EPS
        or bbox.y0 > fig_bbox.height + _EPS
    )


def _out_of_view_tick(text, fig) -> bool:
    """True for tick labels whose tick sits outside the visible axis range.

    Matplotlib keeps generating "nice" ticks beyond the view; their labels are
    clipped at the canvas edge and must not be reported as text overflow.
    """
    for ax in fig.axes:
        for axis, limits in ((ax.xaxis, ax.get_xlim()), (ax.yaxis, ax.get_ylim())):
            lo, hi = min(limits), max(limits)
            for tick in list(axis.get_major_ticks()) + list(axis.get_minor_ticks()):
                if tick.label1 is text or tick.label2 is text:
                    try:
                        loc = float(tick.get_loc())
                    except Exception:
                        return False
                    return not (lo <= loc <= hi)
    return False


def inspect_figure(
    fig,
    *,
    min_font_pt: float = 6.0,
    hard_min_pt: float = 4.5,
    overlap_fraction: float = 0.25,
) -> list[Check]:
    """Run structural checks on a live Matplotlib figure."""
    from matplotlib.text import Text
    from matplotlib.transforms import Bbox

    checks: list[Check] = []
    try:
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
    except Exception as exc:
        return [
            Check(
                id="figure.renderable",
                category="output",
                status="not_run",
                message=f"could not draw figure: {exc}",
                evidence={"error": f"{type(exc).__name__}: {exc}"},
            )
        ]

    fig_bbox = fig.bbox
    size_in = fig.get_size_inches()
    checks.append(
        check(
            "figure.size",
            "output",
            bool(size_in[0] > 0 and size_in[1] > 0),
            f"figure is {size_in[0] * 25.4:.1f} x {size_in[1] * 25.4:.1f} mm",
            evidence={"width_mm": round(float(size_in[0]) * 25.4, 1),
                      "height_mm": round(float(size_in[1]) * 25.4, 1)},
            warn=True,
        )
    )

    texts = [
        t for t in fig.findobj(Text)
        if t.get_visible() and str(t.get_text()).strip()
    ]
    outside = [
        (str(t.get_text())[:60], t)
        for t in texts
        if _text_outside_figure(t, fig_bbox) and not _out_of_view_tick(t, fig)
    ]
    checks.append(
        check(
            "figure.text_inside_canvas",
            "visual",
            not outside,
            f"{len(outside)} text object(s) extend outside the canvas" if outside
            else "all visible text lies inside the canvas",
            warn=True,
            evidence={"examples": [name for name, _ in outside[:8]]},
        )
    )

    small = []
    hard_small = []
    for t in texts:
        size = float(t.get_fontsize())
        if size < hard_min_pt:
            hard_small.append((str(t.get_text())[:40], size))
        elif size < min_font_pt:
            small.append((str(t.get_text())[:40], size))
    checks.append(
        check(
            "visual.min_font_size",
            "visual",
            not hard_small,
            f"{len(hard_small)} text object(s) below {hard_min_pt} pt" if hard_small
            else f"no text below {hard_min_pt} pt",
            evidence={"below_hard_min": hard_small[:8]},
        )
    )
    checks.append(
        check(
            "visual.small_font_warning",
            "visual",
            not small,
            f"{len(small)} text object(s) below {min_font_pt} pt" if small
            else f"all text at or above {min_font_pt} pt",
            warn=True,
            evidence={"small": small[:8]},
        )
    )

    overlaps: list[dict[str, Any]] = []
    for a, b in combinations(texts, 2):
        if _out_of_view_tick(a, fig) or _out_of_view_tick(b, fig):
            continue
        try:
            ba, bb = a.get_window_extent(renderer), b.get_window_extent(renderer)
        except Exception:
            continue
        if ba.width <= 1 or ba.height <= 1 or bb.width <= 1 or bb.height <= 1:
            continue
        inter = Bbox.intersection(ba, bb)
        if inter is None:
            continue
        area = inter.width * inter.height
        smaller = min(ba.width * ba.height, bb.width * bb.height)
        if smaller > 0 and area / smaller >= overlap_fraction:
            overlaps.append(
                {
                    "a": str(a.get_text())[:40],
                    "b": str(b.get_text())[:40],
                    "overlap_fraction": round(float(area / smaller), 2),
                }
            )
    checks.append(
        check(
            "visual.text_overlap",
            "visual",
            not overlaps,
            f"{len(overlaps)} overlapping text pair(s) detected" if overlaps
            else "no severe text-text overlap detected",
            warn=True,
            evidence={"pairs": overlaps[:10]},
        )
    )

    missing_labels: list[dict[str, str]] = []
    for ax in fig.axes:
        if not ax.get_visible() or not _has_data(ax):
            continue
        if _is_geoaxes(ax) or getattr(ax, "name", "") in ("3d", "polar"):
            continue
        if hasattr(ax, "_colorbar"):
            continue
        x_ticks = [t.get_text() for t in ax.get_xticklabels() if t.get_text()]
        y_ticks = [t.get_text() for t in ax.get_yticklabels() if t.get_text()]
        if x_ticks and not ax.get_xlabel():
            missing_labels.append({"axis": "x", "title": ax.get_title()[:40]})
        if y_ticks and not ax.get_ylabel():
            missing_labels.append({"axis": "y", "title": ax.get_title()[:40]})
    checks.append(
        check(
            "scientific.axis_labels",
            "visual",
            not missing_labels,
            f"{len(missing_labels)} numeric axis/axes lack a label" if missing_labels
            else "numeric axes have labels",
            warn=True,
            evidence={"missing": missing_labels[:8]},
        )
    )

    unlabeled_colorbars = []
    for ax in fig.axes:
        cb = getattr(ax, "_colorbar", None)
        if cb is None or not cb.ax.get_visible():
            continue
        text = (
            cb.ax.get_ylabel().strip()
            or cb.ax.get_xlabel().strip()
            or cb.ax.get_title().strip()
        )
        if not text:
            unlabeled_colorbars.append({"orientation": cb.orientation})
    checks.append(
        check(
            "scientific.colorbar_label",
            "visual",
            not unlabeled_colorbars,
            f"{len(unlabeled_colorbars)} colorbar(s) without a label" if unlabeled_colorbars
            else "colorbar labels present",
            warn=True,
            evidence={"unlabeled": unlabeled_colorbars},
        )
    )

    outside_legends = []
    for ax in fig.axes:
        legend = ax.get_legend()
        if legend is None or not legend.get_visible():
            continue
        try:
            bbox = legend.get_window_extent(renderer)
        except Exception:
            continue
        if bbox.x1 < 0 or bbox.y1 < 0 or bbox.x0 > fig_bbox.width or bbox.y0 > fig_bbox.height:
            outside_legends.append({"axes": ax.get_title()[:40]})
    checks.append(
        check(
            "visual.legend_inside_canvas",
            "visual",
            not outside_legends,
            "a legend extends outside the canvas" if outside_legends else "legends inside canvas",
            warn=True,
            evidence={"axes": outside_legends},
        )
    )

    empty_axes = [
        i for i, ax in enumerate(fig.axes)
        if ax.get_visible() and not _has_data(ax) and not ax.get_title()
        and not any(t.get_text().strip() for t in ax.texts)
        and not hasattr(ax, "_colorbar")
    ]
    checks.append(
        check(
            "visual.empty_axes",
            "visual",
            not empty_axes,
            f"{len(empty_axes)} empty axes" if empty_axes else "no empty axes",
            warn=True,
            evidence={"axes_indices": empty_axes},
        )
    )

    return checks
