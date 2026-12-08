---
name: terrain-relief
description: Creates shaded-relief and DEM-derived terrain figures — hillshade, hypsometric tinting, slope, aspect, contours, TRI/TPI, terrain profiles, ridge/valley emphasis, 2.5D and PyVista 3D. Applies when a figure involves a digital elevation model, shaded relief, terrain analysis, vertical exaggeration or landform interpretation, including 地形、晕渲、山体阴影、坡度、坡向、等高线、高程分层设色、地形剖面、立体地形. Covers CRS and vertical units, latitude- and resolution-dependent z-factor, multi-directional hillshade, blend modes and alpha ranges, subdued versus dominant relief, lighting consistency and QA. All examples use synthetic DEMs; the island is fictional.
---

# Terrain and Relief Visualization

This skill owns the relief-specific layer: how a DEM becomes hillshade, hypsometric tint, slope/aspect, contours, ruggedness/position indices, profiles and 2.5D or 3D terrain. It assumes spatial data (a raster grid, a CRS and vertical units). Domain-neutral statistical charts belong to `statistical-charts`; general map layers, boundaries and furniture belong to `scientific-cartography`; non-terrain volumes belong to `multidimensional-visualization`.

All worked examples use `gsvi.data.synth_dem()` — a deterministic synthetic surface. The island is fictional; never attach a real place name to a synthetic DEM.

**Design gate.** Render inside `DesignSession("terrain", level="strict")`. The
hypsometric ramp is the preset's `terrain` role, not a local `gsvi-hypsometric`
string; ink, background, furniture and type come from the tokens. The session
audits the live figure and the saved PNG/PDF/SVG and quarantines a failed STRICT
delivery. `save_figure` alone is not design evidence.

## When to use

Use this skill when the figure involves:

- a DEM, DSM or raster elevation/bathymetry surface;
- shaded relief, hillshade, 晕渲, 山体阴影;
- hypsometric tinting, 高程分层设色;
- slope and aspect, 坡度, 坡向;
- contours, 等高线;
- TRI, TPI, ruggedness, 地形起伏度, 地形位置指数;
- terrain profiles, 地形剖面;
- ridge/valley emphasis, curvature, 山脊, 山谷;
- 2.5D or 3D terrain, 立体地形, vertical exaggeration.

Do not use it when:

- the chart has no spatial raster (distribution, time series, correlation) → `statistical-charts`;
- the task is a thematic map without relief → `scientific-cartography`;
- the 3D object is not terrain (volume, isosurface, point cloud) → `multidimensional-visualization`;
- the question is palette selection only → `color-intelligence`.

## Workflow

1. **Audit the DEM.** Record CRS/EPSG, grid shape, pixel size, vertical units and datum, nodata value, value range, source and licence. If the CRS is missing, stop: a DEM without a CRS cannot support metric analysis. Synthetic input: `elev, extent, meta = synth_dem(shape=(600, 600), seed=7)` (metres; extent in lon/lat).
2. **Choose the relief role.** Dominant (landform is the message), shared (relief is context) or subdued (weather/thematic raster is the message). This decides tint, alpha and hillshade mode before rendering.
3. **Normalise geometry.** For slope, aspect, TRI and TPI, use a metric CRS (projected metres) or convert each grid axis to metres per row/column. Keep geographic coordinates for display only. Convert feet to metres; mask nodata before any gradient; never smooth across coastlines or data voids.
4. **Build the relief layer.** Hypsometric tint from `gsvi-hypsometric` (land) or `gsvi-bathymetry` (below sea level); hillshade from `matplotlib.colors.LightSource`; multi-directional hillshade when orientation bias would mislead. See `references/hillshade.md`.
5. **Build analytic layers if needed.** Slope, aspect, contours, TRI/TPI, curvature/ridge-valley or a profile. Aspect is circular; TPI and curvature are zero-centred. See `references/terrain-metrics.md`.
6. **Blend and set alpha.** Use multiply for tinted relief; record alpha; keep one light direction; state any vertical exaggeration. See `references/blending.md`.
7. **Add only necessary furniture.** Elevation colorbar with units (m), scale bar and north arrow per `scientific-cartography`; a profile panel needs A–A′ endpoints. Do not add a hillshade colorbar.
8. **Render, inspect and QA.** Use preset `terrain` inside a `DesignSession`;
   `session.save(...)` writes `.meta.json`, `.qa.json` and `.design-qa.json`,
   then run `gsvi qa` and `gsvi design audit`, and open the PNG at final print
   size.

