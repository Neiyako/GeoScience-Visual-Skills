# Projections and CRS

A map projection is a decision with consequences. This reference gives the
selection table, the three-role CRS workflow, measurement recipes and the failure
modes that produce silently wrong maps. Projection parameters belong in the
caption and the `.meta.json`; "standard projection" is not a record.

## 1. The three CRS roles

Every map has three CRS decisions. They may coincide, but usually do not.

| Role | Question it answers | Typical choice | Where recorded |
|---|---|---|---|
| Source CRS | Where did the file come from? | EPSG code in the file, or the provider's specification | layer inventory, sidecar |
| Analysis CRS | Where is area, distance or overlay computed? | equal-area for area; local projected or geodesic for distance | analysis script, sidecar |
| Display CRS | How is the sphere flattened onto the page? | Equal Earth, Albers, Lambert, UTM, polar stereographic | caption, `.meta.json` |

Rules:

- Reproject explicitly at each boundary: source → analysis → display. Do not let
  a plotting call silently reproject and then measure in the display CRS.
- Record the datum as well as the EPSG code. WGS 84, NAD83 and CGCS2000 differ by
  up to a metre or two; irrelevant at 1:10,000,000, unacceptable for cadastral
  or engineering maps.
- A missing source CRS is a finding, not an invitation. Investigate the provider
  metadata first; use `allow_override=True` only when independent evidence
  establishes the CRS, and record that evidence.

```python
import geopandas as gpd

gdf = gpd.read_file("data/real/units.gpkg")
print(gdf.crs)  # None means unknown: stop and establish it, do not guess

if gdf.crs is None:
    raise ValueError("source CRS missing: obtain the provider's specification first")

# Analysis CRS for area and density: Equal Earth (equal-area).
analysis = gdf.to_crs("EPSG:8857")
areas_km2 = analysis.area / 1e6
```

## 2. Projection families

| Family | Preserves | Distorts | Cartopy | EPSG example | Use for | Avoid for |
|---|---|---|---|---|---|---|
| Plate carrée (equirectangular) | nothing useful; lon/lat linear | area severely at high latitude | `ccrs.PlateCarree()` | 4326 | gridded data near the equator; intermediate display | publication maps of regions or the world |
| Equal Earth | area | shape, moderately | `ccrs.EqualEarth()` | 8857 | global thematic maps, choropleths, density | local navigation |
| Robinson | compromise | area and shape, mildly | `ccrs.Robinson()` | ESRI:54030 | global reference, familiar world outline | exact area comparisons |
| Mollweide | area | shape, strongly at edges | `ccrs.Mollweide()` | ESRI:54009 | global area maps, ocean basins | regional maps |
| Goode homolosine | area | shape, interrupted | `ccrs.InterruptedGoodeHomolosine()` | — | global land cover, biomes | continuous ocean fields |
| Albers Equal Area | area | shape | `ccrs.AlbersEqualArea(...)` | 5070 (CONUS) | continental / mid-latitude thematic maps | polar or global extents |
| Lambert Conformal Conic | angles, local shape | area | `ccrs.LambertConformal(...)` | 2154 (France) | mid-latitude reference, navigation | area statistics |
| UTM | angles, local shape | scale beyond the zone | `ccrs.UTM(zone=33)` | 32633 / 32733 | local maps, buffers, field data | multi-zone or continental maps |
| Polar Stereographic | angles, local shape | area away from the pole | `ccrs.NorthPolarStereo()` | 3413 / 3031 | polar reference, sea ice, navigation | polar area statistics |
| Lambert Azimuthal Equal Area | area | shape | `ccrs.LambertAzimuthalEqualArea(...)` | 3035 (Europe) | continental / polar area statistics | navigation |
| Web Mercator (Pseudo-Mercator) | angles, local shape | area grows as sec²(latitude) | `ccrs.epsg(3857)` | 3857 | web tiles, slippy maps | anything measured or printed |
| Orthographic | perspective view of a hemisphere | area and distance | `ccrs.Orthographic(...)` | — | hemisphere locators, planetary views | quantitative regional maps |

