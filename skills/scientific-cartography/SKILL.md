---
name: scientific-cartography
description: "Professional cartography for scientific figures: chooses map projection and CRS by extent and purpose, builds a defensible layer stack, registers vector and raster data, and adds scale bars, north arrows, locator insets and shared legends. Use for regional or global thematic maps, choropleths, climate and land-cover rasters, station fields, atlas plates and multi-region comparisons — 专题地图, 行政区划图, 空间分布图, 投影选择, 比例尺, 地图整饰. Not for purely statistical charts (use statistical-charts), hillshade or DEM relief (terrain-relief), or 2.5D/3D scenes (multidimensional-visualization)."
---

# Scientific Cartography

Maps are arguments about space. This skill owns every spatial assumption a figure makes: source CRS, analysis CRS, display projection, layer order, registration, boundaries, scale and furniture. It does not own chart grammar. Bars, violins, Taylor diagrams and Hovmöller plots belong to `statistical-charts`, which is domain-neutral and must never carry latitude, longitude or projection assumptions. When a plate combines a map with charts, this skill governs the map panel and `scientific-layout` composes the plate.

**Design gate.** A map is rendered inside `DesignSession("cartography", ...)` so
land, water, boundary, graticule, thematic cmap and annotation ink all come from
the preset tokens. Do not paste map hex values from an example: read
`session.tokens.map` and `session.tokens.ink`. The thematic layer uses the
preset's sequential/diverging/terrain role, never `jet` or an arbitrary local
cmap. The session audits the live map (including the GeoAxes background) and
the PNG/PDF/SVG artifacts; a failed STRICT delivery is quarantined.

## When to use

Use this skill when any of the following is true:

- The request names coordinates, a CRS, a boundary file, a raster or a NetCDF field.
- The figure must show a spatial distribution: choropleth, station field, land cover, climate normals, anomaly raster.
- The figure needs geographic context: a locator inset, graticule, scale bar, study-area box, or a multi-region plate.
- An existing map must be reviewed for projection choice, CRS misuse, boundary provenance or misleading scale.
- The request uses 地图, 专题图, 空间分布, 行政区, 流域, 投影, 经纬度, 比例尺 or 指北针.

Route elsewhere:

| Request | Route | Reason |
|---|---|---|
| Histogram, box plot, time series, regression, correlation matrix | `statistical-charts` | no spatial dimension; domain-neutral grammar |
| Hovmöller or latitude–time section | `statistical-charts` | space–time chart, not a projected map |
| Hillshade, slope, aspect, hypsometric relief | `terrain-relief` | relief-specific encoding and vertical-exaggeration rules |
| 3D surface, volume, point cloud, 2.5D block diagram | `multidimensional-visualization` | third dimension is the subject |
| Map + chart composite plate | this skill + `scientific-layout` | map panel follows cartography; plate follows layout |
| Boundary dispute or naming dispute | this skill + `references/data-integrity.md` | policy must be explicit and sourced |

## Workflow

1. **State the map claim.** Classify the map as thematic (values per unit), reference (where things are) or locator (where the study area sits). Fix the extent in longitude/latitude, the final print width in millimetres and the decision the map supports. Record all three in the sidecar.
2. **Inventory layers and CRS.** For every layer record: format, geometry or grid, source CRS/EPSG, units, licence and resolution. Read real files with `gsvi.realdata`; use `gsvi.data.synthetic_geography()` for the bundled fictional island. Do not download data inside an example or a figure script.
3. **Choose the CRS triple.** Source CRS is where the data came from; analysis CRS is where measurement happens; display CRS is the map projection on the page. They are often different. Never measure area in EPSG:4326 or EPSG:3857.

   ```python
   import geopandas as gpd
   from pyproj import Geod

   frame = gpd.read_file("data/real/study_area.gpkg")  # obtained by you, not by this script
   frame = frame.to_crs("EPSG:8857")                   # analysis CRS: Equal Earth, equal-area
   areas_km2 = frame.area / 1e6                        # valid only after an equal-area reprojection

   geod = Geod(ellps="WGS84")
   _, _, metres = geod.inv(11.2, 46.1, 9.4, 44.8)      # geodesic distance on the ellipsoid
   ```

4. **Fix extent and class breaks before drawing.** Extent covers the data plus context, not the arbitrary file bounds. Choose class breaks (quantile, equal interval, Fisher–Jenks, or manual thresholds), class count 4–7 and palette role. Do not let the renderer re-bin on every run.
5. **Prepare geometry at the target scale.** Clip to the extent, repair invalid geometry, and simplify in the analysis CRS with a Douglas–Peucker tolerance of at most 0.15 mm at final print size (0.15 mm × scale denominator: about 300 m at 1:2,000,000). Keep the unsimplified source for measurement.
6. **Draw base layers with the preset tokens.** Inside the `DesignSession`, use
   `session.tokens.map` for land, water, boundary and graticule, and
   `session.tokens.ink` for annotation. Ocean/water fill first, land above it,
   coast and hydrography next, administrative boundaries before the thematic
   layer. Keep boundaries subordinate to data.
