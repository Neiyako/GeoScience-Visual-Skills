# Engine Selection

> The engine follows the scientific task. No default is universal.
> Live installation status: `.venv/bin/python -m gsvi engines --json`.
> The registry is `tools/gsvi/engine_registry.yaml`.

## 1. Decision flow

```
Is the output a static publication figure?
├── yes → Is the data spatial (CRS / map)?
│        ├── yes → maps + raster → Cartopy/Matplotlib, PyGMT, R tmap, QGIS/GMT
│        │         3D terrain   → PyVista, rayshader, Blender
│        └── no  → Matplotlib (+Seaborn), R ggplot2, ProPlot
└── no  → Is it interactive or web?
         ├── yes → Plotly, Altair/Vega-Lite, Observable Plot, deck.gl/MapLibre
         └── no  → Is it volumetric / point cloud / 3D?
                  ├── yes → PyVista, ParaView, Open3D, Three.js/Cesium
                  └── no  → animation → Matplotlib/Pillow, Plotly, Three.js
```

## 2. Capability matrix (abridged)

| Engine | 2D | Statistical | Maps | Gradients | 3D | Static export |
|---|---|---|---|---|---|---|
| Matplotlib | ●●● | ●● | ○ (with Cartopy) | ●●● | ○ | PNG/PDF/SVG/EPS/TIFF |
| Seaborn | ●●● | ●●● | ○ | ●● | – | via Matplotlib |
| Plotly | ●●● | ●● | ○ | ●●● | ●● | HTML/PNG (Kaleido) |
| Altair / Vega-Lite | ●●● | ●● | ○ | ●● | – | HTML/SVG/PNG |
| Datashader | ●●● | ●● | ●● | ●●● | – | PNG/HTML |
| GeoPandas | ●● | ● | ●●● (data) | ● | – | via Matplotlib |
| Cartopy | ●● | ● | ●●● | ●● | – | PNG/PDF/SVG |
| PyGMT / GMT | ●●● | ● | ●●● | ●●● | ● | PNG/PDF/EPS |
| PyVista | ● | ● | ● | ●●● | ●●● | PNG/PDF/VTK |
| R ggplot2 | ●●● | ●●● | ●● (with sf) | ●●● | – | PNG/PDF/SVG/TIFF |
| R tmap | ●● | ● | ●●● | ●● | – | PNG/PDF/SVG/HTML |
| QGIS | ●● | ● | ●●● | ●● | ● | PNG/PDF/SVG |
| Three.js / Cesium | ● | – | ●● | ●● | ●●● | HTML/PNG |
| ParaView / Blender | ● | – | ● | ●●● | ●●● | PNG/MP4/VTK |

Legend: ●●● strong native support, ●● workable, ● limited, – not applicable.

## 3. Rules by task

### Static journal figure, statistical
- **Matplotlib** for exact control, **Seaborn** for quick statistical layers,
  **R ggplot2** if the analysis lives in R.
- Avoid Plotly/Altair for final print unless you have verified static export,
  fonts and vector fidelity.

### Static map
- **Cartopy + Matplotlib** for Python-native, reproducible regional maps.
- **PyGMT/GMT** when graticules, contour typography and map furniture matter
  most; requires the GMT binary.
- **R tmap/ggspatial** if the project is R-first.
- **QGIS/GMT** for production atlas layouts; export a clean PDF/SVG.

### Dense point data
- **Datashader** (millions of points) or **Hexbin/2D histogram** (Matplotlib)
  rather than overplotted scatter.
- **deck.gl** for interactive browser exploration.

### Volumetric / 3D
- **PyVista** for reproducible Python 3D surfaces, volumes and isosurfaces.
- **ParaView** for very large volumes and complex transfer functions.
- **Blender** for final lighting/hero renders; keep the scene file and a
  data-driven export (glTF/OBJ) for provenance.
- **Three.js/Cesium** only when the deliverable is a web experience.