### Minimal synthetic relief render

```python
import numpy as np
from matplotlib.colors import LightSource, Normalize

from gsvi.data import synth_dem
from gsvi.design import DesignSession

elev, extent, meta = synth_dem(shape=(600, 600), seed=7)
# Raster convention for this figure: row 0 = northern edge (LightSource's
# assumption). A real DEM from rasterio is normally north-up; flip a south-up
# array with np.flipud before this point.
lat_mid = (extent[2] + extent[3]) / 2
dy_m = 110540 * (extent[3] - extent[2]) / elev.shape[0]
dx_m = 111320 * np.cos(np.deg2rad(lat_mid)) * (extent[1] - extent[0]) / elev.shape[1]

ls = LightSource(azdeg=315, altdeg=45)
hs = ls.hillshade(elev, vert_exag=2.0, dx=dx_m, dy=dy_m)
alpha = 0.45

with DesignSession("terrain", level="strict") as session:
    tint = session.tokens.role_cmap("terrain")(
        Normalize(elev.min(), elev.max())(elev))[..., :3]
    rgb = tint * (1.0 - alpha + alpha * hs[..., None])
    fig, ax = session.subplots()
    ax.imshow(rgb, extent=extent, origin="upper")
    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°N)")
    ax.set_title("Synthetic relief (fictional island)")
    session.save(fig, "out/relief_demo", formats=("png", "pdf"),
                 meta={"title": "Synthetic relief (fictional island)", "data": meta})
```

`LightSource` assumes row 0 is the northern edge; flip a south-up array before computing. The z-factor 2.0 is a stated visual exaggeration, not a physical value.

## Decision rules

### Relief role

| Role | Tint | Hillshade | Alpha | Saturation | Typical use |
|---|---|---|---|---|---|
| Dominant | continuous hypsometric | single 315°/45° | 0.50–0.60 | full | landform/geomorphology plate; relief is the result |
| Shared | continuous hypsometric | single or 4-way | 0.35–0.55 | 90–100% | general terrain map with rivers and labels |
| Subdued | neutral grey or desaturated hypsometric | 4-way or soft single | 0.20–0.40 | 40–70% desaturated | weather, precipitation, temperature or thematic raster on top |
| Analytical | none (monochrome) | single or multi | 1.0 (grey) | 0 | slope/TRI/landform interpretation where tint would compete |

Relief never uses the same alpha as the thematic layer. If the overlay is the message, keep relief at or below 0.4 and reduce its saturation; if the landform is the message, keep the overlay thin or absent.

### DEM, CRS and vertical units

| Check | Rule |
|---|---|
| CRS | must be defined; record the EPSG; use a metric CRS for slope/TRI/TPI; geographic is display-only with per-axis metre spacing |
| Vertical units | metres for all metrics; convert feet (`×0.3048`) before gradients; state the vertical datum when known |
| Nodata | mask before any gradient or hillshade; never hillshade a filled void; report the finite fraction |
| Grid orientation | north-up (row 0 = north); a north-up `rasterio` transform has `transform.e < 0`; flip south-up arrays |
| Resolution | record pixel size; do not compare slope/TRI/TPI across resolutions without resampling |
| Provenance | source, version, licence and synthetic flag in the sidecar; synthetic DEMs carry the fictional note |

### Hillshade defaults and z-factor

| Parameter | Default | Allowed / typical | Notes |
|---|---|---|---|
| azimuth | 315° (NW) | 270–360° | NW light is the cartographic convention; record it |
| altitude | 45° | 30–65° | 30–35° accents subtle relief; 55–65° calms high mountains |
| z-factor | 1.0 physical | 1.5–3.0 typical; 3–5 for coarse or low relief | any non-1 value is vertical exaggeration and must be reported |
| fraction | 1.0 | 0.8–1.2 | contrast stretch; clips at 0/1 when > 1; not a substitute for z |
| nodata | masked | — | mask before gradients; never hillshade a filled void |

