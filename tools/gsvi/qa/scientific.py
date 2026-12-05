"""Scientific QA: data, statistical and geoscientific correctness.

Unlike rendering QA, these checks inspect the inputs and the analytical
choices, not the pixels. Every check requires explicit evidence: when a fact
is unknown the check is ``not_run`` (INSUFFICIENT_EVIDENCE), never a silent
pass. The caller supplies facts (sample size, CRS, units, a design/claim pair);
this module applies the rules and records them.
"""
from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import numpy as np

from .report import Check, check

__all__ = [
    "inspect_dataframe",
    "inspect_array",
    "inspect_geo",
    "inspect_raster",
    "inspect_alignment",
    "inspect_grid_alignment",
    "audit_statistics",
]


def _finite_stats(values) -> dict[str, Any]:
    arr = np.asarray(values, dtype=float)
    finite = np.isfinite(arr)
    n_total = int(arr.size)
    n_finite = int(finite.sum())
    finite_values = arr[finite]
    return {
        "n_total": n_total,
        "n_finite": n_finite,
        "finite_fraction": n_finite / n_total if n_total else 0.0,
        "min": float(finite_values.min()) if n_finite else None,
        "max": float(finite_values.max()) if n_finite else None,
    }


def inspect_dataframe(
    frame,
    *,
    name: str = "data",
    required_columns: Sequence[str] = (),
    numeric_columns: Sequence[str] | None = None,
    units: Mapping[str, str] | None = None,
    require_units: bool = False,
    time_column: str | None = None,
    max_missing: float = 0.2,
    min_rows: int = 10,
    outlier_iqr: float = 3.0,
) -> list[Check]:
    """Audit a tabular dataset (pandas DataFrame-like)."""
    import pandas as pd

    checks: list[Check] = []
    rows, cols = frame.shape
    checks.append(Check(
        "scientific.data.shape", "scientific",
        "pass" if rows >= min_rows else "warn",
        f"{name}: {rows} rows x {cols} columns"
        + ("" if rows >= min_rows else f" (below the {min_rows}-row threshold)"),
        {"rows": int(rows), "columns": int(cols), "min_rows": min_rows},
    ))

    columns = list(frame.columns)
    missing_columns = [c for c in required_columns if c not in columns]
    checks.append(
        check(
            "scientific.data.columns",
            "scientific",
            not missing_columns,
            f"missing required column(s): {', '.join(map(str, missing_columns))}"
            if missing_columns else "all required columns present",
            evidence={"required": list(required_columns), "missing": missing_columns,
                      "present": [str(c) for c in columns][:50]},
        )
    )

    if rows:
        missing = frame.isna().mean()
        worst_column = str(missing.idxmax()) if len(missing) else ""
        worst_fraction = float(missing.max()) if len(missing) else 0.0
        missing_required = [c for c in required_columns
                            if c in columns and float(missing[c]) >= 1.0]
        if missing_required:
            status, ok, message = "fail", False, (
                f"required column(s) entirely missing: {', '.join(map(str, missing_required))}")
        elif worst_fraction > max_missing:
            status, ok, message = "warn", True, (
                f"column {worst_column!r} is {worst_fraction:.0%} missing "
                f"(threshold {max_missing:.0%})")
        else:
            status, ok, message = "pass", True, (
                f"worst column missingness {worst_fraction:.1%} ({worst_column})")
        checks.append(Check(
            "scientific.data.missing", "scientific", status, message,
            {"worst_column": worst_column, "worst_fraction": round(worst_fraction, 4),
             "max_missing": max_missing, "missing_required": missing_required},
        ))

        duplicates = int(frame.duplicated().sum())
        checks.append(Check(
            "scientific.data.duplicates", "scientific",
            "warn" if duplicates else "pass",
            f"{duplicates} duplicate row(s)" if duplicates else "no duplicate rows",
            {"duplicates": duplicates, "fraction": round(duplicates / rows, 4)},
        ))
    else:
        checks.append(check(
            "scientific.data.missing", "scientific", False,
            "cannot assess missingness: no rows", evidence={"rows": 0}))

    if numeric_columns is None:
        dtypes = getattr(frame, "dtypes", None)
        numeric_columns = []
        if dtypes is not None:
            for column, dtype in dtypes.items():
                if pd.api.types.is_numeric_dtype(dtype) or str(dtype) == "boolean":
                    numeric_columns.append(str(column))
    non_numeric = []
    for column in numeric_columns:
        if column not in columns:
            non_numeric.append((column, "absent"))
            continue
        dtype = frame[column].dtype
        if not pd.api.types.is_numeric_dtype(dtype):
            non_numeric.append((column, str(dtype)))
    checks.append(check(
        "scientific.data.types", "scientific", not non_numeric,
        f"non-numeric declared column(s): {non_numeric}" if non_numeric
        else f"{len(numeric_columns)} numeric column(s) verified",
        evidence={"non_numeric": non_numeric, "numeric_columns": list(numeric_columns)[:50]},
    ))

    constant = []
    for column in numeric_columns:
        if column in columns and rows > 1:
            series = frame[column].dropna()
            if (len(series) > 1
                    and pd.api.types.is_numeric_dtype(series.dtype)
                    and float(series.max()) == float(series.min())):
                constant.append(str(column))
    checks.append(Check(
        "scientific.data.constant", "scientific",
        "warn" if constant else "pass",
        f"constant column(s) carry no information: {', '.join(constant)}" if constant
        else "no constant numeric columns",
        {"constant_columns": constant},
    ))

    outlier_columns: list[dict[str, Any]] = []
    for column in numeric_columns:
        if column not in columns or not pd.api.types.is_numeric_dtype(frame[column].dtype):
            continue
        series = frame[column].dropna()
        if len(series) < 8:
            continue
        q1, q3 = np.percentile(series, [25, 75])
        iqr = float(q3 - q1)
        if iqr <= 0:
            continue
        low, high = q1 - outlier_iqr * iqr, q3 + outlier_iqr * iqr
        outside = float(((series < low) | (series > high)).mean())
        if outside > 0.05:
            outlier_columns.append({"column": str(column), "fraction": round(outside, 4),
                                    "fences": [round(float(low), 4), round(float(high), 4)]})
    checks.append(Check(
        "scientific.data.outliers", "scientific",
        "warn" if outlier_columns else "pass",
        f"{len(outlier_columns)} column(s) have >5% values beyond {outlier_iqr:g}x IQR" if outlier_columns
        else "no column exceeds the outlier warning threshold",
        {"columns": outlier_columns, "iqr_multiplier": outlier_iqr},
    ))

    if time_column is not None:
        if time_column not in columns:
            checks.append(check(
                "scientific.time.order", "scientific", False,
                f"time column {time_column!r} is absent",
                evidence={"time_column": time_column}))
        else:
            try:
                import pandas as pd

                raw = frame[time_column]
                parsed = pd.to_datetime(raw, errors="coerce")
                unparseable = int(parsed.isna().sum() - raw.isna().sum())
                valid = parsed.dropna()
                if unparseable > 0:
                    checks.append(check(
                        "scientific.time.order", "scientific", False,
                        f"{unparseable} unparseable timestamp(s)",
                        evidence={"time_column": time_column, "unparseable": unparseable}))
                elif len(valid) > 1:
                    diffs = valid.diff().dropna()
                    increasing = bool(diffs.ge(pd.Timedelta(0)).all())
                    decreasing = bool(diffs.le(pd.Timedelta(0)).all())
                    duplicate_times = int(valid.duplicated().sum())
                    if increasing or decreasing:
                        status, message = "pass", (
                            f"time is monotonic {'increasing' if increasing else 'decreasing'}")
                    else:
                        status, message = "warn", "time is not monotonic (unsorted or irregular)"
                    checks.append(Check(
                        "scientific.time.order", "scientific", status, message,
                        {"time_column": time_column,
                         "monotonic_increasing": increasing,
                         "monotonic_decreasing": decreasing,
                         "duplicate_timestamps": duplicate_times,
                         "tz": str(getattr(valid.dt, "tz", None))}))
            except Exception as exc:
                checks.append(check(
                    "scientific.time.order", "scientific", None,
                    f"could not inspect time column: {type(exc).__name__}: {exc}",
                    evidence={"time_column": time_column}))

    checks += _unit_checks(columns, units, require_units)
    return checks