### Terrain
- **Matplotlib + LightSource** for 2.5D maps and print relief.
- **PyVista** for 3D DEM meshes.
- **rayshader** for raytraced relief in R; **Blender** only with explicit VE.

### Animation
- **Matplotlib + PillowWriter** for deterministic GIFs without ffmpeg.
- **Plotly** for interactive time sliders.
- **PyVista** for 3D animation frames; **ParaView** for large volumes.

## 4. Composition patterns

These are explicitly supported and encouraged:

1. `geopandas` (reproject/clip) → `cartopy` (projection) → `matplotlib`
   (layout/typography) → PNG/PDF.
2. `xarray` (NetCDF) → `rioxarray` (CRS) → `pyvista` (3D field) →
   `blender` (optional lighting) → PNG.
3. `pandas` → `seaborn` (statistical layer) → `matplotlib` (final panel
   composition) → QA.
4. `matplotlib` 2D maps + `pyvista` 3D inset → `scientific-layout` composition.
5. `QGIS`/`GMT` map plate → `matplotlib`/Illustrator-style annotation layer →
   PDF.

Do not switch engines mid-figure without a reason recorded in the sidecar.

## 5. Honesty rules

- Report the engine and version in `.meta.json`.
- Do not claim a capability the registry marks `none` or `limited`.
- If an engine is missing, say so and offer the closest available alternative;
  do not silently substitute a different visual grammar.
- 3D is not a quality upgrade. Use it only when the third dimension is a real
  dependent variable and occlusion is manageable.
- Web/interactive outputs are not a substitute for a reproducible static figure
  in a paper; provide both when needed.

## 6. Current environment (probed)

This machine has Python 3.13 with Matplotlib, Seaborn, Plotly, GeoPandas,
Cartopy, Rasterio, rioxarray, xarray, PyVista and scikit-image installed.
R, GMT, QGIS, GRASS, SAGA, ParaView and Blender are **not** installed; the
registry reports them as `missing` and the examples do not depend on them.
Re-run `gsvi engines --json` for the live list.

## 7. Recommended path for this machine

Given the probed environment, the default production path is the pure Python
stack, with no optional engine installed:

| Task | Path |
|---|---|
| Statistical / panel figures | pandas → matplotlib (preset typography) → `save_figure` |
| Regional maps | GeoPandas (clip/reproject) → Cartopy (Albers/Plate Carree) → matplotlib |
| Terrain and 3D fields | xarray/rasterio → PyVista (offscreen) → `save_pyvista` |
| Real-data validation | `gsvi.realdata` + cached files, provenance in `.meta.json` |

R, GMT, QGIS, GRASS, SAGA, ParaView and Blender remain optional. Install one
only when a concrete deliverable needs it (for example, a GMT map plate with a
journal template, or Blender lighting for a 3D scene); record the version and
the reason in the figure sidecar. Do not install an engine just to appear
capable — `gsvi engines` reports `missing` honestly.

## 8. Status chain (V2)

Registration is not verification. Every engine now has five distinct states:

| State | Meaning | How it is established |
|---|---|---|
| registered | present in `engine_registry.yaml` | registry load |
| installed | package or binary detectable | import / `which` probe |
| executable | runtime can start it | deep probe |
| verified | a real artefact was produced in this process | `probe_render()` |
| applicable | capability matches the requested task | `tasks_for()` + `select_engine()` |

```bash
.venv/bin/python -m gsvi verify-engine matplotlib --status
.venv/bin/python -m gsvi verify-engine pyvista
.venv/bin/python -m gsvi engines --capability map --available
```

Rules:

- Never write "supported" because an engine is registered. Write
  "registered but not installed" or "verified by a probe in this environment".
- `probe_render()` only verifies Matplotlib, Seaborn, Plotly, PyVista, Cartopy
  and GeoPandas. Other engines return `NOT_RUN` by design, not `PASS`.
- Verification is per process: a new process must probe again. Do not cache a
  `verified` claim in the repository.
- A probe that cannot run because of a missing optional package is reported as
  `NOT_RUN` with the reason; it is not silently skipped and passed.
