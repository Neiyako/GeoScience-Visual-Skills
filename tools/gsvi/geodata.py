"""CRS-aware vector and raster providers with checksums and provenance.

Geospatial libraries are optional. Importing this module is safe without
geopandas/rasterio; calling a provider without its dependency raises
``DependencyUnavailable`` with the missing package name. Providers never
download data: a path must point at a local authoritative file.

Every loaded layer records format, CRS, feature/sample count, bounds and a
SHA-256 checksum. That record is the input to Scientific QA and to the
``.meta.json`` sidecar, so a figure can be traced back to an exact file.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

__all__ = [
    "DependencyUnavailable",
    "VectorLayer",
    "RasterLayer",
    "read_vector",
    "read_raster",
    "checksum",
]

_VECTOR_FORMATS = {
    ".shp": "ESRI Shapefile",
    ".geojson": "GeoJSON",
    ".json": "GeoJSON",
    ".gpkg": "GPKG",
    ".parquet": "GeoParquet",
    ".fgb": "FlatGeobuf",
}

_RASTER_GDAL_SUFFIXES = {".tif", ".tiff", ".vrt", ".img"}
_RASTER_XARRAY_SUFFIXES = {".nc", ".nc4", ".grib", ".grib2", ".grb", ".h5",
                           ".hdf5", ".zarr"}


class DependencyUnavailable(RuntimeError):
    """An optional geospatial or raster dependency is not installed."""


def checksum(path: str | Path, *, chunk: int = 1 << 20) -> str:
    """SHA-256 of a local file, streamed so large rasters stay cheap."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def _require(module: str, purpose: str):
    try:
        return __import__(module)
    except ImportError as exc:
        raise DependencyUnavailable(
            f"{purpose} requires the optional package {module!r}") from exc


def _bounds_list(bounds) -> list[float] | None:
    if bounds is None:
        return None
    try:
        return [round(float(value), 6) for value in bounds]
    except Exception:
        return None


@dataclass
class VectorLayer:
    """A local vector layer plus the evidence needed to trust it."""

    frame: Any
    provenance: dict[str, Any]
    issues: list[dict[str, Any]] = field(default_factory=list)

    @property
    def crs(self):
        return getattr(self.frame, "crs", None)

    def checks(self, **kwargs):
        from .qa.scientific import inspect_geo

        return inspect_geo(self.frame, **kwargs)

    def to_crs(self, target_crs):
        frame = self.frame.to_crs(target_crs)
        provenance = dict(self.provenance)
        provenance["crs"] = str(frame.crs) if frame.crs else None
        provenance["bounds"] = _bounds_list(frame.total_bounds)
        return VectorLayer(frame=frame, provenance=provenance, issues=list(self.issues))

    def clip(self, boundary):
        frame = self.frame.clip(boundary)
        provenance = dict(self.provenance)
        provenance["features"] = int(len(frame))
        provenance["bounds"] = _bounds_list(frame.total_bounds) if len(frame) else None
        return VectorLayer(frame=frame, provenance=provenance, issues=list(self.issues))

    def simplify(self, tolerance: float, *, preserve_topology: bool = True):
        frame = self.frame.copy()
        frame.geometry = frame.geometry.simplify(tolerance,
                                                 preserve_topology=preserve_topology)
        provenance = dict(self.provenance)
        provenance["features"] = int(len(frame))
        provenance.setdefault("processing", []).append(
            {"operation": "simplify", "tolerance": tolerance,
             "preserve_topology": preserve_topology})
        return VectorLayer(frame=frame, provenance=provenance, issues=list(self.issues))

    def write(self, path: str | Path, *, driver: str | None = None) -> Path:
        return write_vector(self.frame, path, driver=driver)


def _read_parquet(path: Path):
    _require("pyarrow", "GeoParquet reading")
    import geopandas as gpd

    return gpd.read_parquet(path)