def _unit_checks(columns, units, require_units) -> list[Check]:
    if units is None:
        if not require_units:
            return []
        return [check(
            "scientific.units", "scientific", None,
            "no units supplied; dimensional correctness cannot be assessed",
            evidence={"required": True})]
    missing = [str(c) for c in columns if str(c) not in units]
    declared = {str(k): str(v) for k, v in units.items()}
    return [check(
        "scientific.units", "scientific", not missing,
        f"no unit declared for: {', '.join(missing)}" if missing
        else f"units declared for all {len(columns)} column(s)",
        warn=bool(missing),
        evidence={"units": declared, "missing": missing},
    )]


def inspect_array(
    values,
    *,
    name: str = "values",
    units: str | None = None,
    require_units: bool = False,
    expected_range: tuple[float, float] | None = None,
    max_missing: float = 0.2,
) -> list[Check]:
    """Audit a numeric array (finiteness, missingness, range, constancy)."""
    checks: list[Check] = []
    try:
        arr = np.asarray(values)
        if arr.dtype == object:
            arr = arr.astype(float)
        arr = arr.astype(float, copy=False)
    except Exception as exc:
        return [check(
            "scientific.array.numeric", "scientific", False,
            f"{name} is not numeric: {type(exc).__name__}: {exc}",
            evidence={"name": name})]

    stats = _finite_stats(arr)
    checks.append(Check(
        "scientific.array.finite", "scientific",
        "fail" if stats["n_finite"] < stats["n_total"] and np.isinf(arr).any() else "pass",
        f"infinite values present" if np.isinf(arr).any()
        else f"{stats['n_finite']}/{stats['n_total']} values are finite",
        stats,
    ))
    if stats["n_finite"] == 0:
        status, message = "fail", "all values are missing or non-finite"
    elif stats["finite_fraction"] < 1 - max_missing:
        status, message = "warn", (
            f"{1 - stats['finite_fraction']:.1%} of values are missing/non-finite")
    else:
        status, message = "pass", (
            f"{1 - stats['finite_fraction']:.1%} missing/non-finite values")
    checks.append(Check("scientific.array.missing", "scientific", status, message,
                        {"finite_fraction": round(stats["finite_fraction"], 4),
                         "max_missing": max_missing}))
    constant = stats["n_finite"] > 1 and stats["min"] == stats["max"]
    checks.append(Check(
        "scientific.array.constant", "scientific",
        "warn" if constant else "pass",
        f"{name} is constant ({stats['min']}); it cannot encode variation" if constant
        else f"{name} varies over [{stats['min']}, {stats['max']}]",
        {"min": stats["min"], "max": stats["max"]},
    ))
    if expected_range is not None:
        low, high = float(expected_range[0]), float(expected_range[1])
        outside = bool(stats["min"] is not None and (stats["min"] < low or stats["max"] > high))
        checks.append(Check(
            "scientific.array.range", "scientific",
            "warn" if outside else "pass",
            f"values fall outside the declared range [{low}, {high}]" if outside
            else f"values stay inside the declared range [{low}, {high}]",
            {"expected": [low, high], "actual": [stats["min"], stats["max"]]},
        ))
    if units is not None:
        checks.append(check(
            "scientific.units", "scientific", bool(str(units).strip()),
            f"unit declared: {units}", evidence={"units": units}))
    elif require_units:
        checks.append(check(
            "scientific.units", "scientific", None,
            "no unit supplied; dimensional correctness cannot be assessed",
            evidence={"required": True}))
    return checks