**Latitude.** A geographic grid measures horizontal distance in degrees, not metres. Either convert each axis to metres (`dx_m = 111320·cos(lat)·Δlon`, `dy_m = 110540·Δlat`) and use `vert_exag = VE`, or, if passing degrees, set `vert_exag = VE / (111320·cos(lat))` for elevations in metres. At 45° the base factor is 1.27×10⁻⁵ per metre; at 60° it is 1.80×10⁻⁵. Using z = 1 on a degree grid saturates the hillshade. For maps spanning more than about 5–10° of latitude, reproject to a metric CRS or compute dx per row.

**Resolution.** Coarser DEMs have gentler gradients; to hold apparent relief, z grows with pixel size. Starting visual z at 45° altitude: ≤10 m → 1.0–1.5; 30 m → 1.5–2.5; 90 m → 2.0–3.0; 250 m → 2.5–4.0; 500 m–1 km → 3.0–5.0. Verify at print size; terrain roughness and target scale dominate.

**Multi-directional.** Use four or eight azimuths at the same altitude when the analysis must not hide ridges or valleys parallel to one light direction: weighted mean of single-direction hillshades (Mark 1992), e.g. 225/270/315/360° with weights 0.2/0.2/0.3/0.3. It reduces directional bias and looks flatter; it is the right choice for analytical overlays and the wrong choice for a pictorial “sunlit” look. Do not mix single- and multi-directional panels without saying so.

### Metric encoding

| Surface variable | Units | Palette | Encoding rule |
|---|---|---|---|
| elevation | m | `gsvi-hypsometric`; `terrain` for coastal | continuous tint + colorbar; terrain palettes are exempt from sequential lightness rules |
| bathymetry | m | `gsvi-bathymetry` | reverse if depth is stored positive-down; break at sea level |
| slope | ° or % | `batlow`, `cividis` | sequential; label units; state the 3×3 kernel |
| aspect | ° clockwise from N | `twilight` (continuous) or `gsvi-windrose` (8 sectors) | cyclic only; flat cells masked; circular statistics |
| TRI | m | `batlow` | sequential; state Riley versus Wilson and the window |
| TPI / curvature | m / m⁻¹ | `vik` or `gsvi-anomaly` | diverging centred at 0; positive ridge, negative valley (state convention) |
| contours | m | ink colours | thin, muted, labelled; index contours heavier |
| profile | m versus km | ink | A–A′; state vertical exaggeration |

Never use a sequential palette for aspect, and never interpolate a qualitative palette. Rainbow/jet is prohibited (`DESIGN_SYSTEM.md`).

### Blend mode and alpha

| Mode | Effect | Use | Avoid |
|---|---|---|---|
| multiply + opacity | `out = (1−α)·tint + α·(tint × hs)`; preserves hue | default for hypsometric + hillshade; colorbar stays faithful | flat if α is too low; too dark if α > 0.60 |
| soft light (`shade_rgb(..., blend_mode="soft")`) | gentle contrast | subdued thematic backgrounds | weak on low-relief DEMs |
| overlay (`blend_mode="overlay"`) | strong contrast; saturation shifts | dominant pictorial relief | quantitative colorbars; clipped highlights |
| HSV (`blend_mode="hsv"`) | hillshade sets value; tint sets hue/sat | pictorial 2.5D | precise colour reading; dark hues crush |
| screen/lighten | lightens | dark backgrounds only | print on white; it fakes haze |

Alpha ranges and desaturation recipes are in `references/blending.md`. Keep one light direction per figure.

### 2.5D and 3D

| Question | Choice |
|---|---|
| Is exact elevation reading required? | 2D tint + contours + colorbar; perspective and occlusion hurt measurement |
| Is the goal an impression of landform shape in print? | 2.5D perspective drape with stated VE and viewpoint |
| Is z a real dependent variable with manageable occlusion? | 3D mesh with a vertical scale and stated VE |
| Is the comparison quantitative across regions? | 2D; 3D perspective makes areas and slopes incomparable |