def read_vector(
    path: str | Path,
    *,
    layer: str | None = None,
    target_crs=None,
    bbox: Sequence[float] | None = None,
    columns: Sequence[str] | None = None,
    repair: bool = False,
    drop_empty: bool = True,
    source: Mapping[str, Any] | None = None,
) -> VectorLayer:
    """Read SHP / GeoJSON / GPKG / GeoParquet / FlatGeobuf with provenance."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    suffix = path.suffix.lower()
    if suffix not in _VECTOR_FORMATS:
        raise ValueError(
            f"unsupported vector format {suffix!r}; supported: "
            f"{', '.join(sorted(_VECTOR_FORMATS))}")
    gpd = _require("geopandas", "Vector reading")
    issues: list[dict[str, Any]] = []

    if suffix == ".parquet":
        frame = _read_parquet(path)
    else:
        read_kwargs: dict[str, Any] = {}
        if layer:
            read_kwargs["layer"] = layer
        if columns:
            read_kwargs["columns"] = list(columns)
        frame = gpd.read_file(path, **read_kwargs)

    original_crs = str(frame.crs) if frame.crs is not None else None
    if frame.crs is None:
        issues.append({"code": "crs-undefined", "severity": "fail",
                       "message": "the layer has no CRS; assign one before plotting"})
    if target_crs is not None:
        if frame.crs is None:
            raise ValueError("cannot reproject a layer with no CRS")
        frame = frame.to_crs(target_crs)

    if bbox is not None:
        if len(bbox) != 4 or not all(np.isfinite(float(v)) for v in bbox):
            raise ValueError("bbox must be four finite numbers (minx, miny, maxx, maxy)")
        frame = frame.clip(tuple(float(v) for v in bbox))
        issues.append({"code": "clipped", "severity": "info",
                       "message": f"clipped to bbox {tuple(float(v) for v in bbox)}"})

    invalid = int((~frame.geometry.is_valid).sum()) if len(frame) else 0
    if invalid:
        issues.append({"code": "invalid-geometry", "severity": "warn",
                       "message": f"{invalid} invalid geometry object(s)"})
        if repair:
            frame = frame.copy()
            frame.geometry = frame.geometry.make_valid()
            remaining = int((~frame.geometry.is_valid).sum())
            issues.append({"code": "geometry-repaired", "severity": "info",
                           "message": f"make_valid applied; {remaining} still invalid"})

    empty = int(frame.geometry.is_empty.sum()) if len(frame) else 0
    if empty:
        issues.append({"code": "empty-geometry", "severity": "warn",
                       "message": f"{empty} empty geometry object(s)"})
        if drop_empty:
            frame = frame[~frame.geometry.is_empty]

    geometry_types = sorted({str(t) for t in frame.geometry.geom_type.dropna().unique()})
    if len(geometry_types) > 1:
        issues.append({"code": "mixed-geometry", "severity": "warn",
                       "message": f"mixed geometry types: {geometry_types}"})

    provenance = {
        "provider": "filesystem",
        "path": str(path),
        "format": _VECTOR_FORMATS[suffix],
        "sha256": checksum(path),
        "features": int(len(frame)),
        "geometry_types": geometry_types,
        "crs": str(frame.crs) if frame.crs is not None else None,
        "original_crs": original_crs,
        "bounds": _bounds_list(frame.total_bounds) if len(frame) else None,
        "source": dict(source or {}),
    }
    layer_obj = VectorLayer(frame=frame, provenance=provenance, issues=issues)
    try:
        frame.attrs["gsvi_provenance"] = provenance
    except Exception:
        pass
    return layer_obj


def write_vector(frame, path: str | Path, *, driver: str | None = None) -> Path:
    """Write a GeoDataFrame to SHP / GeoJSON / GPKG / GeoParquet / FlatGeobuf."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    suffix = path.suffix.lower()
    if suffix == ".parquet":
        _require("pyarrow", "GeoParquet writing")
        frame.to_parquet(path)
        return path
    driver = driver or {
        ".geojson": "GeoJSON", ".json": "GeoJSON", ".gpkg": "GPKG",
        ".shp": "ESRI Shapefile", ".fgb": "FlatGeobuf",
    }.get(suffix)
    if driver is None:
        raise ValueError(f"unsupported vector output format {suffix!r}")
    frame.to_file(path, driver=driver)
    return path