def _crs_text(crs) -> str | None:
    if crs is None:
        return None
    try:
        return str(crs.to_string())
    except Exception:
        return str(crs)


def _crs_equal(left, right) -> bool | None:
    if left is None or right is None:
        return None
    try:
        import pyproj

        return bool(pyproj.CRS.from_user_input(left).equals(pyproj.CRS.from_user_input(right)))
    except Exception:
        left_text, right_text = (_crs_text(left) or "").upper(), (_crs_text(right) or "").upper()
        if not left_text or not right_text:
            return None
        return left_text == right_text


def _is_geographic(crs) -> bool | None:
    if crs is None:
        return None
    geographic = getattr(crs, "is_geographic", None)
    if isinstance(geographic, bool):
        return geographic
    text = (_crs_text(crs) or "").upper()
    if any(token in text for token in ("EPSG:4326", "EPSG:4490", "LONG/LAT", "LON/LAT",
                                       "WGS 84", "WGS84", "CGCS2000")):
        return True
    if text.startswith("EPSG:"):
        return False
    return None


def inspect_geo(
    frame,
    *,
    name: str = "layer",
    expected_crs=None,
    official: bool | None = None,
    publisher: str | None = None,
    license: str | None = None,
    scale: str | None = None,
    require_provenance: bool = False,
    uses_planar_metrics: bool = False,
) -> list[Check]:
    """Audit a vector layer: CRS, geometry validity, extent and provenance."""
    checks: list[Check] = []
    geometry = getattr(frame, "geometry", None)
    checks.append(check(
        "scientific.geo.geometry", "scientific", geometry is not None,
        f"{name} has no geometry column" if geometry is None else "geometry column present",
        evidence={"name": name},
    ))
    if geometry is None:
        return checks

    crs = getattr(frame, "crs", None)
    crs_text = _crs_text(crs)
    checks.append(check(
        "scientific.geo.crs", "scientific", crs is not None,
        f"CRS is {crs_text}" if crs_text else "CRS is undefined",
        evidence={"crs": crs_text, "expected": _crs_text(expected_crs)},
    ))
    if expected_crs is not None:
        equal = _crs_equal(crs, expected_crs)
        checks.append(Check(
            "scientific.geo.crs_matches", "scientific",
            "pass" if equal else ("not_run" if equal is None else "fail"),
            "CRS matches the declared expectation" if equal
            else ("CRS comparison unavailable" if equal is None
                  else f"CRS {crs_text} does not match {_crs_text(expected_crs)}"),
            {"actual": crs_text, "expected": _crs_text(expected_crs)},
        ))

    try:
        valid = geometry.is_valid
        invalid = int((~valid).sum())
        empty = int(geometry.is_empty.sum())
    except Exception:
        invalid = empty = -1
    if invalid >= 0:
        checks.append(Check(
            "scientific.geo.geometry_valid", "scientific",
            "warn" if invalid else "pass",
            f"{invalid} invalid geometry object(s); repair before overlay" if invalid
            else "all geometries are valid",
            {"invalid": invalid, "empty": empty},
        ))
        checks.append(Check(
            "scientific.geo.geometry_empty", "scientific",
            "warn" if empty else "pass",
            f"{empty} empty geometry object(s)" if empty else "no empty geometries",
            {"empty": empty},
        ))

    geographic = _is_geographic(crs)
    if geographic is True:
        try:
            bounds = frame.total_bounds
            lon_ok = -180.0 <= float(bounds[0]) and float(bounds[2]) <= 180.0
            lat_ok = -90.0 <= float(bounds[1]) and float(bounds[3]) <= 90.0
            checks.append(check(
                "scientific.geo.lonlat_range", "scientific", lon_ok and lat_ok,
                f"extent is {tuple(round(float(b), 4) for b in bounds)}; "
                + ("within lon/lat limits" if lon_ok and lat_ok else "outside lon/lat limits"),
                evidence={"bounds": [round(float(b), 4) for b in bounds]}))
        except Exception as exc:
            checks.append(check(
                "scientific.geo.lonlat_range", "scientific", None,
                f"could not read bounds: {type(exc).__name__}: {exc}"))
        if uses_planar_metrics:
            checks.append(check(
                "scientific.geo.planar_metrics", "scientific", False,
                "area/distance computed on a geographic CRS is invalid; project first",
                evidence={"crs": crs_text}))
    elif geographic is False:
        checks.append(check(
            "scientific.geo.lonlat_range", "scientific", None,
            "CRS is projected; lon/lat range check not applicable",
            evidence={"crs": crs_text}))

    if official is False:
        checks.append(check(
            "scientific.geo.boundary_provenance", "scientific", False,
            "boundary is not official; it must be labelled as illustrative",
            warn=True,
            evidence={"official": False, "publisher": publisher, "license": license,
                      "scale": scale}))
    elif official is True:
        unknown = [label for label, value in
                   (("publisher", publisher), ("license", license), ("scale", scale))
                   if not value]
        checks.append(Check(
            "scientific.geo.boundary_provenance", "scientific",
            "warn" if unknown else "pass",
            f"official boundary missing provenance: {', '.join(unknown)}" if unknown
            else "official boundary provenance recorded",
            {"official": True, "publisher": publisher, "license": license, "scale": scale},
        ))
    elif require_provenance:
        checks.append(check(
            "scientific.geo.boundary_provenance", "scientific", None,
            "boundary provenance is unknown; official status cannot be verified",
            evidence={"official": None}))

    return checks


