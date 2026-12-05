"""Raster output inspection: dimensions, DPI, blank bands, ink and contrast."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from .report import Check, check

# Explicit thresholds for PyVista raster text and raster ink margins.
HARD_MIN_TEXT_PT = 4.5          # below this a label is unreadable in print: FAIL
INK_MARGIN_WARN_MM = 1.5        # tighter than this: WARN (footnotes may hug edge)
INK_MARGIN_FAIL_MM = 0.5        # tighter than this: FAIL (content touches/crops)
INK_WHITE_THRESHOLD = 8         # 8/255: pixels this close to white are background


def _dpi_from_image(img) -> tuple[float | None, dict[str, Any]]:
    info = getattr(img, "info", {}) or {}
    dpi = info.get("dpi")
    source = "info"
    if isinstance(dpi, (tuple, list)) and len(dpi) >= 2 and float(dpi[0]) > 1:
        return float(dpi[0]), {"source": source}
    if getattr(img, "format", "") == "TIFF":
        try:
            tags = img.tag_v2
            x = tags.get(282)
            if x is not None:
                value = float(x[0]) / float(x[1]) if isinstance(x, tuple) else float(x)
                return value, {"source": "tiff_tag"}
        except Exception:
            pass
    return None, {"source": None}


def _longest_run(mask: np.ndarray) -> int:
    best = 0
    current = 0
    for value in mask:
        if value:
            current += 1
            best = max(best, current)
        else:
            current = 0
    return best


def _text_size_checks(
    text_sizes_px: Mapping[str, float | Sequence[float]],
    dpi: float,
    min_text_pt: float = 6.0,
    *,
    hard_min_pt: float = HARD_MIN_TEXT_PT,
) -> list[Check]:
    """Judge registered PyVista pixel text sizes as printable point sizes.

    PyVista sizes text in raster pixels, so the printable size at ``dpi`` is
    ``px / dpi * 72`` points. A sequence value (one setting driving several
    text objects) is judged by its smallest element. Entries below
    ``hard_min_pt`` FAIL; entries below ``min_text_pt`` WARN.
    """
    if dpi <= 0:
        raise ValueError("dpi must be positive")
    sizes_pt: dict[str, float] = {}
    for label, value in text_sizes_px.items():
        if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
            px = min(float(v) for v in value)
        else:
            px = float(value)
        sizes_pt[str(label)] = px / float(dpi) * 72.0

    hard_small = [(label, round(pt, 2)) for label, pt in sizes_pt.items()
                  if pt < hard_min_pt]
    small = [(label, round(pt, 2)) for label, pt in sizes_pt.items()
             if hard_min_pt <= pt < min_text_pt]

    def _describe(entries: list[tuple[str, float]]) -> str:
        return ", ".join(f"'{label}' {pt:.2f} pt" for label, pt in entries)

    hard_message = (
        f"{len(hard_small)} PyVista text entry(ies) below {hard_min_pt:g} pt: "
        + _describe(hard_small)
        if hard_small
        else f"all {len(sizes_pt)} registered text entry(ies) are at or above "
             f"{hard_min_pt:g} pt"
    )
    small_message = (
        f"{len(small)} PyVista text entry(ies) below {min_text_pt:g} pt: "
        + _describe(small)
        if small
        else f"all {len(sizes_pt)} registered text entry(ies) are at or above "
             f"{min_text_pt:g} pt"
    )
    all_sizes = {label: round(pt, 2) for label, pt in sizes_pt.items()}
    return [
        Check(
            "visual.min_font_size",
            "visual",
            "fail" if hard_small else "pass",
            hard_message,
            {"hard_min_pt": hard_min_pt, "below_hard_min": hard_small,
             "sizes_pt": all_sizes},
        ),
        Check(
            "visual.small_font_warning",
            "visual",
            "warn" if small else "pass",
            small_message,
            {"min_text_pt": min_text_pt, "small": small, "sizes_pt": all_sizes},
        ),
    ]


def _ink_margin(
    image,
    dpi: float,
    *,
    threshold: int = INK_WHITE_THRESHOLD,
    warn_mm: float = INK_MARGIN_WARN_MM,
    fail_mm: float = INK_MARGIN_FAIL_MM,
) -> Check:
    """Measure the clear margin between content ink and the four canvas edges.

    Ink is any pixel whose strongest channel differs from white by more than
    ``threshold``/255. The content bounding box is measured to each edge in
    millimetres (``px / dpi * 25.4``). A minimum margin below ``fail_mm`` means
    content reaches the canvas edge (clipping); below ``warn_mm`` is tight.
    """
    if dpi <= 0:
        raise ValueError("dpi must be positive")
    arr = np.asarray(image)
    if arr.ndim == 2:
        arr = np.repeat(arr[..., None], 3, axis=-1)
    if arr.ndim != 3 or arr.shape[-1] < 3:
        raise ValueError(f"expected an HxWx3 image array, got shape {arr.shape}")
    rgb = arr[..., :3].astype(np.int16)
    ink = np.abs(rgb - 255).max(axis=-1) > threshold
    if not ink.any():
        return Check(
            "visual.ink_margin", "visual", "not_run",
            "no non-background pixels; ink margin cannot be measured",
            {"threshold": threshold, "dpi": float(dpi)},
        )
    rows = np.flatnonzero(ink.any(axis=1))
    cols = np.flatnonzero(ink.any(axis=0))
    height, width = ink.shape
    margins_px = {
        "top": int(rows[0]),
        "bottom": int(height - 1 - rows[-1]),
        "left": int(cols[0]),
        "right": int(width - 1 - cols[-1]),
    }
    margins_mm_raw = {name: px / float(dpi) * 25.4
                      for name, px in margins_px.items()}
    edge = min(margins_mm_raw, key=margins_mm_raw.get)
    min_mm = margins_mm_raw[edge]
    margins_mm = {name: round(mm, 2) for name, mm in margins_mm_raw.items()}
    if min_mm < fail_mm:
        status = "fail"
        message = (f"minimum ink margin {min_mm:.2f} mm at the {edge} edge "
                   f"(< {fail_mm:g} mm: content touches or is clipped)")
    elif min_mm < warn_mm:
        status = "warn"
        message = (f"minimum ink margin {min_mm:.2f} mm at the {edge} edge "
                   f"(< {warn_mm:g} mm: tight margin)")
    else:
        status = "pass"
        message = f"minimum ink margin {min_mm:.2f} mm at the {edge} edge"
    return Check(
        "visual.ink_margin", "visual", status, message,
        {"min_mm": round(min_mm, 2), "nearest_edge": edge,
         "margins_mm": margins_mm, "margins_px": margins_px,
         "warn_mm": warn_mm, "fail_mm": fail_mm,
         "threshold": threshold},
    )


def inspect_image(
    path: str | Path,
    *,
    expected_dpi: float | None = None,
    min_dpi: float = 300,
    min_width_px: int = 600,
    expected_mm: tuple[float, float] | None = None,
) -> list[Check]:
    from PIL import Image

    path = Path(path)
    checks: list[Check] = []
    if not path.exists():
        return [
            Check("output.file_exists", "output", "fail", f"missing file: {path}",
                  {"path": str(path)})
        ]
    size_bytes = path.stat().st_size
    checks.append(
        check("output.file_size", "output", size_bytes > 5_000,
              f"file size is {size_bytes / 1024:.1f} KiB", warn=True,
              evidence={"bytes": size_bytes})
    )
    try:
        with Image.open(path) as probe:
            probe.verify()
        img = Image.open(path)
    except Exception as exc:
        return checks + [
            Check("output.file_valid", "output", "fail", f"cannot read image: {exc}",
                  {"error": f"{type(exc).__name__}: {exc}"})
        ]

    fmt = (img.format or "").upper()
    width, height = img.size
    checks.append(
        check("output.format", "output", fmt in ("PNG", "JPEG", "TIFF", "WEBP", "GIF"),
              f"format is {fmt or 'unknown'}", warn=True, evidence={"format": fmt})
    )
    checks.append(
        check("output.dimensions", "output", width >= min_width_px,
              f"image is {width} x {height} px", warn=True,
              evidence={"width_px": width, "height_px": height, "min_width_px": min_width_px})
    )

    dpi, dpi_meta = _dpi_from_image(img)
    if fmt == "GIF":
        # GIF is a screen/animation format; DPI metadata is not part of its
        # contract. Judge dimensions and content, not a missing print density.
        checks.append(
            check("output.dpi_metadata", "output", True,
                  "GIF: DPI metadata not required", warn=True, evidence=dpi_meta)
        )
    elif dpi is None:
        checks.append(
            check("output.dpi_metadata", "output", False,
                  "no usable DPI metadata", warn=True, evidence=dpi_meta)
        )
    else:
        checks.append(
            check("output.dpi_metadata", "output", True,
                  f"DPI metadata is {dpi:.0f}", evidence={"dpi": dpi, **dpi_meta})
        )
        if expected_dpi:
            ok = abs(dpi - expected_dpi) / expected_dpi <= 0.03
            checks.append(
                check("output.dpi_expected", "output", ok,
                      f"DPI {dpi:.0f} vs requested {expected_dpi:.0f}", warn=True,
                      evidence={"actual": dpi, "expected": expected_dpi})
            )
        if min_dpi:
            checks.append(
                check("output.dpi_minimum", "output", dpi + 0.5 >= min_dpi,
                      f"DPI {dpi:.0f} vs minimum {min_dpi:.0f}", warn=True,
                      evidence={"actual": dpi, "minimum": min_dpi})
            )

    if expected_mm and dpi:
        expected_px = expected_mm[0] / 25.4 * dpi
        ok = abs(width - expected_px) / expected_px <= 0.08
        checks.append(
            check("output.physical_width", "output", ok,
                  f"width {width}px vs expected {expected_px:.0f}px for {expected_mm[0]:.0f} mm",
                  warn=True, evidence={"actual_px": width, "expected_px": round(expected_px)})
        )

    mode = img.mode
    checks.append(
        check("output.color_mode", "output", mode not in ("CMYK", "YCbCr"),
              f"colour mode is {mode}", warn=True, evidence={"mode": mode})
    )

    work = img.convert("RGB")
    work.thumbnail((900, 900))
    arr = np.asarray(work, dtype=np.float32) / 255.0
    lum = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    ink = lum < 0.97
    coverage = float(ink.mean())
    checks.append(
        check("visual.ink_coverage", "visual", coverage >= 0.005,
              f"ink covers {coverage:.1%} of the image", warn=True,
              evidence={"ink_fraction": round(coverage, 4)})
    )
    if coverage < 0.02:
        checks.append(
            check("visual.blank_figure", "visual", False,
                  "less than 2% of the image carries ink", warn=True,
                  evidence={"ink_fraction": round(coverage, 4)})
        )

    h, w = ink.shape
    band = max(1, int(round(min(h, w) * 0.02)))
    strips = {
        "top": (slice(0, band), slice(None)),
        "bottom": (slice(-band, None), slice(None)),
        "left": (slice(None), slice(0, band)),
        "right": (slice(None), slice(-band, None)),
    }
    borders = {}
    touched = []
    for name, slc in strips.items():
        values = lum[slc]
        borders[name] = float((values < 0.97).mean())
        # A uniform background reaching the canvas edge is intentional full-bleed,
        # not clipped content. Only non-uniform ink at the edge is suspicious.
        if borders[name] > 0.85 and float(values.std()) >= 0.03:
            touched.append(name)
    checks.append(
        check("visual.edge_clipping", "visual", not touched,
              f"non-uniform content touches the {', '.join(touched)} edge(s)" if touched
              else "no non-uniform ink area touches the canvas edge",
              warn=True,
              evidence={k: round(v, 3) for k, v in borders.items()})
    )

    row_blank = ink.mean(axis=1) < 0.002
    col_blank = ink.mean(axis=0) < 0.002
    longest_row = _longest_run(row_blank) / max(h, 1)
    longest_col = _longest_run(col_blank) / max(w, 1)
    largest = max(longest_row, longest_col)
    checks.append(
        check("visual.blank_band", "visual", largest <= 0.6,
              f"largest blank band is {largest:.0%} of the image", warn=True,
              evidence={"row": round(longest_row, 3), "column": round(longest_col, 3)})
    )

    contrast = float(np.std(lum))
    checks.append(
        check("visual.tonal_contrast", "visual", contrast >= 0.03,
              f"luminance standard deviation is {contrast:.3f}", warn=True,
              evidence={"std_luminance": round(contrast, 4)})
    )

    unique = len(np.unique((arr * 255).astype(np.uint8).reshape(-1, 3), axis=0))
    checks.append(
        check("visual.colour_count", "visual", unique >= 8,
              f"{unique} unique colours in the downsampled image", warn=True,
              evidence={"unique_colours": int(unique)})
    )

    if img.mode == "RGBA":
        alpha = np.asarray(img.getchannel("A"))
        if alpha.min() < 255:
            checks.append(
                Check("output.alpha", "output", "warn",
                      "image has transparency; journal workflows usually expect opaque files",
                      {"alpha_min": int(alpha.min()), "alpha_max": int(alpha.max())})
            )
    img.close()
    return checks
