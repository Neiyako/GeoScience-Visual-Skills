"""Climate workflows: CF metadata, anomalies, trends, Hovmöller, levels."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("xarray")

from gsvi.climate import (
    ClimateCube,
    anomaly,
    describe_cube,
    hovmoller_data,
    linear_trend,
    monthly_climatology,
    open_climate,
    pressure_level,
    seasonal_cycle,
    select_time,
    spatial_mean,
)


def _cube(trend: float = 0.03, seed: int = 7):
    import pandas as pd
    import xarray as xr

    rng = np.random.default_rng(seed)
    time = pd.date_range("1981-01-01", "2020-12-01", freq="MS")
    lat = np.linspace(-40, 40, 9)
    lon = np.linspace(100, 120, 7)
    years = (time.year + (time.dayofyear - 1) / 365.25).to_numpy(dtype=float)
    months = time.month.to_numpy(dtype=float)
    seasonal = 5 * np.sin(2 * np.pi * (months - 1) / 12)
    base = 280 + trend * (years - 2000) + seasonal
    field = (
        base[:, None, None]
        + 0.5 * np.sin(np.deg2rad(lat))[None, :, None]
    ) + rng.normal(0, 0.05, size=(time.size, lat.size, lon.size))
    data = xr.DataArray(
        field, dims=("time", "lat", "lon"),
        coords={"time": time, "lat": lat, "lon": lon},
        name="t2m",
        attrs={"units": "K", "standard_name": "air_temperature",
               "long_name": "2 m temperature"},
    )
    return ClimateCube(dataset=xr.Dataset({"t2m": data}), variable="t2m")


def test_describe_cube_reads_cf_metadata_and_coordinates():
    info = describe_cube(_cube())
    assert info["variable"] == "t2m"
    assert info["dims"]["time"] == 480
    assert info["attrs"]["units"] == "K"
    assert info["time"]["count"] == 480
    assert info["time"]["irregular"] is False
    assert info["latitude"]["ascending"] is True
    assert info["longitude"]["min"] == 100
    assert info["missing_fraction"] == 0.0
    assert [issue for issue in info["issues"] if issue["severity"] == "fail"] == []


def test_missing_units_are_a_failure():
    cube = _cube()
    cube.data.attrs.pop("units")
    info = describe_cube(cube)
    codes = {issue["code"]: issue["severity"] for issue in info["issues"]}
    assert codes["units-missing"] == "fail"


def test_anomaly_and_monthly_climatology_remove_the_seasonal_cycle():
    cube = _cube(trend=0.0)
    climatology = monthly_climatology(cube, baseline=(1981, 2010))
    assert climatology.sizes["month"] == 12
    assert climatology.sizes["lat"] == 9
    assert climatology.attrs["baseline"] == "1981-2010"

    anomaly_cube = anomaly(cube, baseline=(1981, 2010))
    baseline = anomaly_cube.data.sel(time=slice("1981-01-01", "2010-12-31"))
    assert abs(float(baseline.mean())) < 1e-8
    assert anomaly_cube.data.attrs["baseline"] == "1981-2010"
    assert "anomaly" in anomaly_cube.data.attrs["long_name"]

    cycle = seasonal_cycle(cube)
    assert cycle.sizes["month"] == 12


def test_linear_trend_recovers_the_imposed_slope():
    cube = _cube(trend=0.04)
    trend = linear_trend(cube)
    slope = trend["slope"]
    assert set(slope.dims) == {"lat", "lon"}
    assert float(slope.mean()) == pytest.approx(0.04, abs=0.01)
    p_value = trend["p_value"]
    assert float(p_value.max()) < 0.05
    assert trend["n_time"] == 480


def test_hovmoller_reduces_longitude():
    result = hovmoller_data(_cube())
    assert result["values"].shape == (480, 9)
    assert result["reduced_dims"] == ["lon"]
    assert result["time_dim"] == "time"
    assert result["space_dim"] == "lat"


def test_pressure_level_selection_and_bounds():
    import xarray as xr

    base = _cube().data
    levels = xr.DataArray([1000.0, 850.0, 500.0], dims="level",
                          coords={"level": [1000.0, 850.0, 500.0]},
                          attrs={"units": "hPa"})
    field = base.expand_dims(level=levels)
    cube = ClimateCube(dataset=xr.Dataset({"t2m": field}), variable="t2m")
    selected = pressure_level(cube, 850)
    assert "level" not in selected.data.dims
    assert selected.data.sizes["time"] == 480
    with pytest.raises(ValueError):
        pressure_level(cube, 200)


def test_spatial_mean_and_time_subset():
    cube = _cube()
    mean = spatial_mean(cube)
    assert mean.dims == ("time",)
    assert mean.name == "t2m_spatial_mean"
    subset = select_time(cube, start="2000-01-01", end="2000-12-31")
    assert subset.data.sizes["time"] == 12


def test_open_climate_reads_netcdf_and_requires_variable_for_multiple(tmp_path):
    xr = pytest.importorskip("xarray")

    cube = _cube()
    path = tmp_path / "climate.nc"
    cube.dataset.to_netcdf(path)
    loaded = open_climate(path, variable="t2m")
    assert loaded.variable == "t2m"
    assert loaded.data.sizes["time"] == 480

    second = cube.dataset.rename({"t2m": "precip"})
    multi = xr.merge([cube.dataset, second])
    multi_path = tmp_path / "multi.nc"
    multi.to_netcdf(multi_path)
    with pytest.raises(ValueError):
        open_climate(multi_path)
    with pytest.raises(FileNotFoundError):
        open_climate(tmp_path / "missing.nc")
