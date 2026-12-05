"""Optional loaders for real geospatial data.

The GSVI examples never import this module and never download data. Use it in
real projects after you have obtained authoritative files yourself.

No download helpers are provided on purpose: scientific maps must use the
authoritative source for the jurisdiction and variable, not a convenience API.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np


def read_vector(path: str | Path):
    """Read SHP / GeoJSON / GPKG into a GeoDataFrame."""
    import geopandas as gpd

    return gpd.read_file(path)


def write_vector(frame, path: str | Path, driver: str | None = None, **kwargs):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if driver is None:
        driver = {".geojson": "GeoJSON", ".gpkg": "GPKG", ".shp": "ESRI Shapefile"}.get(
            path.suffix.lower(), "GPKG"
        )
    frame.to_file(path, driver=driver, **kwargs)
    return path


def read_raster(path: str | Path):
    """Read GeoTIFF / raster into an xarray DataArray with CRS."""
    import rioxarray

    return rioxarray.open_rasterio(path)


def read_netcdf(path: str | Path, variable: str | None = None):
    """Read NetCDF into xarray Dataset or one DataArray."""
    import xarray as xr

    ds = xr.open_dataset(path)
    if variable:
        return ds[variable]
    return ds


def read_hgt(path: str | Path):
    """Read a local SRTM .hgt tile without any network access.

    Rows are returned south-to-north, with the tile's lon/lat extent.
    """
    path = Path(path)
    side = 3601
    data = np.fromfile(path, dtype=">i2")
    if data.size != side * side:
        raise ValueError(f"{path}: expected {side * side} samples, got {data.size}")
    elevation = data.reshape((side, side))[::-1].astype(float)
    elevation[elevation < -1000] = np.nan
    lat0 = int(path.stem[1:3]) * (1 if path.stem[0] == "N" else -1)
    lon0 = int(path.stem[4:7]) * (1 if path.stem[3] == "E" else -1)
    return elevation, (float(lon0), float(lon0 + 1), float(lat0), float(lat0 + 1))