def _raster_parts(data, crs, transform, nodata, values):
    rio = getattr(data, "rio", None)
    if crs is None and rio is not None:
        try:
            crs = rio.crs
        except Exception:
            pass
    if transform is None and rio is not None:
        try:
            transform = rio.transform()
        except Exception:
            pass
    if nodata is None and rio is not None:
        try:
            nodata = rio.nodata
        except Exception:
            pass
    if values is None:
        values = getattr(data, "values", data)
    return crs, transform, nodata, values


def inspect_raster(
    data,
    *,
    name: str = "raster",
    crs=None,
    transform=None,
    nodata=None,
    values=None,
    expected_resolution: tuple[float, float] | None = None,
) -> list[Check]:
    """Audit a raster: CRS, nodata, resolution, orientation and missingness."""
    crs, transform, nodata, values = _raster_parts(data, crs, transform, nodata, values)
    checks: list[Check] = []
    crs_text = _crs_text(crs)
    checks.append(check(
        "scientific.raster.crs", "scientific", crs is not None,
        f"CRS is {crs_text}" if crs_text else "CRS is undefined",
        evidence={"crs": crs_text, "name": name},
    ))
    checks.append(Check(
        "scientific.raster.nodata", "scientific",
        "pass" if nodata is not None else "warn",
        f"NoData is {nodata}" if nodata is not None else "NoData is not declared",
        {"nodata": nodata},
    ))

    try:
        arr = np.asarray(values, dtype=float).squeeze()
    except Exception as exc:
        checks.append(check(
            "scientific.raster.values", "scientific", False,
            f"raster values are not numeric: {type(exc).__name__}: {exc}"))
        return checks

    if nodata is not None and np.isfinite(nodata):
        valid = arr != nodata
    else:
        valid = np.ones(arr.shape, dtype=bool)
    valid &= np.isfinite(arr)
    total = int(arr.size)
    valid_count = int(valid.sum())
    checks.append(check(
        "scientific.raster.values", "scientific", valid_count > 0,
        "raster has no valid cells" if valid_count == 0
        else f"{valid_count}/{total} cells are valid",
        evidence={"valid_cells": valid_count, "total_cells": total,
                  "missing_fraction": round(1 - valid_count / total, 4) if total else None},
    ))
    if valid_count:
        missing_fraction = 1 - valid_count / total
        checks.append(Check(
            "scientific.raster.missing", "scientific",
            "warn" if missing_fraction > 0.2 else "pass",
            f"{missing_fraction:.1%} of cells are NoData/non-finite",
            {"missing_fraction": round(missing_fraction, 4),
             "min": float(arr[valid].min()), "max": float(arr[valid].max())},
        ))

    if transform is not None:
        try:
            res_x = abs(float(transform.a))
            res_y = abs(float(transform.e))
            positive = res_x > 0 and res_y > 0
            checks.append(check(
                "scientific.raster.resolution", "scientific", positive,
                f"pixel size is {res_x:g} x {res_y:g} (CRS units)",
                evidence={"res_x": res_x, "res_y": res_y,
                          "expected": list(expected_resolution) if expected_resolution else None}))
            if expected_resolution is not None:
                ex, ey = float(expected_resolution[0]), float(expected_resolution[1])
                close = (abs(res_x - ex) / ex <= 0.01 if ex else False) and \
                        (abs(res_y - ey) / ey <= 0.01 if ey else False)
                checks.append(check(
                    "scientific.raster.resolution_matches", "scientific", close,
                    f"resolution {res_x:g}x{res_y:g} vs expected {ex:g}x{ey:g}",
                    warn=True,
                    evidence={"actual": [res_x, res_y], "expected": [ex, ey]}))
            north_up = float(transform.e) < 0 and abs(float(transform.b)) < 1e-9
            checks.append(check(
                "scientific.raster.orientation", "scientific", north_up,
                "north-up raster orientation" if north_up
                else "raster is not north-up; row order may be inverted",
                warn=True,
                evidence={"e": float(transform.e), "b": float(transform.b)}))
        except Exception as exc:
            checks.append(check(
                "scientific.raster.resolution", "scientific", None,
                f"could not read the transform: {type(exc).__name__}: {exc}"))
    else:
        checks.append(check(
            "scientific.raster.resolution", "scientific", None,
            "no affine transform; resolution and orientation cannot be verified"))
    return checks