Web Mercator inflation is not a rounding error: area is multiplied by 2.0 at
45°, 4.0 at 60°, 14.9 at 75° and 33.2 at 80°. A country drawn at 60° looks four
times larger than it is. Web Mercator is a display CRS for tiles, never an
analysis CRS.

## 3. Selection by extent and purpose

Use the smallest honest extent that contains the data plus context. The
thresholds below are starting points; the caption must state what was chosen.

| Extent | Longitude / latitude span | Default display projection |
|---|---|---|
| Global | > 180° longitude, or more than one continent | Equal Earth for area/pattern; Robinson for reference |
| Continental | 30–180° longitude, latitude span > 15° | Albers Equal Area (thematic); Lambert Conformal (reference) |
| Regional | 2–30° longitude, or 200–2000 km | Albers or Lambert, whichever matches purpose; UTM if compact |
| Local | < 2° and < 200 km | UTM zone at the data centroid |
| Polar | latitude ≥ 60°N or ≤ −60°S | Polar Stereographic for reference; LAEA for area |
| Web / interactive | any | Web Mercator tiles only; measure elsewhere |

Purpose decides within the extent:

| Purpose | Requirement | Consequence |
|---|---|---|
| Area, density, choropleth | equal-area projection | Equal Earth, Albers, LAEA; no Mercator |
| Distance between points | geodesic on the ellipsoid | `pyproj.Geod`; no projected ruler for long spans |
| Buffer, corridor, local width | local projected CRS with low scale error | UTM or a local conformal CRS |
| Local shape, bearing | conformal projection | Lambert, UTM, stereographic |
| Global shape familiarity | compromise | Robinson |
| Web tiles | conformal cylindrical | Web Mercator, display only |

Selection algorithm:

1. If purpose is area or density, restrict to equal-area families.
2. If the extent is global, choose Equal Earth (area) or Robinson (reference).
3. If the extent is polar, choose polar stereographic (reference) or LAEA (area).
4. If the extent is mid-latitude and wider than one UTM zone, choose Albers
   (area) or Lambert Conformal (shape).
5. If the extent fits in one UTM zone and is under ~800 km wide, choose UTM.
6. If the deliverable is a web tile, choose Web Mercator and state that no
   measurement was made on it.

### Choosing projection parameters

- **Central meridian**: the longitude through the centre of the study area.
  For a Pacific-centred world map use `central_longitude=150` or `-150`.
- **UTM zone**: `zone = floor((lon + 180) / 6) + 1`, clamped to 1–60;
  `southern_hemisphere=True` south of the equator. Norway and Svalbard have
  official exceptions; follow the national specification there.
- **Albers / Lambert standard parallels**: one-sixth of the latitude span inset
  from each edge: `phi1 = lat_min + (lat_max - lat_min) / 6`,
  `phi2 = lat_max - (lat_max - lat_min) / 6`; central latitude midway.
- **Polar stereographic**: central longitude 0 for the standard north polar
  aspect, or the meridian that keeps the study area centred.

```python
import cartopy.crs as ccrs

projection = ccrs.AlbersEqualArea(
    central_longitude=5.0,
    central_latitude=45.0,
    standard_parallels=(41.7, 48.3),  # one-sixth inset from 40°N and 50°N
)
```

## 4. Measurement recipes

### Area

```python
from pyproj import Geod
from shapely.geometry import Polygon

polygon = Polygon([(0, 40), (10, 40), (10, 50), (0, 50)])
geod = Geod(ellps="WGS84")
true_area_m2, _ = geod.geometry_area_perimeter(polygon)

equal_area_m2 = (
    gpd.GeoSeries([polygon], crs="EPSG:4326")
    .to_crs("EPSG:8857")
    .area.iloc[0]
)
ratio = equal_area_m2 / abs(true_area_m2)
```

Interpretation: `|ratio - 1| ≤ 0.005` passes; 0.005–0.02 needs a stated reason;
above 0.02 the projection is not equal-area enough for the claim.

### Distance