7. **Draw the thematic layer with the preset role.** Use
   `session.tokens.role_cmap("sequential" | "diverging" | "terrain")`.
   Sequential for magnitude, diverging centred on 0 or a stated reference,
   qualitative for land cover, terrain only for elevation. Mask nodata; use
   alpha 0.65–0.80 over a basemap only when boundaries must remain visible.
   Label the colourbar or legend with variable and units.
8. **Add furniture.** A scale bar only on true ground width, a north arrow only on a north-up map, a graticule with intervals matched to scale, a locator inset of 20–30% of the parent axes (never more than 30%), and one shared legend per plate when classes are identical. See `references/map-furniture.md`.
9. **Compose multi-region plates.** Use identical extent, projection parameters, class breaks and palette across panels; one shared legend; panel letters per `scientific-layout`. If panels deliberately use different scales, state "scale varies" and put a scale bar on each panel.
10. **Render, inspect, record.** Save with `session.save(...)` so the
    `.meta.json`, `.qa.json` and `.design-qa.json` sidecars are written. Open
    the PNG at final print size, check greyscale and deuteranopia, then run
    `gsvi qa` and `gsvi design audit`. A code inspection alone is not
    acceptance.

A complete synthetic map (no network access):

```python
import cartopy.crs as ccrs
from gsvi import cartography as gc
from gsvi.data import synth_precip_field, synthetic_geography
from gsvi.design import DesignSession

geo = synthetic_geography()                 # fictional island, provinces, rivers, lakes
lon, lat, precip, field_meta = synth_precip_field()   # synthetic field, mm yr-1
# Every synthetic map carries a visible note, not only a sidecar field.
NOTE = "Synthetic geography for method demonstration; not a real place."

projection = ccrs.AlbersEqualArea(
    central_longitude=5.0, central_latitude=45.0,
    standard_parallels=(41.7, 48.3),        # one-sixth inset from 40°N and 50°N
)

with DesignSession("cartography", level="strict") as session:
    tokens = session.tokens
    fig = session.figure()
    ax = fig.add_subplot(1, 1, 1, projection=projection)
    ax.set_extent([0, 10, 40, 50], crs=ccrs.PlateCarree())
    ax.set_facecolor(tokens.map["water"])
    ax.add_geometries([geo["land"]], ccrs.PlateCarree(),
                      facecolor=tokens.map["land"],
                      edgecolor=tokens.map["boundary"],
                      linewidth=0.6, zorder=1)
    ax.add_geometries([p["geometry"] for p in geo["provinces"]],
                      ccrs.PlateCarree(), facecolor="none",
                      edgecolor=tokens.map["boundary"], linewidth=0.4, zorder=2)
    ax.add_geometries(geo["rivers"], ccrs.PlateCarree(), facecolor="none",
                      edgecolor=tokens.map["highlight"], linewidth=0.5, zorder=2.5)
    mesh = ax.pcolormesh(lon, lat, precip, transform=ccrs.PlateCarree(),
                         cmap=tokens.role_cmap("sequential"), shading="auto",
                         alpha=0.75, zorder=3)
    session.colorbar(fig, mesh, ax, label=r"Annual precipitation (mm yr$^{-1}$)")
    gl = ax.gridlines(draw_labels=True, xlocs=range(0, 11, 2),
                      ylocs=range(40, 51, 2), linewidth=0.3,
                      color=tokens.map["graticule"], linestyle="--")
    gl.top_labels = False
    gl.right_labels = False
    gc.scale_bar(ax, length_km=200, location=(0.06, 0.05))  # approximate; conic scale varies
    # No north arrow: Albers convergence is ~7° across this 10° sheet;
    # the graticule carries orientation. See references/map-furniture.md.
    ax.text(0.06, 0.13, NOTE, transform=ax.transAxes, ha="left", va="bottom",
            fontsize=6.5, color=tokens.ink["secondary"])
    session.save(
        fig, "out/island_precip", formats=("png", "pdf"),
        meta={"title": "Synthetic island annual precipitation",
              "scale": "bar approximate; conic scale varies across the sheet",
              "data": {"synthetic": True, "generator": "synth_precip_field",
                       "seed": field_meta["seed"], "units": field_meta["units"],
                       "note": NOTE}},
    )
```