def _raster_bounds(data, transform):
    rio = getattr(data, "rio", None)
    if rio is not None:
        try:
            return tuple(float(v) for v in rio.bounds())
        except Exception:
            pass
    try:
        arr = np.asarray(getattr(data, "values", data))
        ny, nx = arr.shape[-2:]
        if transform is not None:
            left, top = float(transform.c), float(transform.f)
            right = left + nx * float(transform.a)
            bottom = top + ny * float(transform.e)
            return (min(left, right), min(top, bottom), max(left, right), max(top, bottom))
    except Exception:
        pass
    return None


def inspect_alignment(vector, raster, *, name: str = "alignment") -> list[Check]:
    """Check that a vector layer and a raster share a CRS and overlap."""
    checks: list[Check] = []
    vector_crs = getattr(vector, "crs", None)
    raster_crs = getattr(raster, "rio", None)
    if raster_crs is not None:
        try:
            raster_crs = raster_crs.crs
        except Exception:
            raster_crs = None
    equal = _crs_equal(vector_crs, raster_crs)
    checks.append(Check(
        "scientific.geo.alignment_crs", "scientific",
        "pass" if equal else ("not_run" if equal is None else "fail"),
        "vector and raster share a CRS" if equal
        else ("CRS comparison unavailable" if equal is None
              else f"CRS mismatch: vector {_crs_text(vector_crs)} vs raster {_crs_text(raster_crs)}"),
        {"vector_crs": _crs_text(vector_crs), "raster_crs": _crs_text(raster_crs)},
    ))
    if equal:
        try:
            vb = tuple(float(v) for v in vector.total_bounds)
            rb = _raster_bounds(raster, None)
            if rb is None:
                checks.append(check(
                    "scientific.geo.alignment_extent", "scientific", None,
                    "raster bounds unavailable"))
            else:
                overlap_x = max(0.0, min(vb[2], rb[2]) - max(vb[0], rb[0]))
                overlap_y = max(0.0, min(vb[3], rb[3]) - max(vb[1], rb[1]))
                overlap = overlap_x * overlap_y
                vector_area = max((vb[2] - vb[0]) * (vb[3] - vb[1]), 1e-12)
                fraction = overlap / vector_area
                status = "pass" if fraction > 0.99 else ("warn" if fraction > 0 else "fail")
                checks.append(Check(
                    "scientific.geo.alignment_extent", "scientific", status,
                    f"{fraction:.1%} of the vector extent lies inside the raster",
                    {"vector_bounds": [round(v, 4) for v in vb],
                     "raster_bounds": [round(v, 4) for v in rb],
                     "overlap_fraction": round(float(fraction), 4)},
                ))
        except Exception as exc:
            checks.append(check(
                "scientific.geo.alignment_extent", "scientific", None,
                f"could not compare extents: {type(exc).__name__}: {exc}"))
    return checks


