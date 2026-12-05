"""Deterministic synthetic data for every example.

This module performs **no network access**. It provides two families:

* generic, discipline-neutral datasets for the statistical-charts skill
  (experiments, sensor series, multivariate samples, model ensembles);
* synthetic geography for the cartography/terrain skills (a fictional island,
  provinces, rivers, lakes, stations and gridded fields).

Real-data loaders (Natural Earth, SRTM, GeoTIFF, NetCDF) live in
``gsvi.realdata`` and are never imported by the examples.
"""
from __future__ import annotations

from typing import Any, Iterable, Sequence

import numpy as np

# ---------------------------------------------------------------------------
# generic statistical fixtures (cross-disciplinary)
# ---------------------------------------------------------------------------


def experiment_groups(
    n_per: int = 60,
    effects: Sequence[float] = (0.0, 0.8, 1.6),
    seed: int = 101,
):
    """Three-group experiment with a covariate and batch structure.

    Suitable for box/violin/raincloud, ANCOVA-style scatter and error-bar demos.
    """
    import pandas as pd

    rng = np.random.default_rng(seed)
    names = ["Control", "Treatment A", "Treatment B"][: len(effects)]
    rows = []
    for i, (name, effect) in enumerate(zip(names, effects)):
        covariate = rng.normal(50 + 4 * i, 9, n_per)
        response = 20 + effect * 6 + 0.35 * (covariate - 50) + rng.normal(0, 4.2, n_per)
        batch = rng.choice(["B1", "B2", "B3"], size=n_per, p=[0.4, 0.35, 0.25])
        rows.append(pd.DataFrame({
            "group": name,
            "response": response,
            "covariate": covariate,
            "batch": batch,
        }))
    df = pd.concat(rows, ignore_index=True)
    df.attrs.update({"synthetic": True, "generator": "experiment_groups", "seed": seed})
    return df


def sensor_series(n: int = 365, n_sensors: int = 3, seed: int = 103):
    """Long-format sensor series with trend, seasonality and a 95% interval."""
    import pandas as pd

    rng = np.random.default_rng(seed)
    time = pd.date_range("2022-01-01", periods=n, freq="D")
    frames = []
    for i in range(n_sensors):
        phase = rng.uniform(0, 2 * np.pi)
        seasonal = (1.8 + 0.4 * i) * np.sin(2 * np.pi * np.arange(n) / 365 + phase)
        trend = 0.004 * (i + 1) * np.arange(n)
        noise = rng.normal(0, 0.7 + 0.15 * i, n)
        value = 12 + 3 * i + seasonal + trend + noise
        half = 1.96 * (0.35 + 0.08 * i)
        frames.append(pd.DataFrame({
            "time": time,
            "sensor": f"Sensor {i + 1}",
            "value": value,
            "ci_low": value - half,
            "ci_high": value + half,
        }))
    df = pd.concat(frames, ignore_index=True)
    df.attrs.update({"synthetic": True, "generator": "sensor_series", "seed": seed})
    return df


def multivariate_sample(n: int = 240, seed: int = 107):
    """Correlated six-feature sample with two latent groups."""
    import pandas as pd

    rng = np.random.default_rng(seed)
    groups = rng.choice(["Group A", "Group B"], size=n, p=[0.55, 0.45])
    base = rng.normal(size=(n, 6))
    factor = rng.normal(size=(n, 2))
    data = base * 0.55 + factor @ np.array([
        [1.0, 0.5, 0.2, -0.3, 0.0, 0.1],
        [0.2, 0.8, -0.4, 0.1, 0.3, 0.0],
    ])
    data[:, 0] += np.where(groups == "Group A", -0.6, 0.7)
    data[:, 2] += np.where(groups == "Group A", 0.4, -0.4)
    df = pd.DataFrame(data, columns=[f"Feature {i + 1}" for i in range(6)])
    df["group"] = groups
    df.attrs.update({"synthetic": True, "generator": "multivariate_sample", "seed": seed})
    return df


def model_ensemble(n: int = 140, seed: int = 109):
    """Observations and four models for Taylor/target diagrams."""
    import pandas as pd

    rng = np.random.default_rng(seed)
    obs = 10 + 3 * rng.normal(size=n)
    models = {
        "Model 1": 10 + 2.7 * (obs - 10) / 3 + rng.normal(0, 0.6, n),
        "Model 2": 10 + 2.4 * (obs - 10) / 3 + rng.normal(0, 1.1, n),
        "Model 3": 10.4 + 2.0 * (obs - 10) / 3 + rng.normal(0, 0.9, n),
        "Model 4": 9.6 + 1.6 * (obs - 10) / 3 + rng.normal(0, 1.4, n),
    }
    df = pd.DataFrame({"observation": obs, **models})
    df.attrs.update({"synthetic": True, "generator": "model_ensemble", "seed": seed})
    return df


