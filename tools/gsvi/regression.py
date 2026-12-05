"""Perceptual image regression with explicit thresholds.

This is a guard against accidental visual changes, not a proof of quality.
Use it together with rendering QA.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any, Iterable

import numpy as np

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".gif"}


def _pil():
    from PIL import Image

    return Image


def dhash(path: str | Path, hash_size: int = 8) -> int:
    Image = _pil()
    with Image.open(path) as im:
        small = im.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
        arr = np.asarray(small, dtype=np.int16)
    bits = (arr[:, 1:] > arr[:, :-1]).flatten()
    value = 0
    for bit in bits:
        value = (value << 1) | int(bit)
    return value


def hamming(a: int, b: int) -> int:
    return int((a ^ b).bit_count())


def _gray(path: str | Path, max_size: int = 1200) -> np.ndarray:
    Image = _pil()
    with Image.open(path) as im:
        im = im.convert("L")
        im.thumbnail((max_size, max_size))
        return np.asarray(im, dtype=np.float32) / 255.0


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def compare_images(
    a: str | Path,
    b: str | Path,
    *,
    pass_ssim: float = 0.995,
    pass_hash: int = 2,
    warn_ssim: float = 0.98,
    warn_hash: int = 6,
) -> dict[str, Any]:
    a, b = Path(a), Path(b)
    if not a.exists() or not b.exists():
        return {"a": str(a), "b": str(b), "verdict": "FAIL",
                "error": "missing file", "exists_a": a.exists(), "exists_b": b.exists()}
    ga, gb = _gray(a), _gray(b)
    if ga.shape != gb.shape:
        Image = _pil()
        with Image.open(b) as im:
            im = im.convert("L").resize((ga.shape[1], ga.shape[0]), Image.Resampling.LANCZOS)
            gb = np.asarray(im, dtype=np.float32) / 255.0
    rmse = float(np.sqrt(np.mean((ga - gb) ** 2)))
    psnr = float("inf") if rmse == 0 else float(20 * np.log10(1.0 / rmse))
    try:
        from skimage.metrics import structural_similarity

        ssim = float(structural_similarity(ga, gb, data_range=1.0))
    except Exception:
        ssim = float(max(0.0, 1.0 - rmse))
    hash_a, hash_b = dhash(a), dhash(b)
    distance = hamming(hash_a, hash_b)
    if ssim >= pass_ssim and distance <= pass_hash:
        verdict = "PASS"
    elif ssim >= warn_ssim and distance <= warn_hash:
        verdict = "CONDITIONAL_PASS"
    else:
        verdict = "FAIL"
    return {
        "a": str(a),
        "b": str(b),
        "verdict": verdict,
        "ssim": round(ssim, 6),
        "rmse": round(rmse, 6),
        "psnr_db": round(psnr, 2) if np.isfinite(psnr) else None,
        "dhash_distance": distance,
        "size_a": list(ga.shape[::-1]),
        "size_b": list(gb.shape[::-1]),
    }


def _images(root: Path, exclude: Iterable[str] = ()) -> list[Path]:
    excluded = tuple(str(e).strip("/") for e in exclude if str(e).strip("/"))
    images = []
    for path in sorted(p for p in root.rglob("*")
                       if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES):
        rel = path.relative_to(root).as_posix()
        if any(rel == e or rel.startswith(e + "/") for e in excluded):
            continue
        images.append(path)
    return images


def compare_dirs(baseline: str | Path, current: str | Path,
                 exclude: Iterable[str] = ()) -> dict[str, Any]:
    baseline, current = Path(baseline), Path(current)
    if not baseline.exists():
        return {"verdict": "INSUFFICIENT_EVIDENCE", "error": f"missing baseline: {baseline}"}
    if not current.exists():
        return {"verdict": "INSUFFICIENT_EVIDENCE", "error": f"missing current: {current}"}
    base_images = _images(baseline, exclude)
    if not base_images:
        return {"verdict": "INSUFFICIENT_EVIDENCE", "error": "baseline contains no images"}
    comparisons = []
    missing = []
    for base in base_images:
        rel = base.relative_to(baseline)
        candidate = current / rel
        if not candidate.exists():
            missing.append(str(rel))
            comparisons.append({"baseline": str(rel), "current": None, "verdict": "FAIL",
                                "error": "missing current image"})
        else:
            result = compare_images(base, candidate)
            result["relative"] = str(rel)
            comparisons.append(result)
    current_rel = {str(p.relative_to(current)) for p in _images(current, exclude)}
    extra = sorted(current_rel - {str(p.relative_to(baseline)) for p in base_images})
    if any(c["verdict"] == "FAIL" for c in comparisons):
        verdict = "FAIL"
    elif any(c["verdict"] == "CONDITIONAL_PASS" for c in comparisons):
        verdict = "CONDITIONAL_PASS"
    else:
        verdict = "PASS"
    return {
        "verdict": verdict,
        "baseline": str(baseline),
        "current": str(current),
        "count": len(comparisons),
        "missing": missing,
        "extra_current_images": extra,
        "comparisons": comparisons,
    }


def capture_baseline(source: str | Path, baseline: str | Path, overwrite: bool = False,
                     exclude: Iterable[str] = ()) -> dict[str, Any]:
    source, baseline = Path(source), Path(baseline)
    baseline.mkdir(parents=True, exist_ok=True)
    copied, skipped = [], []
    for image in _images(source, exclude):
        rel = image.relative_to(source)
        target = baseline / rel
        if target.exists() and not overwrite:
            skipped.append(str(rel))
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(image, target)
        copied.append(str(rel))
    manifest = {
        "source": str(source),
        "baseline": str(baseline),
        "images": {
            rel: {"dhash": f"{dhash(baseline / rel):016x}", "sha256": _sha256(baseline / rel),
                  "bytes": (baseline / rel).stat().st_size}
            for rel in copied
        },
        "skipped": skipped,
    }
    (baseline / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return {"copied": copied, "skipped": skipped, "manifest": str(baseline / "manifest.json")}


def write_diff(a: str | Path, b: str | Path, out: str | Path) -> Path:
    Image = _pil()
    with Image.open(a) as ia, Image.open(b) as ib:
        ia = ia.convert("RGB")
        ib = ib.convert("RGB").resize(ia.size)
        arr_a = np.asarray(ia, dtype=np.int16)
        arr_b = np.asarray(ib, dtype=np.int16)
        diff = np.abs(arr_a - arr_b).astype(np.uint8)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(diff).save(out)
    return out