def inspect_grid_alignment(
    transform_a,
    shape_a: tuple[int, int],
    transform_b,
    shape_b: tuple[int, int],
    *,
    tolerance_px: float = 0.5,
) -> list[Check]:
    """Check that two rasters share a pixel grid (origin, resolution, shape)."""
    try:
        dx = abs(float(transform_a.c) - float(transform_b.c)) / abs(float(transform_a.a))
        dy = abs(float(transform_a.f) - float(transform_b.f)) / abs(float(transform_a.e))
        res_ratio_x = abs(float(transform_a.a)) / abs(float(transform_b.a))
        res_ratio_y = abs(float(transform_a.e)) / abs(float(transform_b.e))
    except Exception as exc:
        return [check(
            "scientific.raster.grid", "scientific", None,
            f"could not compare grids: {type(exc).__name__}: {exc}")]
    aligned = (dx <= tolerance_px and dy <= tolerance_px
               and abs(res_ratio_x - 1) <= 0.01 and abs(res_ratio_y - 1) <= 0.01)
    checks = [check(
        "scientific.raster.grid", "scientific", aligned,
        "rasters share a pixel grid" if aligned
        else "raster grids differ; resample or align before combining",
        warn=True,
        evidence={"origin_offset_px": [round(dx, 3), round(dy, 3)],
                  "resolution_ratio": [round(res_ratio_x, 4), round(res_ratio_y, 4)],
                  "shapes": [list(shape_a), list(shape_b)]},
    )]
    checks.append(check(
        "scientific.raster.shape_match", "scientific", tuple(shape_a) == tuple(shape_b),
        "raster shapes match" if tuple(shape_a) == tuple(shape_b)
        else f"raster shapes differ: {shape_a} vs {shape_b}",
        warn=True, evidence={"shape_a": list(shape_a), "shape_b": list(shape_b)}))
    return checks


