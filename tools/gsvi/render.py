"""Figure/animation export with embedded metadata and a QA sidecar."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from .paths import ROOT
from .presets import Preset, load_preset
from .qa import (
    Check,
    aggregate,
    check,
    inspect_figure,
    inspect_image,
    inspect_pdf,
    write_report,
)
from .qa.image import _ink_margin, _text_size_checks


def _relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except Exception:
        return str(path)


def _stamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _metadata(preset: Preset, meta: Mapping[str, Any], dpi: int) -> dict[str, str]:
    subject = f"preset={preset.id}; dpi={dpi}"
    if meta.get("subject"):
        subject += f"; {meta['subject']}"
    return {
        "Title": str(meta.get("title", ""))[:300],
        "Author": str(meta.get("author", "GeoScience Visual Intelligence"))[:300],
        "Subject": subject[:900],
        "Keywords": str(meta.get("keywords", ""))[:900],
        "Creator": "GSVI (Matplotlib)",
        "Producer": "GSVI",
    }


def save_figure(
    fig,
    path: str | Path,
    preset: Preset | str = "nature",
    *,
    formats: Sequence[str] = ("png",),
    dpi: int | None = None,
    run_qa: bool = True,
    meta: Mapping[str, Any] | None = None,
    strict: bool = False,
) -> dict[str, Any]:
    """Save one figure in one or more formats, then inspect the output.

    Returns a dict with written files, design metadata and the QA report. The
    QA verdict is PASS / CONDITIONAL_PASS / FAIL / INSUFFICIENT_EVIDENCE.
    """
    p = preset if isinstance(preset, Preset) else load_preset(preset)
    path = Path(path)
    stem = path.with_suffix("")
    stem.parent.mkdir(parents=True, exist_ok=True)
    meta = dict(meta or {})
    if meta.get("script"):
        meta["script"] = _relative(Path(str(meta["script"])))
    dpi = int(round(dpi or p.raw["figure"].get("dpi", 300)))
    title = str(meta.get("title", stem.name))
    metadata = _metadata(p, meta, dpi)
    metadata["Title"] = metadata["Title"] or title

    files: list[Path] = []
    for fmt in formats:
        fmt = fmt.lower().lstrip(".")
        out = stem.with_suffix(f".{fmt}")
        kwargs: dict[str, Any] = {"dpi": dpi, "format": fmt}
        if fmt in ("png", "pdf"):
            kwargs["metadata"] = metadata
        elif fmt == "svg":
            # Matplotlib's SVG writer accepts only Dublin Core keys; passing
            # PNG/PDF keys such as Author or Producer raises ValueError.
            svg_keys = {"Creator", "Date", "Description", "Title", "Publisher",
                        "Contributor", "Coverage", "Format", "Identifier",
                        "Language", "Relation", "Rights", "Source", "Type",
                        "Keywords"}
            kwargs["metadata"] = {k: v for k, v in metadata.items() if k in svg_keys}
        fig.savefig(out, **kwargs)
        files.append(out)

    qa_report = None
    if run_qa:
        checks = inspect_figure(fig)
        for out in files:
            suffix = out.suffix.lower()
            if suffix in (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".gif", ".webp"):
                checks += inspect_image(out, expected_dpi=dpi)
            elif suffix == ".pdf":
                checks += inspect_pdf(out)
            elif suffix == ".svg":
                checks.append(
                    check("output.svg_present", "output", out.stat().st_size > 1000,
                          f"SVG written ({out.stat().st_size / 1024:.1f} KiB)", warn=True)
                )
        context = {
            "script": _relative(Path(meta.get("script", ""))) if meta.get("script") else "",
            "figure": _relative(stem),
            "title": title,
            "preset": p.id,
            "palettes": dict(p.raw.get("palette", {})),
            "dpi": dpi,
            "formats": list(formats),
            "data": meta.get("data", {}),
        }
        qa_report = aggregate(checks, context)
        write_report(qa_report, stem.with_suffix(".qa.json"))

    files_mm: dict[str, dict[str, float]] = {}
    for out in files:
        if out.suffix.lower() in (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp"):
            try:
                from PIL import Image

                with Image.open(out) as im:
                    px_w, px_h = im.size
                    info_dpi = im.info.get("dpi")
                    file_dpi = float(info_dpi[0]) if info_dpi else float(dpi)
                files_mm[out.name] = {
                    "width": round(px_w / file_dpi * 25.4, 1),
                    "height": round(px_h / file_dpi * 25.4, 1),
                    "dpi": round(file_dpi, 1),
                }
            except Exception:
                pass
        elif out.suffix.lower() == ".pdf":
            try:
                from pypdf import PdfReader

                page = PdfReader(str(out)).pages[0]
                box = page.mediabox
                files_mm[out.name] = {
                    "width": round(float(box.width) / 72 * 25.4, 1),
                    "height": round(float(box.height) / 72 * 25.4, 1),
                }
            except Exception:
                pass

    sidecar = {
        "title": title,
        "preset": p.id,
        "preset_file": _relative(p.path),
        "palettes": dict(p.raw.get("palette", {})),
        "figure_mm": {
            "width": round(float(fig.get_size_inches()[0]) * 25.4, 1),
            "height": round(float(fig.get_size_inches()[1]) * 25.4, 1),
            "preset_width": p.raw["figure"].get("width_mm"),
            "preset_height": p.raw["figure"].get("height_mm"),
        },
        "dpi": dpi,
        "files": [_relative(f) for f in files],
        "files_mm": files_mm,
        "qa": _relative(stem.with_suffix(".qa.json")) if qa_report else None,
        "meta": meta,
        "generated_at": _stamp(),
    }
    (stem.with_suffix(".meta.json")).write_text(
        json.dumps(sidecar, indent=2, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )

    if strict and qa_report and qa_report["verdict"] in ("FAIL", "INSUFFICIENT_EVIDENCE"):
        raise RuntimeError(f"QA verdict {qa_report['verdict']} for {stem.name}")

    return {
        "files": [str(f) for f in files],
        "qa": qa_report,
        "meta": sidecar,
    }


def save_animation(
    anim,
    path: str | Path,
    *,
    fps: int = 8,
    dpi: int = 150,
    run_qa: bool = True,
    meta: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Save a Matplotlib animation as a deterministic GIF (Pillow writer)."""
    from matplotlib.animation import PillowWriter

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = dict(meta or {})
    if meta.get("script"):
        meta["script"] = _relative(Path(str(meta["script"])))
    anim.save(path, writer=PillowWriter(fps=fps), dpi=dpi)
    report = None
    if run_qa:
        checks = [
            check("output.animation_present", "output", path.exists() and path.stat().st_size > 10_000,
                  f"animation written ({path.stat().st_size / 1024:.0f} KiB)", warn=True),
        ]
        checks += inspect_image(path, min_dpi=dpi, min_width_px=400)
        report = aggregate(checks, {"figure": _relative(path), "fps": fps, "dpi": dpi,
                                    "meta": meta})
        write_report(report, path.with_name(path.stem + ".anim.qa.json"))
    return {"file": str(path), "qa": report}