```python
from pyproj import Geod

geod = Geod(ellps="WGS84")
azimuth_forward, azimuth_back, distance_m = geod.inv(
    11.2, 46.1,   # lon, lat of origin
    9.4, 44.8,    # lon, lat of destination
)
```

UTM scale error is about 0.9996 at the central meridian and rises to roughly
1.001 at the zone edge (about 0.1%). That is small enough for most mapping; use
the geodesic when the claim depends on the last 0.1%.

### Buffers

```python
local = gdf.to_crs(gdf.estimate_utm_crs())
buffered = local.buffer(5_000)  # 5 km, valid because the CRS is metric and local
```

`estimate_utm_crs()` uses the data centroid. If the data spans several zones,
split by zone or use a wider local projection; do not buffer in degrees.

## 5. Cartopy display recipe

```python
import matplotlib.pyplot as plt
import cartopy.crs as ccrs

projection = ccrs.AlbersEqualArea(
    central_longitude=5.0, central_latitude=45.0,
    standard_parallels=(41.7, 48.3),
)
ax = fig.add_subplot(1, 1, 1, projection=projection)
ax.set_extent([0, 10, 40, 50], crs=ccrs.PlateCarree())
ax.add_geometries([land], ccrs.PlateCarree(), facecolor="#f2efe9",
                  edgecolor="#8c8c8c", linewidth=0.6)
ax.add_geometries(rivers, ccrs.PlateCarree(), facecolor="none",
                  edgecolor="#4a9cbb", linewidth=0.5)
gl = ax.gridlines(draw_labels=True, xlocs=range(0, 11, 2),
                  ylocs=range(40, 51, 2), linewidth=0.3,
                  color="#bdbdbd", linestyle="--")
gl.top_labels = False
gl.right_labels = False
```

Rules:

- Every data artist carries its own CRS: `transform=ccrs.PlateCarree()` for
  lon/lat data, the native projected CRS for projected data. Do not rely on the
  axes projection to interpret coordinates.
- `set_extent` takes `crs=ccrs.PlateCarree()` unless the extent is already in
  projected units.
- Label the graticule on one bottom/left pair only (`top_labels = False`,
  `right_labels = False`) to avoid duplicate coordinate clutter.
- Graticule intervals follow scale: 30°/60° global, 10° continental, 5°/2°
  regional, 1°/30′ local.

## 6. Failure modes and fixes

| Symptom | Cause | Fix |
|---|---|---|
| Extent flips or wraps the wrong way across the Pacific | antimeridian (e.g. 170°E to 170°W) | normalize longitudes to 0–360 and use `central_longitude=180`, or split the extent |
| The pole is a horizontal smear | cylindrical projection includes ±90° | cap at ±85° or use polar stereographic / LAEA |
| Areas at high latitude look inflated | Web Mercator or plate carrée | reproject to Equal Earth / Albers / LAEA for area |
| Country shapes shift by a metre or two after reprojection | datum shift not applied | choose the correct transformation and record it; do not hide it |
| Categorical raster grows new classes | bilinear or cubic resampling | nearest-neighbour for categorical; bilinear only for continuous fields |
| Two layers do not line up | different datums or different source extents | reproject both to one analysis CRS; check bounds before plotting |
| Scale bar implies a constant scale on a world map | scale varies across the projection | state nominal scale at a latitude, use a representative-fraction statement, or omit the bar |
| North arrow points the wrong way | oblique or rotated projection | omit the arrow, or rotate it to the central-meridian direction and label it |

## 7. Projection checklist

- [ ] Source CRS and datum recorded for every layer.
- [ ] Analysis CRS matches the measurement: equal-area for area, geodesic for distance.
- [ ] Display projection named with central meridian and standard parallels in the caption.
- [ ] No measurement in EPSG:4326 or EPSG:3857.
- [ ] Area check ratio within 0.5% (or a written reason).
- [ ] Antimeridian and pole cases tested, not assumed.
- [ ] Raster resampling method recorded: nearest for categorical, bilinear for continuous.
- [ ] Projection parameters in `.meta.json`; caption agrees with the sidecar.