def audit_statistics(
    *,
    n: int | None = None,
    p_value: float | None = None,
    effect_size: float | None = None,
    effect_measure: str | None = None,
    ci: tuple[float, float] | None = None,
    design: str | None = None,
    claim: str | None = None,
    comparisons: int | None = None,
    correction: bool | None = None,
    interpolation: str | None = None,
    log_scale: bool | None = None,
    data_min: float | None = None,
    norm_range: tuple[float, float] | None = None,
    data_range: tuple[float, float] | None = None,
    min_n: int = 30,
) -> list[Check]:
    """Apply statistical-integrity rules to explicitly supplied facts.

    Only facts that are supplied produce checks. A caller that omits ``n``
    gets no sample-size verdict; it does not get a pass.
    """
    checks: list[Check] = []

    if n is not None:
        if n < 5:
            checks.append(check(
                "scientific.stats.sample_size", "scientific", False,
                f"n={n} is too small for any inferential claim",
                evidence={"n": n, "min_n": min_n}))
        elif n < min_n:
            checks.append(check(
                "scientific.stats.sample_size", "scientific", False,
                f"n={n} is below the {min_n}-sample warning threshold",
                warn=True, evidence={"n": n, "min_n": min_n}))
        else:
            checks.append(check(
                "scientific.stats.sample_size", "scientific", True,
                f"n={n} meets the {min_n}-sample threshold",
                evidence={"n": n, "min_n": min_n}))

    if p_value is not None:
        valid_p = 0.0 <= float(p_value) <= 1.0
        checks.append(check(
            "scientific.stats.p_value", "scientific", valid_p,
            f"p={p_value:g}" if valid_p else f"p={p_value} is outside [0, 1]",
            evidence={"p_value": p_value}))
        if valid_p and float(p_value) < 0.05 and effect_size is None:
            checks.append(check(
                "scientific.stats.effect_size", "scientific", False,
                "a significant p-value is reported without an effect size",
                warn=True,
                evidence={"p_value": p_value}))
    if effect_size is not None:
        measure = (effect_measure or "unspecified").lower()
        thresholds = {"r": 0.1, "d": 0.2, "eta2": 0.01, "r2": 0.01}
        small = thresholds.get(measure)
        tiny = small is not None and abs(float(effect_size)) < small
        checks.append(Check(
            "scientific.stats.effect_size", "scientific",
            "warn" if tiny else "pass",
            f"effect size {measure}={effect_size:g} is small despite possible significance"
            if tiny else f"effect size {measure}={effect_size:g}",
            {"effect_size": effect_size, "measure": measure},
        ))

    if ci is not None:
        low, high = float(ci[0]), float(ci[1])
        ordered = low < high
        checks.append(check(
            "scientific.stats.ci", "scientific", ordered,
            f"95% CI [{low:g}, {high:g}]" if ordered
            else f"confidence interval is inverted: [{low:g}, {high:g}]",
            evidence={"ci": [low, high]}))

    if design is not None and claim is not None:
        observational = str(design).lower() in ("observational", "cross-sectional",
                                                "correlational", "case-control")
        causal = str(claim).lower() in ("causal", "causes", "effect of", "impact of")
        checks.append(check(
            "scientific.stats.causal_claim", "scientific", not (observational and causal),
            "causal claim from an observational design" if observational and causal
            else f"claim ({claim}) is compatible with design ({design})",
            evidence={"design": design, "claim": claim}))

    if comparisons is not None and int(comparisons) > 1 and correction is not True:
        checks.append(check(
            "scientific.stats.multiple_comparisons", "scientific", False,
            f"{comparisons} comparisons without a stated multiple-comparison correction",
            warn=True,
            evidence={"comparisons": int(comparisons), "correction": correction}))

    if interpolation is not None:
        method = str(interpolation).lower()
        known = {"none", "nearest", "linear", "bilinear", "bicubic", "cubic",
                 "spline", "kriging", "idw", "natural_neighbor"}
        checks.append(check(
            "scientific.stats.interpolation", "scientific", method in known,
            f"interpolation method {interpolation!r} is not recognised" if method not in known
            else f"interpolation method {interpolation!r} is recognised",
            warn=True, evidence={"method": interpolation}))

    if log_scale is not None:
        applicable = not (log_scale and data_min is not None and float(data_min) <= 0)
        checks.append(check(
            "scientific.stats.log_scale", "scientific", applicable,
            "log scale used with non-positive data" if not applicable
            else ("log scale is applicable" if log_scale else "linear scale"),
            evidence={"log_scale": bool(log_scale), "data_min": data_min}))

    if norm_range is not None and data_range is not None:
        low, high = float(norm_range[0]), float(norm_range[1])
        clipped = float(data_range[0]) < low or float(data_range[1]) > high
        checks.append(check(
            "scientific.stats.color_range", "scientific", not clipped,
            "data outside the colour-scale range are clipped" if clipped
            else "colour-scale range covers the data",
            warn=True,
            evidence={"norm_range": [low, high], "data_range": list(data_range)}))
    return checks
