"""Climate and ERA5 workflows on xarray, following CF Conventions.

The module does not guess physical meaning from a variable name. It reads the
CF attributes that are present, records what is missing, and refuses to invent
units or vertical coordinates. Functions operate on an existing xarray
Dataset/DataArray; downloading is out of scope.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import numpy as np

__all__ = [
    "ClimateCube",
    "open_climate",
    "describe_cube",
    "select_time",
    "monthly_climatology",
    "seasonal_cycle",
    "anomaly",
    "linear_trend",
    "hovmoller_data",
    "pressure_level",
    "spatial_mean",
]

_TIME_NAMES = ("time", "valid_time", "date")
_LAT_NAMES = ("lat", "latitude", "y")
_LON_NAMES = ("lon", "longitude", "x")
_LEVEL_NAMES = ("level", "pressure_level", "plev", "isobaricInhPa")


def _require_xarray():
    try:
        import xarray as xr
    except ImportError as exc:
        raise RuntimeError("climate workflows require the optional package 'xarray'") from exc
    return xr


@dataclass
class ClimateCube:
    dataset: Any
    variable: str
    path: str | None = None

    @property
    def data(self):
        return self.dataset[self.variable]

    def copy(self, dataset=None) -> ClimateCube:
        return ClimateCube(dataset=dataset if dataset is not None else self.dataset.copy(),
                           variable=self.variable, path=self.path)


def _pick(names: Sequence[str], coords: Sequence[str]) -> str | None:
    for name in names:
        if name in coords:
            return name
    return None


def open_climate(
    path: str | Path,
    *,
    variable: str | None = None,
    engine: str | None = None,
) -> ClimateCube:
    """Open a NetCDF/GRIB/Zarr dataset and select one data variable."""
    xr = _require_xarray()
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    if engine is None:
        suffix = path.suffix.lower()
        if suffix in (".grib", ".grib2", ".grb"):
            engine = "cfgrib"
        elif suffix == ".zarr":
            engine = "zarr"
    try:
        dataset = xr.open_dataset(path, engine=engine)
    except ImportError as exc:
        raise RuntimeError(
            f"opening {path.name} needs an optional xarray engine: {exc}") from exc
    if variable:
        if variable not in dataset.data_vars:
            raise KeyError(
                f"variable {variable!r} not found; available: "
                f"{', '.join(map(str, dataset.data_vars))}")
    else:
        data_vars = list(dataset.data_vars)
        if len(data_vars) != 1:
            raise ValueError(
                f"{path.name} has {len(data_vars)} data variables; pass variable= "
                f"one of: {', '.join(map(str, data_vars))}")
        variable = str(data_vars[0])
    return ClimateCube(dataset=dataset, variable=variable, path=str(path))


def _variable_attrs(data) -> dict[str, Any]:
    attrs = dict(getattr(data, "attrs", {}) or {})
    return {
        "units": attrs.get("units"),
        "standard_name": attrs.get("standard_name"),
        "long_name": attrs.get("long_name"),
        "cell_methods": attrs.get("cell_methods"),
        "_FillValue": attrs.get("_FillValue"),
    }


def describe_cube(
    cube: ClimateCube,
    *,
    time_dim: str | None = None,
    lat_name: str | None = None,
    lon_name: str | None = None,
    level_name: str | None = None,
) -> dict[str, Any]:
    """Describe dimensions, coordinates, CF attributes and data issues."""
    data = cube.data
    coords = list(data.coords)
    time_dim = time_dim or _pick(_TIME_NAMES, coords)
    lat_name = lat_name or _pick(_LAT_NAMES, coords)
    lon_name = lon_name or _pick(_LON_NAMES, coords)
    level_name = level_name or _pick(_LEVEL_NAMES, coords)
    attrs = _variable_attrs(data)
    issues: list[dict[str, str]] = []

    if attrs["units"] is None:
        issues.append({"code": "units-missing", "severity": "fail",
                       "message": "variable has no CF units attribute"})
    if attrs["standard_name"] is None:
        issues.append({"code": "standard-name-missing", "severity": "warn",
                       "message": "variable has no CF standard_name"})
    if attrs["_FillValue"] is None and float(np.isnan(data.values).mean()) > 0:
        issues.append({"code": "fill-value-missing", "severity": "warn",
                       "message": "missing values exist but _FillValue is not declared"})

    time_info = None
    if time_dim is None:
        issues.append({"code": "time-missing", "severity": "warn",
                       "message": "no time coordinate found"})
    else:
        values = np.asarray(data[time_dim].values)
        try:
            import pandas as pd

            stamps = pd.to_datetime(values)
            steps = np.diff(stamps.values).astype("timedelta64[s]").astype(float)
            positive = steps[steps > 0]
            median_days = float(np.median(positive) / 86400) if positive.size else None
            irregular = bool(
                positive.size and np.max(positive) / np.min(positive) > 1.5)
            time_info = {
                "dimension": time_dim,
                "start": str(stamps[0]),
                "end": str(stamps[-1]),
                "count": int(stamps.size),
                "median_step_days": median_days,
                "irregular": irregular,
            }
            if irregular:
                issues.append({"code": "time-irregular", "severity": "warn",
                               "message": "time steps are irregular; state the aggregation"})
        except Exception as exc:
            issues.append({"code": "time-unparseable", "severity": "fail",
                           "message": f"time coordinate cannot be parsed: {exc}"})

    lat_info = lon_info = None
    if lat_name:
        values = np.asarray(data[lat_name].values, dtype=float)
        lat_info = {"name": lat_name, "min": float(values.min()),
                    "max": float(values.max()),
                    "ascending": bool(values[0] <= values[-1]),
                    "count": int(values.size)}
        if lat_info["min"] < -90 or lat_info["max"] > 90:
            issues.append({"code": "latitude-range", "severity": "fail",
                           "message": "latitude coordinate is outside [-90, 90]"})
    else:
        issues.append({"code": "latitude-missing", "severity": "warn",
                       "message": "no latitude coordinate found"})
    if lon_name:
        values = np.asarray(data[lon_name].values, dtype=float)
        lon_info = {"name": lon_name, "min": float(values.min()),
                    "max": float(values.max()), "count": int(values.size)}
        if lon_info["min"] < -180 or lon_info["max"] > 360:
            issues.append({"code": "longitude-range", "severity": "fail",
                           "message": "longitude coordinate is outside [-180, 360]"})
    else:
        issues.append({"code": "longitude-missing", "severity": "warn",
                       "message": "no longitude coordinate found"})

    level_info = None
    if level_name:
        values = np.asarray(data[level_name].values, dtype=float)
        level_info = {
            "name": level_name, "count": int(values.size),
            "min": float(values.min()), "max": float(values.max()),
            "units": (data[level_name].attrs or {}).get("units"),
            "descending": bool(values[0] >= values[-1]),
        }

    values = np.asarray(data.values, dtype=float)
    finite = np.isfinite(values)
    missing_fraction = float(1 - finite.mean()) if values.size else 1.0
    if missing_fraction > 0.2:
        issues.append({"code": "missing-values", "severity": "warn",
                       "message": f"{missing_fraction:.1%} of values are missing"})

    return {
        "variable": cube.variable,
        "dims": {str(dim): int(size) for dim, size in data.sizes.items()},
        "attrs": attrs,
        "time": time_info,
        "latitude": lat_info,
        "longitude": lon_info,
        "level": level_info,
        "missing_fraction": missing_fraction,
        "issues": issues,
    }


def select_time(cube: ClimateCube, *, start: str | None = None,
                end: str | None = None) -> ClimateCube:
    data = cube.data
    time_dim = _pick(_TIME_NAMES, list(data.coords))
    if time_dim is None:
        raise ValueError("dataset has no time coordinate")
    subset = data
    if start is not None or end is not None:
        subset = data.sel({time_dim: slice(start, end)})
    return cube.copy(subset.to_dataset(name=cube.variable))


def _with_data(cube: ClimateCube, data) -> ClimateCube:
    return cube.copy(data.to_dataset(name=cube.variable))


def monthly_climatology(cube: ClimateCube, *, baseline: tuple[int, int] = (1991, 2020)):
    data = cube.data
    time_dim = _pick(_TIME_NAMES, list(data.coords))
    if time_dim is None:
        raise ValueError("monthly climatology needs a time coordinate")
    start, end = baseline
    subset = data.sel({time_dim: slice(f"{start}-01-01", f"{end}-12-31")})
    climatology = subset.groupby(f"{time_dim}.month").mean(time_dim)
    climatology.name = f"{cube.variable}_climatology"
    climatology.attrs.update({"baseline": f"{start}-{end}",
                              "units": data.attrs.get("units")})
    return climatology


def seasonal_cycle(cube: ClimateCube) -> Any:
    data = cube.data
    time_dim = _pick(_TIME_NAMES, list(data.coords))
    if time_dim is None:
        raise ValueError("seasonal cycle needs a time coordinate")
    cycle = data.groupby(f"{time_dim}.month").mean(time_dim)
    cycle.name = f"{cube.variable}_seasonal_cycle"
    return cycle


def anomaly(cube: ClimateCube, *, baseline: tuple[int, int] = (1991, 2020),
            group: str = "month") -> ClimateCube:
    data = cube.data
    time_dim = _pick(_TIME_NAMES, list(data.coords))
    if time_dim is None:
        raise ValueError("anomaly needs a time coordinate")
    start, end = baseline
    subset = data.sel({time_dim: slice(f"{start}-01-01", f"{end}-12-31")})
    if group == "month":
        climatology = subset.groupby(f"{time_dim}.month").mean(time_dim)
        anomalies = data.groupby(f"{time_dim}.month") - climatology
    else:
        climatology = subset.mean(time_dim)
        anomalies = data - climatology
    anomalies.name = f"{cube.variable}_anomaly"
    anomalies.attrs.update({
        "units": data.attrs.get("units"),
        "baseline": f"{start}-{end}",
        "long_name": f"{data.attrs.get('long_name', cube.variable)} anomaly",
    })
    return _with_data(cube, anomalies)


def linear_trend(cube: ClimateCube, *, dim: str | None = None,
                 per_year: bool = True) -> dict[str, Any]:
    """Least-squares linear trend with a two-sided p-value at every grid cell."""
    xr = _require_xarray()
    from scipy.stats import linregress

    data = cube.data
    dim = dim or _pick(_TIME_NAMES, list(data.coords))
    if dim is None:
        raise ValueError("trend needs a time coordinate")
    coordinate = data[dim]
    if np.issubdtype(coordinate.dtype, np.datetime64):
        years = (coordinate.dt.year
                 + (coordinate.dt.dayofyear - 1) / 365.25)
        x_values = years.values.astype(float)
    else:
        x_values = np.asarray(coordinate.values, dtype=float)

    def _fit(y, x):
        mask = np.isfinite(y)
        if int(mask.sum()) < 3:
            return np.nan, np.nan
        result = linregress(x[mask], y[mask])
        return result.slope, result.pvalue

    slope, p_value = xr.apply_ufunc(
        _fit, data, xr.DataArray(x_values, dims=dim, coords={dim: coordinate}),
        input_core_dims=[[dim], [dim]],
        output_core_dims=[[], []],
        vectorize=True,
        output_dtypes=[float, float],
    )
    if per_year:
        slope.attrs["units"] = f"{data.attrs.get('units', '')} per year".strip()
    slope.name = f"{cube.variable}_trend"
    p_value.name = f"{cube.variable}_trend_p"
    return {
        "slope": slope,
        "p_value": p_value,
        "units": data.attrs.get("units"),
        "per_year": bool(per_year),
        "n_time": int(coordinate.size),
    }


def hovmoller_data(cube: ClimateCube, *, time_dim: str | None = None,
                   space_dim: str | None = None) -> dict[str, Any]:
    """Mean the field over remaining dimensions and return time × space arrays."""
    data = cube.data
    coords = list(data.coords)
    time_dim = time_dim or _pick(_TIME_NAMES, coords)
    space_dim = space_dim or _pick(_LAT_NAMES, coords)
    if time_dim is None or space_dim is None:
        raise ValueError("Hovmöller needs a time and a latitude/space dimension")
    reduce_dims = [dim for dim in data.dims if dim not in (time_dim, space_dim)]
    reduced = data.mean(reduce_dims) if reduce_dims else data
    values = np.asarray(reduced.transpose(time_dim, space_dim).values, dtype=float)
    return {
        "time": np.asarray(reduced[time_dim].values),
        "space": np.asarray(reduced[space_dim].values, dtype=float),
        "values": values,
        "time_dim": time_dim,
        "space_dim": space_dim,
        "reduced_dims": reduce_dims,
    }


def pressure_level(cube: ClimateCube, level: float, *,
                   level_name: str | None = None,
                   method: str = "nearest") -> ClimateCube:
    data = cube.data
    level_name = level_name or _pick(_LEVEL_NAMES, list(data.coords))
    if level_name is None:
        raise ValueError("dataset has no pressure-level coordinate")
    values = np.asarray(data[level_name].values, dtype=float)
    if not (float(values.min()) <= level <= float(values.max())):
        raise ValueError(
            f"level {level} is outside the available range "
            f"[{values.min()}, {values.max()}]")
    selected = data.sel({level_name: level}, method=method)
    return _with_data(cube, selected)


def spatial_mean(cube: ClimateCube, *, lat_name: str | None = None,
                 lon_name: str | None = None) -> Any:
    """Latitude-weighted spatial mean (cosine of latitude)."""
    data = cube.data
    coords = list(data.coords)
    lat_name = lat_name or _pick(_LAT_NAMES, coords)
    lon_name = lon_name or _pick(_LON_NAMES, coords)
    dims = [dim for dim in (lat_name, lon_name) if dim is not None]
    if not dims:
        raise ValueError("spatial mean needs latitude/longitude coordinates")
    if lat_name is not None:
        weights = np.cos(np.deg2rad(data[lat_name]))
        weights.name = "weights"
        mean = data.weighted(weights).mean(dims)
    else:
        mean = data.mean(dims)
    mean.name = f"{cube.variable}_spatial_mean"
    return mean