def dose_response(n: int = 90, seed: int = 113):
    import pandas as pd

    rng = np.random.default_rng(seed)
    dose = np.repeat([0, 1, 2, 4, 8, 16], n // 6)
    response = 5 + 3.2 * np.log1p(dose) + rng.normal(0, 1.5, dose.size)
    df = pd.DataFrame({"dose": dose, "response": response,
                       "replicate": np.tile(np.arange(n // 6), 6)})
    df.attrs.update({"synthetic": True, "generator": "dose_response", "seed": seed})
    return df


def composition_series(seed: int = 131, n: int = 24):
    """Four-part composition over time (shares sum to 1)."""
    import pandas as pd

    rng = np.random.default_rng(seed)
    time = np.arange(n)
    raw = np.abs(rng.normal(size=(n, 4))) + 0.35
    raw[:, 0] += 1.2 + 0.03 * time
    shares = raw / raw.sum(axis=1, keepdims=True)
    df = pd.DataFrame(shares, columns=["A", "B", "C", "D"])
    df["time"] = time
    df.attrs.update({"synthetic": True, "generator": "composition_series", "seed": seed})
    return df


def time_space_field(
    n_time: int = 240, n_space: int = 120, seed: int = 19
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    """Propagating wave for a Hovmoller-style space-time diagram."""
    rng = np.random.default_rng(seed)
    time = np.arange(n_time)
    space = np.linspace(0, 60, n_space)
    phase = 2 * np.pi * (time[:, None] / 48 - space[None, :] / 45)
    envelope = np.exp(-((space[None, :] - 30) ** 2) / (2 * 14 ** 2))
    values = np.sin(phase) * envelope + 0.18 * rng.normal(size=(n_time, n_space))
    meta = {
        "synthetic": True,
        "generator": "time_space_field",
        "seed": seed,
        "time_units": "day",
        "space_units": "km",
        "note": "Synthetic propagating signal for method demonstration.",
    }
    return time, space, values, meta


# ---------------------------------------------------------------------------
# synthetic geography (fictional island; not a real place)
# ---------------------------------------------------------------------------


def synth_land(
    extent: tuple[float, float, float, float] = (0.0, 10.0, 40.0, 50.0),
    seed: int = 31,
    n: int = 480,
):
    """Fourier-perturbed island polygon in lon/lat.

    The output is explicitly fictional. It is used to teach layers, projections
    and layout without implying that any real boundary is represented.
    """
    from shapely.geometry import Polygon

    lon0, lon1, lat0, lat1 = extent
    cx, cy = (lon0 + lon1) / 2, (lat0 + lat1) / 2
    rx, ry = (lon1 - lon0) * 0.38, (lat1 - lat0) * 0.38
    theta = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rng = np.random.default_rng(seed)
    radius = np.ones_like(theta)
    for harmonic, amplitude in ((3, 0.16), (5, 0.09), (7, 0.05), (11, 0.025)):
        radius += amplitude * np.sin(harmonic * theta + rng.uniform(0, 2 * np.pi))
    radius = np.clip(radius, 0.62, 1.30)
    x = cx + rx * radius * np.cos(theta)
    y = cy + ry * radius * np.sin(theta)
    return Polygon(np.column_stack([x, y]))


def _sample_points_inside(polygon, n: int, seed: int) -> np.ndarray:
    from shapely.geometry import Point

    rng = np.random.default_rng(seed)
    minx, miny, maxx, maxy = polygon.bounds
    points = []
    while len(points) < n:
        x = rng.uniform(minx, maxx)
        y = rng.uniform(miny, maxy)
        if polygon.contains(Point(x, y)):
            points.append((x, y))
    return np.asarray(points)


def synth_admin_units(land, n: int = 5, seed: int = 37) -> list[dict[str, Any]]:
    """Voronoi provinces clipped to the synthetic island."""
    from shapely.geometry import MultiPoint
    from shapely.ops import voronoi_diagram

    points = _sample_points_inside(land, n, seed)
    diagram = voronoi_diagram(MultiPoint(points), envelope=land.envelope)
    cells = []
    for geom in diagram.geoms:
        clipped = geom.intersection(land)
        if not clipped.is_empty and clipped.area > land.area * 0.015:
            cells.append(clipped)
    cells.sort(key=lambda geom: geom.centroid.x)
    return [
        {"name": f"Sector {chr(65 + i)}", "geometry": geom}
        for i, geom in enumerate(cells)
    ]


def synth_rivers(land, n: int = 4, seed: int = 41) -> list:
    """Curved synthetic rivers from interior sources to the coast."""
    from shapely.geometry import LineString

    rng = np.random.default_rng(seed)
    rivers = []
    length = land.exterior.length
    for i in range(n):
        source = _sample_points_inside(land, 1, seed + i * 17)[0]
        end_fraction = rng.uniform(0.05, 0.95)
        end = np.asarray(land.exterior.interpolate(end_fraction * length).coords[0])
        mid = (source + end) / 2
        control = mid + rng.normal(0, 0.45, 2)
        t = np.linspace(0, 1, 90)[:, None]
        curve = (1 - t) ** 2 * source + 2 * (1 - t) * t * control + t**2 * end
        river = LineString(curve).intersection(land.buffer(-0.02))
        if river.is_empty:
            continue
        if river.geom_type == "MultiLineString":
            river = max(river.geoms, key=lambda g: g.length)
        rivers.append(river)
    return rivers


def synth_lakes(land, n: int = 3, seed: int = 43) -> list:
    import shapely

    points = _sample_points_inside(land, n, seed)
    lakes = []
    for i, (x, y) in enumerate(points):
        radius = 0.18 + 0.12 * i
        lake = shapely.geometry.Point(x, y).buffer(radius, resolution=32).intersection(land)
        if not lake.is_empty and lake.area > 0.02:
            lakes.append(lake)
    return lakes


def synth_points(land, n: int = 40, seed: int = 47):
    """Synthetic station network with values and categories."""
    import pandas as pd

    rng = np.random.default_rng(seed)
    points = _sample_points_inside(land, n, seed)
    values = 20 + 8 * rng.normal(size=n)
    category = rng.choice(["Lowland", "Upland", "Coastal"], size=n, p=[0.45, 0.35, 0.20])
    df = pd.DataFrame({"lon": points[:, 0], "lat": points[:, 1],
                       "value": values, "category": category})
    df.attrs.update({"synthetic": True, "generator": "synth_points", "seed": seed})
    return df


def synthetic_geography(
    extent: tuple[float, float, float, float] = (0.0, 10.0, 40.0, 50.0),
    seed: int = 31,
) -> dict[str, Any]:
    """One call returning a consistent fictional island and all overlays."""
    land = synth_land(extent=extent, seed=seed)
    return {
        "extent": extent,
        "land": land,
        "provinces": synth_admin_units(land, seed=seed + 6),
        "rivers": synth_rivers(land, seed=seed + 10),
        "lakes": synth_lakes(land, seed=seed + 12),
        "stations": synth_points(land, seed=seed + 16),
        "meta": {
            "synthetic": True,
            "generator": "synthetic_geography",
            "seed": seed,
            "note": "Fictional geography for method demonstration; not a real place.",
        },
    }


# ---------------------------------------------------------------------------
# synthetic terrain and gridded fields
# ---------------------------------------------------------------------------


def synth_dem(
    shape: tuple[int, int] = (600, 600),
    extent: tuple[float, float, float, float] = (2.0, 8.0, 42.0, 48.0),
    seed: int = 7,
) -> tuple[np.ndarray, tuple[float, float, float, float], dict[str, Any]]:
    """Deterministic synthetic mountain terrain."""
    from scipy import ndimage

    rng = np.random.default_rng(seed)
    ny, nx = shape
    total = np.zeros(shape, dtype=float)
    norm = 0.0
    amp = 1.0
    for octave in range(7):
        size = 2 ** (octave + 2)
        grid = rng.normal(size=(size, size))
        layer = ndimage.zoom(grid, (ny / size, nx / size), order=3)
        layer = layer[:ny, :nx]
        if layer.shape != shape:
            layer = np.pad(layer, ((0, ny - layer.shape[0]), (0, nx - layer.shape[1])), mode="edge")
        total += amp * layer
        norm += amp
        amp *= 0.52
    total /= norm
    y, x = np.mgrid[0:1:complex(ny), 0:1:complex(nx)]
    ridge = np.exp(-((x - (0.50 + 0.12 * np.sin(2.4 * np.pi * y))) ** 2) / (2 * 0.075 ** 2))
    secondary = np.exp(-((x - (0.22 + 0.08 * np.cos(3.1 * np.pi * y))) ** 2) / (2 * 0.05 ** 2))
    valley = np.exp(-((y - (0.42 + 0.06 * np.sin(2.0 * np.pi * x))) ** 2) / (2 * 0.035 ** 2))
    field = (
        0.58 * ridge
        + 0.20 * secondary
        + 0.30 * (total - total.min()) / (total.max() - total.min())
        - 0.22 * valley
    )
    field = np.clip(field, 0, None)
    field = (field - field.min()) / (field.max() - field.min())
    elevation = 250 + 6800 * field ** 1.35
    meta = {
        "synthetic": True,
        "generator": "synth_dem",
        "seed": seed,
        "shape": shape,
        "extent": extent,
        "note": "Synthetic terrain for method demonstration; not a real place.",
    }
    return elevation, extent, meta


def _grid(extent, shape):
    lon0, lon1, lat0, lat1 = extent
    ny, nx = shape
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)
    return lon, lat, *np.meshgrid(lon, lat)


def synth_precip_field(
    extent: tuple[float, float, float, float] = (0.0, 10.0, 40.0, 50.0),
    shape: tuple[int, int] = (144, 144),
    seed: int = 11,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    """Synthetic annual precipitation over the fictional island (mm)."""
    from scipy import ndimage

    lon, lat, lon2d, lat2d = _grid(extent, shape)
    rng = np.random.default_rng(seed)
    wet = 1700 * np.exp(-(((lon2d - 6.4) / 2.2) ** 2 + ((lat2d - 46.2) / 1.8) ** 2))
    plume = 700 * np.exp(-(((lon2d - 3.8) / 2.8) ** 2 + ((lat2d - 44.0) / 2.4) ** 2))
    dry = -650 * np.exp(-(((lon2d - 8.0) / 2.4) ** 2 + ((lat2d - 43.0) / 2.0) ** 2))
    band = 450 * np.exp(-((lat2d - 45.0) / 0.9) ** 2) * np.exp(-((lon2d - 5.0) / 4.5) ** 2)
    noise = ndimage.gaussian_filter(rng.normal(size=shape), sigma=7) * 280
    precip = np.clip(wet + plume + dry + band + noise + 220, 20, None)
    meta = {"synthetic": True, "generator": "synth_precip_field", "seed": seed,
            "units": "mm yr-1", "note": "Synthetic precipitation; not observations."}
    return lon, lat, precip, meta


def synth_temperature_anomaly(
    extent: tuple[float, float, float, float] = (0.0, 10.0, 40.0, 50.0),
    shape: tuple[int, int] = (144, 144),
    seed: int = 13,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    """Synthetic zero-centred temperature anomaly (deg C)."""
    from scipy import ndimage

    lon, lat, lon2d, lat2d = _grid(extent, shape)
    rng = np.random.default_rng(seed)
    field = ndimage.gaussian_filter(rng.normal(size=shape), sigma=8)
    field = (field - field.mean()) / (field.std() or 1)
    field *= 1.2
    field += 1.0 * np.exp(-(((lon2d - 4.4) / 2.0) ** 2 + ((lat2d - 46.0) / 1.8) ** 2))
    field -= 0.9 * np.exp(-(((lon2d - 7.2) / 2.2) ** 2 + ((lat2d - 43.4) / 1.6) ** 2))
    field += 0.04 * (lat2d - 45)
    field -= field.mean()
    meta = {"synthetic": True, "generator": "synth_temperature_anomaly", "seed": seed,
            "units": "degC", "note": "Synthetic anomaly; not observations."}
    return lon, lat, field, meta


def wind_field(
    extent: tuple[float, float, float, float] = (0.0, 10.0, 40.0, 50.0),
    shape: tuple[int, int] = (30, 30),
    seed: int = 29,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    """Synthetic smoothly varying wind-like vector field (m/s)."""
    lon, lat, lon2d, lat2d = _grid(extent, shape)
    rng = np.random.default_rng(seed)
    u = 9 * np.sin(np.deg2rad(lat2d * 18)) + 3 * np.cos(np.deg2rad(lon2d * 24)) + rng.normal(scale=0.7, size=shape)
    v = 5 * np.cos(np.deg2rad(lon2d * 20)) + rng.normal(scale=0.7, size=shape)
    meta = {"synthetic": True, "generator": "wind_field", "seed": seed,
            "units": "m s-1", "note": "Synthetic wind field."}
    return lon, lat, u, v, meta


def volume_field(
    shape: tuple[int, int, int] = (64, 64, 64), seed: int = 23
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    """Synthetic 3D scalar field with two blobs and a plume."""
    rng = np.random.default_rng(seed)
    nz, ny, nx = shape
    x = np.linspace(-1, 1, nx)
    y = np.linspace(-1, 1, ny)
    z = np.linspace(0, 2, nz)
    zz, yy, xx = np.meshgrid(z, y, x, indexing="ij")
    blob1 = np.exp(-(((xx + 0.35) ** 2 + (yy - 0.15) ** 2 + (zz - 0.7) ** 2) / 0.08))
    blob2 = np.exp(-(((xx - 0.30) ** 2 + (yy + 0.25) ** 2 + (zz - 1.2) ** 2) / 0.12))
    plume = np.exp(-((xx - 0.05) ** 2 + (yy + 0.05) ** 2) / 0.05) * np.exp(-((zz - 0.9) ** 2) / 0.8)
    values = 0.9 * blob1 + 0.7 * blob2 + 0.5 * plume
    values += 0.03 * rng.normal(size=values.shape)
    meta = {"synthetic": True, "generator": "volume_field", "seed": seed,
            "note": "Synthetic 3D scalar field."}
    return x, y, z, values, meta