## Decision rules

### Projection by extent and purpose

| Extent / purpose | Display projection | Cartopy class | EPSG example |
|---|---|---|---|
| Global, area or pattern | Equal Earth (equal-area) | `ccrs.EqualEarth()` | 8857 |
| Global, general reference | Robinson (compromise) | `ccrs.Robinson()` | ESRI:54030 |
| Continent / mid-latitude, thematic area | Albers Equal Area | `ccrs.AlbersEqualArea(...)` | 5070 (CONUS) |
| Mid-latitude, shape or navigation | Lambert Conformal | `ccrs.LambertConformal(...)` | 2154 (France) |
| Local, within one UTM zone | UTM | `ccrs.UTM(zone=33)` | 32633 / 32733 |
| Polar | Polar Stereographic | `ccrs.NorthPolarStereo()` | 3413 / 3031 |
| Web tiles, interactive | Web Mercator (display only) | `ccrs.epsg(3857)` | 3857 |

Never use Web Mercator for area, distance or global comparison. Its area inflation is sec²(latitude): ×2.0 at 45°, ×4.0 at 60°, ×14.9 at 75°, ×33.2 at 80°. Never use plate carrée (unprojected lon/lat) as a publication display projection except for a small, near-equatorial extent or a gridded field whose distortion is stated.

### Measurement CRS roles

| Quantity | Correct CRS / method | Wrong method |
|---|---|---|
| Area, density, choropleth | Equal-area projection (Equal Earth, Albers, LAEA) | EPSG:4326 degrees, EPSG:3857 |
| Point-to-point distance | Geodesic on the ellipsoid (`pyproj.Geod`) | Pythagorean distance in lon/lat |
| Buffer, corridor width | Local projected CRS (UTM, state plane) | Degrees or Web Mercator |
| Bearing, angle, shape | Conformal projection (Lambert, UTM, stereographic) | Equal-area projection for local angles |
| Direction/phase field | Cyclic palette on the display projection | Rainbow or a sequential ramp |

All three CRS roles (source, analysis, display) and the datum must be recorded. "Projection: standard" is not a record.

### Layer order and visual weight

Canonical layer stack (source of truth: `references/layers-and-hierarchy.md`): ocean → land → coast → rivers/lakes → administrative boundaries → thematic raster → graticule → labels → scale bar, north arrow, legend, inset. The zorder column below governs paint order: lower values paint first, so the graticule sits below labels.

| Layer | zorder | Weight |
|---|---|---|
| Ocean / axes background | 0 | `#dce8ee`, flat |
| Land | 1 | `#f2efe9`, no shadow |
| Coastline | 1.2 | `#8c8c8c`, 0.5–0.7 pt |
| Rivers / lakes | 2–2.5 | 0.4–0.6 pt; lakes filled water colour |
| Administrative boundaries | 2–3 | `#8c8c8c`, 0.3–0.5 pt, dashed if subordinate |
| Thematic raster | 3 | alpha 0.65–0.80 over basemap |
| Graticule | 4–5 | 0.3–0.4 pt, alpha ≤ 0.6 |
| Labels | 5–6 | 7–9 pt, halo when over raster |
| Furniture | 10+ | see `references/map-furniture.md` |

The thematic layer must dominate. If a boundary is darker than the data, lighten the boundary, not the data. Boundaries come from an authoritative file or are omitted; hand-drawn administrative lines are prohibited (see `references/data-integrity.md`). Legal inversion: draw the graticule below the thematic raster when labels are dense; state the choice in the sidecar.

### Thematic classification

| Data | Palette role | Classes | Rule |
|---|---|---|---|
| Continuous magnitude | sequential (`gsvi-monsoon`, `batlow`, `viridis`) | 5–7 | monotonic lightness; one colourbar per plate |
| Signed anomaly | diverging (`gsvi-temperature`, `vik`, `RdBu`) | 7–11 | centre exactly on 0 or a stated reference |
| Nominal land cover | qualitative (`okabe-ito`; `gsvi-earth` only with direct labels or texture) | ≤ 8 | no interpolation; the analyser marks `gsvi-earth` FAIL on greyscale separation |
| Elevation | terrain (`gsvi-hypsometric`, `gsvi-bathymetry`) | 6–10 | not a sequential ramp; relief skills own hillshade |
| Direction / phase | cyclic (`gsvi-windrose`, `twilight`) | 8–12 | closes at the seam |

### Map or chart?

| Question | Map | Chart |
|---|---|---|
| Is there a CRS or lon/lat pair? | yes | no |
| Is the unit a polygon, pixel or station in space? | yes | no |
| Is the x-axis time or a category, not longitude? | no | yes |
| Does the reader need a scale bar or graticule? | yes | no |
| Would a projection change the conclusion? | yes | no |