- A plain hillshade or tinted relief map is **2D**; do not call it 2.5D merely because it looks plastic.
- A perspective drape or oblique block is **2.5D**; a mesh with a z-axis is **3D**. Both require a stated **vertical exaggeration (VE)** in the caption and the sidecar, e.g. “VE ×2”.
- VE = 1 is truthful geometry. Use 1.5–3 for most print relief; 3–5 only for low-relief plains with a note; > 5 is schematic and must not be measured.
- State the viewpoint (azimuth/elevation) for perspective views. Keep the light azimuth consistent with 2D panels.
- No fake cast shadows: hillshade includes local self-shadowing (negative illumination clamped to 0) but not ridge-to-ridge cast shadows. Do not add drop shadows, offset blurs or ray-traced shadows unless computed physically and labelled.

## Engine and tooling

| Job | Engine | Notes |
|---|---|---|
| read/write GeoTIFF, CRS, nodata | `rasterio` | `src.crs`, `src.transform`, `src.res`, `src.nodata`; never assume metres |
| CRS-aware arrays and reprojection | `rioxarray` + `xarray` | `xda.rio.crs`, `.rio.reproject()`, `.rio.write_nodata(np.nan)` |
| arrays, gradients, masks | `numpy` | `np.gradient`, `np.hypot`, `np.arctan2`; mask before compute |
| filters, TRI/TPI, smoothing | `scipy.ndimage` | `uniform_filter`, `gaussian_filter`, `laplace`, `map_coordinates` |
| hillshade and 2.5D | `matplotlib.colors.LightSource` | `hillshade()`, `shade_rgb()`; print-safe |
| 3D terrain mesh | `PyVista` | `pv.StructuredGrid`, off-screen `Plotter`; installed |
| map projection and furniture | `Cartopy` + `gsvi.cartography` | scale bar, north arrow, locator inset |
| alternatives | GMT, QGIS, R rayshader, Blender | not installed on this machine; do not depend on them in examples |

Commands:

```bash
.venv/bin/python -m gsvi preset --name terrain --format rc
.venv/bin/python -m gsvi palette-analyze --id gsvi-hypsometric --json
.venv/bin/python -m gsvi engines --capability 3d
.venv/bin/python -m gsvi qa out/relief_demo.png
```

## Quality gates

| Gate | Pass condition | Evidence |
|---|---|---|
| CRS and units | CRS present; vertical units and datum recorded; feet converted | `.meta.json` data block |
| DEM integrity | nodata masked; finite fraction reported; plausible min/max | audit print or sidecar |
| Hillshade | azimuth 315, altitude 45, z-factor and dx/dy recorded; z ≠ 1 stated as VE | sidecar `meta` |
| Lighting | one azimuth/altitude across panels and 3D; no fake cast shadows | visual + `meta` |
| Vertical exaggeration | stated in caption and sidecar for every 2.5D/3D view | caption + `meta.vertical_exaggeration` |
| Aspect | cyclic palette; flat cells masked; circular mean and R reported if summarised | figure + stats |
| Palettes | terrain palette verdict not FAIL; aspect cyclic; TPI diverging at 0 | `gsvi palette-analyze` |
| Render QA | `gsvi qa` verdict is PASS or a reasoned CONDITIONAL_PASS; never FAIL | `.qa.json` |
| Visual | open the PNG at final mm size; greyscale and deuteranopia checked; labels and units legible | reviewer note |
| Honesty | synthetic DEM labelled fictional; no real place name attached | caption and sidecar |

Verification commands: `.venv/bin/python -m gsvi qa out/relief_demo.png`; `.venv/bin/python -m gsvi palette-analyze --id twilight --json` (expects a cyclic-lightness warning; record the reason); `.venv/bin/python -m gsvi preset --name terrain --format rc`.

## References

- `references/hillshade.md` — reflectance formula, azimuth/altitude table, latitude- and resolution-dependent z-factor, multi-directional recipe, `LightSource` code and failure modes.
- `references/terrain-metrics.md` — slope/aspect equations and circular statistics, contours, TRI/TPI, curvature/ridge-valley, profile sampling, thresholds and a reporting table.
- `references/blending.md` — multiply/soft/overlay/HSV formulas, alpha and saturation ranges, subdued-versus-dominant decisions, lighting consistency, vertical exaggeration and fake-shadow rules.
- Repository examples: `examples/terrain/` (synthetic DEM gallery on the fictional island), `design-presets/terrain.yaml`, `palettes/catalog.yaml`. Do not create a local `examples/` directory inside this skill.
