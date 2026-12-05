"""PDF inspection: page geometry and font embedding."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .report import Check, check


def _page_resources(page):
    node = page
    for _ in range(8):
        if node is None:
            return None
        resources = node.get("/Resources")
        if resources is not None:
            return resources.get_object() if hasattr(resources, "get_object") else resources
        node = node.get("/Parent")
        if node is not None and hasattr(node, "get_object"):
            node = node.get_object()
    return None


def _font_descriptor(font) -> Any:
    descriptor = font.get("/FontDescriptor")
    if descriptor is not None:
        return descriptor.get_object() if hasattr(descriptor, "get_object") else descriptor
    if str(font.get("/Subtype")) == "/Type0":
        descendants = font.get("/DescendantFonts")
        if descendants:
            try:
                first = descendants[0]
                first = first.get_object() if hasattr(first, "get_object") else first
                descriptor = first.get("/FontDescriptor")
                if descriptor is not None:
                    return descriptor.get_object() if hasattr(descriptor, "get_object") else descriptor
            except Exception:
                return None
    return None


def _font_rows(font) -> dict[str, Any]:
    base = str(font.get("/BaseFont", "")).lstrip("/")
    subtype = str(font.get("/Subtype", "")).lstrip("/")
    descriptor = _font_descriptor(font)
    if subtype == "Type3":
        embedded = True
        files: list[str] = ["Type3/CharProcs"]
    elif descriptor is None:
        embedded = False
        files = []
    else:
        files = [key for key in ("/FontFile", "/FontFile2", "/FontFile3") if descriptor.get(key)]
        embedded = bool(files)
    return {
        "base_font": base,
        "subtype": subtype,
        "embedded": embedded,
        "font_files": files,
    }


def inspect_pdf(path: str | Path, *, expected_mm: tuple[float, float] | None = None) -> list[Check]:
    path = Path(path)
    checks: list[Check] = []
    if not path.exists():
        return [Check("output.pdf_exists", "output", "fail", f"missing file: {path}",
                      {"path": str(path)})]
    try:
        from pypdf import PdfReader
    except Exception as exc:
        return [
            Check("output.pdf_readable", "output", "not_run",
                  f"pypdf unavailable: {exc}", {"error": str(exc)})
        ]
    try:
        reader = PdfReader(str(path))
        pages = list(reader.pages)
    except Exception as exc:
        return [
            Check("output.pdf_readable", "output", "fail",
                  f"cannot parse PDF: {exc}", {"error": f"{type(exc).__name__}: {exc}"})
        ]

    checks.append(
        check("output.pdf_pages", "output", len(pages) > 0,
              f"{len(pages)} page(s)", evidence={"pages": len(pages)})
    )
    if not pages:
        return checks

    sizes = []
    for page in pages:
        box = page.mediabox
        width_mm = float(box.width) * 25.4 / 72.0
        height_mm = float(box.height) * 25.4 / 72.0
        sizes.append({"width_mm": round(width_mm, 1), "height_mm": round(height_mm, 1)})
    first = sizes[0]
    checks.append(
        check("output.pdf_page_size", "output",
              first["width_mm"] > 40 and first["height_mm"] > 40,
              f"first page is {first['width_mm']:.1f} x {first['height_mm']:.1f} mm",
              warn=True, evidence={"pages_mm": sizes[:6]})
    )
    if expected_mm:
        expected_w = expected_mm[0]
        ok = abs(first["width_mm"] - expected_w) / expected_w <= 0.08
        checks.append(
            check("output.pdf_physical_width", "output", ok,
                  f"page width {first['width_mm']:.1f} mm vs expected {expected_w:.1f} mm",
                  warn=True,
                  evidence={"actual_mm": first["width_mm"], "expected_mm": expected_w})
        )

    fonts: dict[tuple[str, str], dict[str, Any]] = {}
    for page in pages:
        resources = _page_resources(page)
        if not resources:
            continue
        font_dict = resources.get("/Font")
        if not font_dict:
            continue
        try:
            items = font_dict.items()
        except Exception:
            continue
        for _name, ref in items:
            try:
                font = ref.get_object() if hasattr(ref, "get_object") else ref
                row = _font_rows(font)
            except Exception:
                continue
            key = (row["base_font"], row["subtype"])
            fonts.setdefault(key, row)

    font_list = sorted(fonts.values(), key=lambda r: (r["base_font"], r["subtype"]))
    non_embedded = [f for f in font_list if not f["embedded"]]
    checks.append(
        check("output.pdf_fonts_present", "output", bool(font_list),
              f"{len(font_list)} font resource(s) found" if font_list
              else "no font resources found (raster-only or vector-outlined PDF)",
              warn=True, evidence={"fonts": font_list[:20]})
    )
    checks.append(
        check("output.pdf_fonts_embedded", "output", not non_embedded,
              f"{len(non_embedded)} font(s) are not embedded" if non_embedded
              else "all discovered fonts are embedded",
              warn=True, evidence={"non_embedded": non_embedded[:20]})
    )

    checks.append(
        check("output.pdf_size", "output", path.stat().st_size > 5_000,
              f"file size is {path.stat().st_size / 1024:.1f} KiB", warn=True,
              evidence={"bytes": path.stat().st_size})
    )
    return checks
