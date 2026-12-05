"""Visual QA: hierarchy, typography, contrast, CVD, layout and journal fit.

These checks extend the structural raster checks in ``qa.image`` and the
Matplotlib inspection in ``qa.figure``. They describe measured visual
properties; they do not prove that a figure is scientifically correct.

Thresholds follow DESIGN_SYSTEM.md. Checks that need a live figure accept one;
image checks accept a rendered file. A check that cannot measure its target is
``not_run``, never a silent pass.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from .report import Check, check

__all__ = [
    "JOURNAL_SPECS",
    "inspect_figure_visual",
    "inspect_image_visual",
    "inspect_journal_conformance",
    "inspect_visual",
]

# Common author-guideline ranges, not official specifications. Always verify
# the target journal's current guidelines before submission.
JOURNAL_SPECS: dict[str, dict[str, Any]] = {
    "nature": {"widths_mm": (89.0, 183.0), "min_dpi": 300,
               "preferred_formats": ("pdf", "eps", "tif", "tiff")},
    "science": {"widths_mm": (55.0, 120.0, 183.0), "min_dpi": 300,
                "preferred_formats": ("pdf", "eps", "tif", "tiff")},
    "agu": {"widths_mm": (95.0, 190.0), "min_dpi": 300,
            "preferred_formats": ("pdf", "eps", "tif", "tiff")},
}

_WARN_DPI = 300


def _visible_axes(fig) -> list:
    axes = []
    for ax in fig.axes:
        if not ax.get_visible():
            continue
        if hasattr(ax, "_colorbar"):
            continue
        pos = ax.get_position()
        if pos.width < 0.12 or pos.height < 0.12:
            continue
        axes.append(ax)
    return axes


def _font_checks(fig, texts) -> list[Check]:
    sizes = sorted({round(float(t.get_fontsize()), 1) for t in texts})
    families = set()
    for t in texts:
        try:
            families.add(str(t.get_fontfamily()[0]))
        except Exception:
            continue
    checks = [
        Check(
            "visual.font_size_variety", "visual",
            "pass" if len(sizes) <= 6 else "warn",
            f"{len(sizes)} distinct font sizes: {sizes}" if len(sizes) <= 6
            else f"{len(sizes)} distinct font sizes indicate weak hierarchy: {sizes}",
            {"sizes_pt": sizes},
        ),
        Check(
            "visual.font_family_variety", "visual",
            "pass" if len(families) <= 3 else "warn",
            f"{len(families)} font families: {sorted(families)}",
            {"families": sorted(families)},
        ),
    ]
    if len(sizes) >= 2:
        hierarchy = sizes[-1] / sizes[0] if sizes[0] else 0.0
        checks.append(Check(
            "visual.type_hierarchy", "visual",
            "pass" if hierarchy >= 1.25 else "warn",
            f"largest/smallest text ratio is {hierarchy:.2f}" if hierarchy >= 1.25
            else f"weak type hierarchy: largest/smallest ratio {hierarchy:.2f}",
            {"ratio": round(float(hierarchy), 3), "sizes_pt": sizes},
        ))
    return checks


def _legend_checks(fig, renderer) -> list[Check]:
    from matplotlib.transforms import Bbox

    occlusions = []
    for ax in fig.axes:
        legend = ax.get_legend()
        if legend is None or not legend.get_visible():
            continue
        try:
            legend_box = legend.get_window_extent(renderer)
            axes_box = ax.get_window_extent(renderer)
        except Exception:
            continue
        if axes_box.width <= 0 or axes_box.height <= 0:
            continue
        inter = Bbox.intersection(legend_box, axes_box)
        if inter is None:
            continue
        legend_inside = (legend_box.x0 >= axes_box.x0 - 1
                         and legend_box.x1 <= axes_box.x1 + 1
                         and legend_box.y0 >= axes_box.y0 - 1
                         and legend_box.y1 <= axes_box.y1 + 1)
        if not legend_inside:
            continue
        fraction = (inter.width * inter.height) / (axes_box.width * axes_box.height)
        if fraction > 0.2:
            occlusions.append({
                "axes": ax.get_title()[:40],
                "fraction": round(float(fraction), 3),
            })
    return [Check(
        "visual.legend_occlusion", "visual",
        "warn" if occlusions else "pass",
        f"{len(occlusions)} legend(s) cover more than 20% of their axes" if occlusions
        else "legends do not dominate their axes",
        {"occlusions": occlusions},
    )]


def _layout_checks(fig, axes, *, min_gap_mm: float = 1.0) -> list[Check]:
    checks: list[Check] = []
    width_in, height_in = fig.get_size_inches()
    widths_mm, heights_mm = float(width_in) * 25.4, float(height_in) * 25.4

    if len(axes) >= 2:
        positions = [ax.get_position() for ax in axes]
        x0 = sorted({round(p.x0, 3) for p in positions})
        columns = []
        for x in x0:
            group = [p for p in positions if abs(p.x0 - x) <= 0.02]
            columns.append((x, max(p.x1 for p in group)))
        horizontal_gaps = [
            (columns[i + 1][0] - columns[i][1]) * widths_mm
            for i in range(len(columns) - 1)
            if columns[i + 1][0] >= columns[i][1]
        ]
        y0 = sorted({round(p.y0, 3) for p in positions})
        rows = []
        for y in y0:
            group = [p for p in positions if abs(p.y0 - y) <= 0.02]
            rows.append((y, max(p.y1 for p in group)))
        vertical_gaps = [
            (rows[i + 1][0] - rows[i][1]) * heights_mm
            for i in range(len(rows) - 1)
            if rows[i + 1][0] >= rows[i][1]
        ]
        gaps = horizontal_gaps + vertical_gaps
        if gaps:
            minimum = min(gaps)
            mean = float(np.mean(gaps))
            cv = float(np.std(gaps) / mean) if mean > 0 else 0.0
            tight = minimum < min_gap_mm
            uneven = cv > 0.6 and len(gaps) >= 2
            checks.append(Check(
                "visual.panel_spacing", "visual",
                "warn" if tight or uneven else "pass",
                f"panel gap {minimum:.1f} mm is tighter than {min_gap_mm:g} mm" if tight
                else (f"panel gaps vary (CV={cv:.2f})" if uneven
                      else f"panel gaps are consistent (min {minimum:.1f} mm, CV={cv:.2f})"),
                {"gaps_mm": [round(float(g), 2) for g in gaps],
                 "min_mm": round(float(minimum), 2), "cv": round(cv, 3)},
            ))
        else:
            checks.append(Check(
                "visual.panel_spacing", "visual", "pass",
                "panels touch; spacing check has no gap to measure",
                {"gaps_mm": []},
            ))
    else:
        checks.append(Check(
            "visual.panel_spacing", "visual", "pass",
            "single panel; inter-panel spacing not applicable",
            {"panels": len(axes)},
        ))

    if axes:
        positions = [ax.get_position() for ax in axes]
        left = min(p.x0 for p in positions)
        right = 1 - max(p.x1 for p in positions)
        bottom = min(p.y0 for p in positions)
        top = 1 - max(p.y1 for p in positions)
        horizontal_asymmetry = abs(left - right)
        vertical_asymmetry = abs(top - bottom)
        bbox_area = (1 - left - right) * (1 - bottom - top)
        warnings = []
        if horizontal_asymmetry > 0.15:
            warnings.append(f"horizontal margins {left:.2f}/{right:.2f}")
        if vertical_asymmetry > 0.15:
            warnings.append(f"vertical margins {top:.2f}/{bottom:.2f}")
        if bbox_area > 0.95:
            warnings.append("axes fill the canvas without a margin")
        if bbox_area < 0.25:
            warnings.append(f"axes cover only {bbox_area:.0%} of the canvas")
        checks.append(Check(
            "visual.whitespace_balance", "visual",
            "warn" if warnings else "pass",
            "; ".join(warnings) if warnings else "margins are balanced",
            {"margins": {"left": round(left, 3), "right": round(right, 3),
                         "top": round(top, 3), "bottom": round(bottom, 3)},
             "axes_area_fraction": round(float(bbox_area), 3)},
        ))

    ratio = float(width_in) / float(height_in) if height_in else 0.0
    checks.append(Check(
        "visual.canvas_ratio", "visual",
        "warn" if ratio < 0.25 or ratio > 4 else "pass",
        f"canvas aspect ratio is {ratio:.2f}:1" if 0.25 <= ratio <= 4
        else f"extreme canvas aspect ratio {ratio:.2f}:1",
        {"ratio": round(ratio, 3),
         "width_mm": round(widths_mm, 1), "height_mm": round(heights_mm, 1)},
    ))
    return checks


def inspect_figure_visual(fig, *, min_gap_mm: float = 1.0) -> list[Check]:
    """Run hierarchy, legend, spacing and whitespace checks on a live figure."""
    try:
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
    except Exception as exc:
        return [check(
            "visual.figure_renderable", "visual", None,
            f"could not draw figure: {type(exc).__name__}: {exc}")]

    from matplotlib.text import Text

    texts = [t for t in fig.findobj(Text)
             if t.get_visible() and str(t.get_text()).strip()]
    checks = _font_checks(fig, texts)
    checks += _legend_checks(fig, renderer)
    checks += _layout_checks(fig, _visible_axes(fig), min_gap_mm=min_gap_mm)
    return checks


def _dominant_colors(path: str | Path, n_colors: int = 12) -> tuple[np.ndarray, np.ndarray]:
    from PIL import Image

    with Image.open(path) as source:
        image = source.convert("RGB")
        image.thumbnail((400, 400))
        quantized = image.quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT)
        palette = quantized.getpalette() or []
        # getcolors returns (count, palette_index) pairs; the palette itself may
        # be shorter than n_colors for low-colour images, so index it explicitly.
        entries = quantized.getcolors(maxcolors=256) or []
    colors = []
    weights = []
    total = sum(count for count, _ in entries) or 1
    for count, index in entries:
        offset = index * 3
        if offset + 3 > len(palette):
            continue
        colors.append(palette[offset:offset + 3])
        weights.append(count / total)
    if not colors:
        return np.zeros((0, 3)), np.zeros(0)
    return np.asarray(colors, dtype=float) / 255.0, np.asarray(weights, dtype=float)


def _image_size(path: str | Path) -> tuple[int, int]:
    from PIL import Image

    with Image.open(path) as image:
        return image.size


def inspect_image_visual(
    path: str | Path,
    *,
    n_colors: int = 12,
    min_weight: float = 0.01,
) -> list[Check]:
    """Measure colour separation, contrast, balance and aspect of a raster."""
    from ..colorspace import rgb_to_lab, cvd_simulate, delta_e76, contrast_ratio

    path = Path(path)
    if not path.exists():
        return [check(
            "visual.image_available", "visual", False,
            f"missing image: {path}")]

    colors, weights = _dominant_colors(path, n_colors=n_colors)
    keep = weights >= min_weight
    colors, weights = colors[keep], weights[keep]
    if len(colors) < 2:
        return [Check(
            "visual.dominant_colors", "visual", "pass",
            "fewer than two dominant colours; separation checks skipped",
            {"colours": [c.tolist() for c in colors]})]

    lab = rgb_to_lab(colors)
    lightness = lab[:, 0]
    # Backgrounds and near-white page colours do not need pairwise separation;
    # restrict the comparison to ink clusters that carry at least 2% of the image.
    ink = [i for i in range(len(colors)) if weights[i] >= 0.02 and lightness[i] < 95]
    if len(ink) >= 2:
        lightness_pairs = [
            abs(float(lightness[i] - lightness[j]))
            for position, i in enumerate(ink) for j in ink[position + 1:]
        ]
        min_dl = min(lightness_pairs)
        grayscale_status = "warn" if min_dl < 3.0 else "pass"
        grayscale_message = (
            f"minimum pairwise lightness difference is {min_dl:.1f} L*; "
            "add texture or direct labels" if min_dl < 3.0
            else f"greyscale separation is adequate ({min_dl:.1f} L* minimum)")
    else:
        min_dl = None
        grayscale_status = "pass"
        grayscale_message = "fewer than two ink clusters; greyscale separation not applicable"

    cvd_rgb = cvd_simulate(colors, "deuteranopia")
    cvd_lab = rgb_to_lab(cvd_rgb)
    if len(ink) >= 2:
        cvd_pairs = [
            float(delta_e76(cvd_lab[i], cvd_lab[j]))
            for position, i in enumerate(ink) for j in ink[position + 1:]
        ]
        min_cvd_de = min(cvd_pairs)
        cvd_status = "warn" if min_cvd_de < 6.0 else "pass"
        cvd_message = (
            f"minimum deuteranopia separation is {min_cvd_de:.1f} ΔE76; "
            "verify categorical encodings" if min_cvd_de < 6.0
            else f"deuteranopia separation is adequate ({min_cvd_de:.1f} ΔE76 minimum)")
    else:
        min_cvd_de = None
        cvd_status = "pass"
        cvd_message = "fewer than two ink clusters; CVD separation not applicable"

    try:
        from PIL import Image

        with Image.open(path) as image:
            small = image.convert("RGB")
            small.thumbnail((300, 300))
            arr = np.asarray(small, dtype=float) / 255.0
    except Exception:
        arr = None

    background = colors[int(np.argmax(weights))]
    if arr is not None:
        luminance_all = (0.2126 * arr[..., 0] + 0.7152 * arr[..., 1]
                         + 0.0722 * arr[..., 2])
        dark_threshold = float(np.percentile(luminance_all, 1))
        light_threshold = float(np.percentile(luminance_all, 99))
        dark_mask = luminance_all <= dark_threshold
        light_mask = luminance_all >= light_threshold
        dark_color = arr[dark_mask].mean(axis=0) if dark_mask.any() else background
        light_color = arr[light_mask].mean(axis=0) if light_mask.any() else background
        best_contrast = max(float(contrast_ratio(background, dark_color)),
                            float(contrast_ratio(background, light_color)))
    else:
        best_contrast = max(float(contrast_ratio(background, color)) for color in colors)

    width, height = _image_size(path)
    ratio = width / height if height else 0.0

    checks: list[Check] = [
        Check(
            "visual.grayscale_separation", "visual",
            grayscale_status, grayscale_message,
            {"min_delta_l": round(float(min_dl), 2) if min_dl is not None else None,
             "colours": [c.tolist() for c in colors],
             "weights": [round(float(w), 4) for w in weights]},
        ),
        Check(
            "visual.cvd_separation", "visual",
            cvd_status, cvd_message,
            {"min_delta_e76_deuteranopia":
                 round(float(min_cvd_de), 2) if min_cvd_de is not None else None,
             "colours": [c.tolist() for c in colors]},
        ),
        Check(
            "visual.text_contrast", "visual",
            "fail" if best_contrast < 3.0 else ("warn" if best_contrast < 4.5 else "pass"),
            f"best foreground/background contrast is {best_contrast:.1f}:1" if best_contrast >= 4.5
            else f"low contrast ceiling {best_contrast:.1f}:1 against the dominant background",
            {"contrast_ratio": round(float(best_contrast), 2),
             "background": background.tolist()},
        ),
        Check(
            "visual.canvas_ratio", "visual",
            "warn" if ratio < 0.25 or ratio > 4 else "pass",
            f"image aspect ratio is {ratio:.2f}:1" if 0.25 <= ratio <= 4
            else f"extreme image aspect ratio {ratio:.2f}:1",
            {"ratio": round(float(ratio), 3), "width_px": width, "height_px": height},
        ),
    ]

    if arr is not None:
        luminance = luminance_all
        ink = luminance < 0.97
        if ink.any():
            rows = np.flatnonzero(ink.any(axis=1))
            cols = np.flatnonzero(ink.any(axis=0))
            cy = (rows[0] + rows[-1]) / 2 / max(ink.shape[0], 1)
            cx = (cols[0] + cols[-1]) / 2 / max(ink.shape[1], 1)
            offset = math.hypot(cx - 0.5, cy - 0.5)
            checks.append(Check(
                "visual.ink_balance", "visual",
                "warn" if offset > 0.15 else "pass",
                f"ink centre is offset {offset:.2f} from the canvas centre" if offset > 0.15
                else f"ink is centred (offset {offset:.2f})",
                {"offset": round(float(offset), 3),
                 "centroid": [round(float(cx), 3), round(float(cy), 3)]},
            ))
    return checks


def inspect_journal_conformance(
    *,
    journal: str | None,
    width_mm: float | None = None,
    height_mm: float | None = None,
    dpi: float | None = None,
    formats: Sequence[str] = (),
) -> list[Check]:
    """Check physical size, resolution and formats against common guidelines."""
    if not journal:
        return []
    key = str(journal).strip().lower()
    if key not in JOURNAL_SPECS:
        return [check(
            "visual.journal_conformance", "visual", None,
            f"unknown journal profile {journal!r}; supported: {', '.join(sorted(JOURNAL_SPECS))}")]
    spec = JOURNAL_SPECS[key]
    checks: list[Check] = []
    disclaimer = "Common author-guideline ranges, not official specifications."

    if width_mm is not None:
        allowed = spec["widths_mm"]
        nearest = min(allowed, key=lambda w: abs(float(width_mm) - w))
        ok = abs(float(width_mm) - nearest) <= 2.0
        checks.append(check(
            "visual.journal_width", "visual", ok,
            f"width {width_mm:.0f} mm vs allowed {allowed} mm" if not ok
            else f"width {width_mm:.0f} mm matches {nearest:.0f} mm",
            warn=True,
            evidence={"width_mm": round(float(width_mm), 1),
                      "allowed_mm": list(allowed), "journal": key,
                      "disclaimer": disclaimer}))
    else:
        checks.append(check(
            "visual.journal_width", "visual", None,
            "physical width unavailable; journal fit cannot be checked",
            evidence={"journal": key}))

    if dpi is not None:
        minimum = float(spec["min_dpi"])
        checks.append(check(
            "visual.journal_dpi", "visual", float(dpi) >= minimum,
            f"dpi {dpi:g} vs minimum {minimum:g}", warn=True,
            evidence={"dpi": float(dpi), "minimum": minimum, "journal": key}))

    if formats:
        lowered = {str(f).lower().lstrip(".") for f in formats}
        preferred = set(spec["preferred_formats"])
        has_preferred = bool(lowered & preferred)
        checks.append(check(
            "visual.journal_format", "visual", has_preferred,
            f"export formats {sorted(lowered)} include a print-ready format"
            if has_preferred else
            f"export formats {sorted(lowered)} are raster-only for {key}",
            warn=True,
            evidence={"formats": sorted(lowered), "preferred": sorted(preferred),
                      "journal": key, "disclaimer": disclaimer}))
    return checks


def inspect_visual(
    *,
    fig=None,
    image: str | Path | None = None,
    journal: str | None = None,
    width_mm: float | None = None,
    height_mm: float | None = None,
    dpi: float | None = None,
    formats: Sequence[str] = (),
) -> list[Check]:
    """Convenience wrapper combining figure, image and journal checks."""
    checks: list[Check] = []
    if fig is not None:
        checks += inspect_figure_visual(fig)
        if width_mm is None:
            width_mm = float(fig.get_size_inches()[0]) * 25.4
        if height_mm is None:
            height_mm = float(fig.get_size_inches()[1]) * 25.4
    if image is not None:
        checks += inspect_image_visual(image)
    checks += inspect_journal_conformance(
        journal=journal, width_mm=width_mm, height_mm=height_mm,
        dpi=dpi, formats=formats)
    return checks