def save_image(
    image,
    path: str | Path,
    *,
    dpi: int = 300,
    run_qa: bool = True,
    meta: Mapping[str, Any] | None = None,
    extra_checks: Sequence[Check] | None = None,
) -> dict[str, Any]:
    """Save a NumPy RGB/RGBA array or image file with DPI metadata and QA.

    ``extra_checks`` lets engine-specific callers (e.g. ``save_pyvista``) merge
    additional raster checks into the same ``.qa.json`` report.
    """
    from PIL import Image

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = dict(meta or {})
    if meta.get("script"):
        meta["script"] = _relative(Path(str(meta["script"])))
    if isinstance(image, (str, Path)):
        with Image.open(image) as source:
            img = source.convert("RGB")
    else:
        import numpy as np

        array = np.asarray(image)
        if array.dtype != np.uint8:
            array = np.clip(array, 0, 255).astype(np.uint8)
        if array.ndim == 2:
            array = np.repeat(array[..., None], 3, axis=-1)
        if array.shape[-1] == 4:
            array = array[..., :3]
        img = Image.fromarray(array)
    img.save(path, dpi=(dpi, dpi))
    px_w, px_h = img.size
    width_mm = round(px_w / dpi * 25.4, 1)
    height_mm = round(px_h / dpi * 25.4, 1)
    report = None
    if run_qa:
        checks = inspect_image(path, expected_dpi=dpi)
        if extra_checks:
            checks += list(extra_checks)
        report = aggregate(checks, {"figure": _relative(path), "dpi": dpi,
                                    "meta": meta})
        write_report(report, path.with_suffix(".qa.json"))
    sidecar = {"title": meta.get("title", path.stem), "dpi": dpi,
               "figure_mm": {"width": width_mm, "height": height_mm},
               "files_mm": {path.name: {"width": width_mm, "height": height_mm,
                                        "dpi": float(dpi)}},
               "file": _relative(path), "meta": meta, "generated_at": _stamp()}
    path.with_suffix(".meta.json").write_text(
        json.dumps(sidecar, indent=2, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    return {"file": str(path), "qa": report}


def save_pyvista(
    plotter,
    path: str | Path,
    *,
    width: int = 2400,
    height: int = 1600,
    dpi: int = 300,
    run_qa: bool = True,
    meta: Mapping[str, Any] | None = None,
    text_sizes_px: Mapping[str, float | Sequence[float]] | None = None,
    min_text_pt: float = 6.0,
) -> dict[str, Any]:
    """Render a PyVista plotter offscreen and save a DPI-tagged PNG.

    ``text_sizes_px`` registers the pixel font sizes actually used by the
    scene (PyVista sizes text in raster pixels). Each entry is converted to
    points at ``dpi``: below 4.5 pt FAILs, below ``min_text_pt`` WARNs. All
    PyVista outputs also get a raster ``visual.ink_margin`` check.
    """
    image = plotter.screenshot(return_img=True, window_size=(width, height))
    extra_checks: list[Check] = []
    if run_qa:
        extra_checks.append(_ink_margin(image, dpi))
        if text_sizes_px:
            extra_checks += _text_size_checks(text_sizes_px, dpi, min_text_pt)
    return save_image(
        image, path, dpi=dpi, run_qa=run_qa, meta=meta,
        extra_checks=extra_checks,
    )