def _transform_from_coords(da) -> Any:
    try:
        return da.rio.transform()
    except Exception:
        return None


def read_raster(
    path: str | Path,
    *,
    band: int = 1,
    variable: str | None = None,
    crs=None,
    nodata=None,
) -> RasterLayer:
    """Read GeoTIFF/COG/VRT via rasterio and NetCDF/Zarr via xarray+rioxarray.

    A raster without CRS/transform still loads; its scientific checks then
    report ``not_run`` rather than pretending the grid is georeferenced.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    suffix = path.suffix.lower()
    if suffix in _RASTER_GDAL_SUFFIXES:
        rasterio = _require("rasterio", "Raster reading")
        with rasterio.open(path) as dataset:
            values = dataset.read(band)
            transform = dataset.transform
            crs_value = crs or dataset.crs
            nodata_value = nodata if nodata is not None else dataset.nodata
            bounds = dataset.bounds
        provenance = {
            "provider": "filesystem", "path": str(path), "format": suffix.lstrip("."),
            "sha256": checksum(path), "band": band,
            "crs": str(crs_value) if crs_value else None,
            "bounds": _bounds_list(bounds),
            "resolution": [abs(float(transform.a)), abs(float(transform.e))],
            "nodata": None if nodata_value is None else float(nodata_value),
        }
        return RasterLayer(values=np.asarray(values), transform=transform,
                           crs=crs_value, nodata=nodata_value,
                           provenance=provenance)

    if suffix in _RASTER_XARRAY_SUFFIXES:
        _require("xarray", "Raster reading")
        _require("rioxarray", "Raster reading")
        import xarray as xr

        if suffix in (".grib", ".grib2", ".grb"):
            try:
                import cfgrib  # noqa: F401
            except ImportError as exc:
                raise DependencyUnavailable(
                    "GRIB reading requires the optional package 'cfgrib'") from exc
        if variable:
            dataset = xr.open_dataset(path)
            data = dataset[variable]
        else:
            import rioxarray  # noqa: F401

            data = rioxarray.open_rasterio(path, band=band)
            if not hasattr(data, "rio"):
                raise ValueError(
                    f"{path.name} has multiple variables; pass variable= explicitly")
        crs_value = crs
        if crs_value is None:
            try:
                crs_value = data.rio.crs
            except Exception:
                crs_value = None
        nodata_value = nodata
        if nodata_value is None:
            try:
                nodata_value = data.rio.nodata
            except Exception:
                nodata_value = None
        transform = _transform_from_coords(data)
        values = np.asarray(data.values).squeeze()
        provenance = {
            "provider": "filesystem", "path": str(path), "format": suffix.lstrip("."),
            "sha256": checksum(path), "variable": variable,
            "crs": str(crs_value) if crs_value else None,
            "bounds": _bounds_list(getattr(data.rio, "bounds", lambda: None)())
            if hasattr(data, "rio") else None,
            "resolution": None if transform is None else
                          [abs(float(transform.a)), abs(float(transform.e))],
            "nodata": None if nodata_value is None else float(nodata_value),
        }
        return RasterLayer(values=values, transform=transform, crs=crs_value,
                           nodata=nodata_value, provenance=provenance)

    raise ValueError(
        f"unsupported raster format {suffix!r}; supported GDAL: "
        f"{', '.join(sorted(_RASTER_GDAL_SUFFIXES))}; xarray: "
        f"{', '.join(sorted(_RASTER_XARRAY_SUFFIXES))}")


@dataclass
class RasterLayer:
    """A local raster array plus CRS, transform, NoData and provenance."""

    values: np.ndarray
    transform: Any
    crs: Any
    nodata: float | None
    provenance: dict[str, Any]

    def resolution(self) -> tuple[float, float] | None:
        if self.transform is None:
            return None
        return (abs(float(self.transform.a)), abs(float(self.transform.e)))

    def checks(self, **kwargs):
        from .qa.scientific import inspect_raster

        return inspect_raster(
            self.values, crs=self.crs, transform=self.transform,
            nodata=self.nodata, **kwargs)

    def to_crs(self, target_crs, *, resolution: float | None = None,
               resampling: str = "bilinear") -> RasterLayer:
        if self.crs is None or self.transform is None:
            raise ValueError("cannot reproject a raster without CRS and transform")
        from rasterio.enums import Resampling
        from rasterio.warp import calculate_default_transform, reproject

        method = getattr(Resampling, resampling)
        height, width = self.values.shape[-2:]
        transform, width_out, height_out = calculate_default_transform(
            self.crs, target_crs, width, height, *self._bounds(),
            resolution=resolution)
        destination = np.empty((height_out, width_out), dtype=self.values.dtype)
        reproject(source=self.values, destination=destination,
                  src_transform=self.transform, src_crs=self.crs,
                  dst_transform=transform, dst_crs=target_crs,
                  resampling=method)
        provenance = dict(self.provenance)
        provenance.setdefault("processing", []).append(
            {"operation": "reproject", "target_crs": str(target_crs),
             "resolution": resolution, "resampling": resampling})
        return RasterLayer(destination, transform, target_crs, self.nodata, provenance)

    def _bounds(self) -> tuple[float, float, float, float]:
        height, width = self.values.shape[-2:]
        left = float(self.transform.c)
        top = float(self.transform.f)
        right = left + width * float(self.transform.a)
        bottom = top + height * float(self.transform.e)
        return (min(left, right), min(top, bottom), max(left, right), max(top, bottom))

    def bounds(self) -> tuple[float, float, float, float]:
        return self._bounds()

    def clip(self, bbox: Sequence[float]) -> RasterLayer:
        if self.transform is None:
            raise ValueError("cannot clip a raster without a transform")
        from rasterio.windows import from_bounds

        window = from_bounds(*[float(v) for v in bbox], transform=self.transform)
        row0 = max(0, int(window.row_off))
        row1 = min(self.values.shape[0], int(window.row_off + window.height))
        col0 = max(0, int(window.col_off))
        col1 = min(self.values.shape[1], int(window.col_off + window.width))
        if row1 <= row0 or col1 <= col0:
            raise ValueError("bbox does not overlap the raster")
        values = self.values[row0:row1, col0:col1]
        transform = self.transform @ self.transform.translation(col0, row0)
        provenance = dict(self.provenance)
        provenance.setdefault("processing", []).append(
            {"operation": "clip", "bbox": [float(v) for v in bbox]})
        return RasterLayer(values, transform, self.crs, self.nodata, provenance)

    def resample_to(self, transform, shape: tuple[int, int],
                    *, resampling: str = "bilinear") -> RasterLayer:
        from rasterio.enums import Resampling
        from rasterio.warp import reproject

        method = getattr(Resampling, resampling)
        destination = np.empty(shape, dtype=self.values.dtype)
        reproject(source=self.values, destination=destination,
                  src_transform=self.transform, src_crs=self.crs,
                  dst_transform=transform, dst_crs=self.crs, resampling=method)
        provenance = dict(self.provenance)
        provenance.setdefault("processing", []).append(
            {"operation": "resample", "shape": list(shape), "resampling": resampling})
        return RasterLayer(destination, transform, self.crs, self.nodata, provenance)

    def hillshade(self, *, azimuth: float = 315.0, altitude: float = 45.0,
                  z_factor: float = 1.0, multidirectional: bool = False):
        from .terrain import hillshade as _hillshade

        resolution = self.resolution()
        if resolution is None:
            raise ValueError("hillshade needs a georeferenced transform")
        return _hillshade(self.values, dx=resolution[0], dy=resolution[1],
                          azimuth=azimuth, altitude=altitude,
                          z_factor=z_factor, multidirectional=multidirectional)

    def slope_aspect(self, *, z_factor: float = 1.0):
        from .terrain import slope_aspect as _slope_aspect

        resolution = self.resolution()
        if resolution is None:
            raise ValueError("slope/aspect need a georeferenced transform")
        return _slope_aspect(self.values, dx=resolution[0], dy=resolution[1],
                             z_factor=z_factor)