If the answers split, split the figure: map panel here, chart panel in `statistical-charts`, composed by `scientific-layout`.

## Engine and tooling

| Job | Engine | Notes |
|---|---|---|
| Static publication map | Cartopy + Matplotlib | primary path; projections, features, exact typography |
| Atlas plate, graticule lettering | PyGMT / GMT | only if GMT is installed; probe with `gsvi engines` |
| R-first project | tmap / ggspatial | export PDF/SVG for composition |
| Production atlas | QGIS | export clean PDF/SVG; record the project file |
| Vector/raster preparation | geopandas, shapely, rasterio, rioxarray, xarray, pyproj | reproject, clip, align, mask before plotting |
| Design tokens | `gsvi.presets`, `gsvi.palettes`, `gsvi.fonts` | `rc_context("cartography")`, palette ids, font stack |
| Furniture | `gsvi.cartography` | scale bar, north arrow, study-area box, locator inset |
| Export and QA | `gsvi.render.save_figure`, `gsvi.qa` | `.meta.json` + `.qa.json` sidecars |

Commands:

```bash
.venv/bin/python -m gsvi preset --name cartography --format rc
.venv/bin/python -m gsvi engines --capability maps
.venv/bin/python -m gsvi font-check --preset cartography --preview out/fonts.png
.venv/bin/python -m gsvi palette-analyze --id gsvi-monsoon --json
.venv/bin/python -m gsvi qa out/island_precip.png --json-out out/island_precip.cli-qa.json
```

Data loading is local only: `gsvi.realdata.read_vector` (SHP/GeoJSON/GPKG), `read_raster` (GeoTIFF), `read_netcdf` (NetCDF), `read_hgt` (local SRTM tile). The toolkit ships no download helpers on purpose.

## Quality gates

| Gate | Pass condition | Evidence |
|---|---|---|
| Projection stated | display projection and parameters recorded | `.meta.json`, caption |
| CRS roles | source, analysis, display all recorded | sidecar |
| Measurement | area from equal-area; distance geodesic | analysis snippet or test |
| Registration | raster grids aligned within 0.01 cell; vector inside footprint; no datum mismatch | bounds printout |
| Layer hierarchy | thematic layer dominates; boundaries ≤ 0.6 pt; graticule ≤ 0.4 pt | visual inspection |
| Scale | bar on true ground width, or explicit "scale varies" / nominal latitude | bar length check |
| North arrow | only when north-up; absent or rotated on oblique/polar maps | visual inspection |
| Legend | one shared legend per plate; units and breaks stated | visual inspection |
| Palette | chosen id passes `palette-analyze`; `gsvi-earth` needs labels/texture or replacement | analyser JSON |
| Boundaries | authoritative source and date; disputed-boundary policy stated | sidecar/caption |
| Synthetic maps | fictional note on the figure and in the sidecar | caption text |
| Render QA | `save_figure` QA and `gsvi qa` output checks PASS; CONDITIONAL_PASS has a written reason; FAIL blocks | `.qa.json` |
| Visual QA | checked at final print size, greyscale and deuteranopia | reviewer note |

Structural QA cannot prove a map is scientifically correct. It can only prove the absence of structural defects; boundary provenance and projection honesty remain human checks.

## References

- `references/projections.md` — projection families, EPSG examples, the source/analysis/display CRS workflow, geodesic area checks, antimeridian and pole failure modes.
- `references/layers-and-hierarchy.md` — canonical layer stack, zorder and weights, vector/raster registration, SHP/GeoJSON/GPKG/GeoTIFF/NetCDF handling, shared legends for multi-region plates.
- `references/map-furniture.md` — scale-bar ground-width math, north-arrow validity, graticule intervals, locator insets, legend and caption rules, placement recipes.
- `references/data-integrity.md` — authoritative boundary hierarchy, disputed-boundary policy, the synthetic-island rule, provenance fields, forgery red flags.

Repository examples (run commands live in each module docstring):

- `examples/cartography/` — thematic island maps, layer stacks, furniture and multi-panel plates built from `gsvi.data.synthetic_geography`; `03_dem.py` and `04_hillshade_slope.py` are cartography-with-relief-basemap demos on `synth_dem`, while hillshade and slope analysis proper is owned by `terrain-relief`.
- `examples/bad-practices/` — deliberately misleading maps for contrast; never copy their settings.
- `examples/terrain/` — relief examples owned by `terrain-relief`.

Design tokens: `design-presets/cartography.yaml`, `palettes/catalog.yaml`, `DESIGN_SYSTEM.md`. Data policy: `data/README.md`.
