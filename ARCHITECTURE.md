# GSVI Architecture and V2 Audit

> Audit date: 2026-12-05 · Baseline version: 0.1.0 · Repository: `GeoScience-Visual-Skills`
> Verdict vocabulary: PASS / CONDITIONAL_PASS / FAIL / INSUFFICIENT_EVIDENCE / NOT_RUN.
> `NOT_RUN` is not a pass.

## 1. Baseline (measured)

| Item | Result | Evidence |
|---|---|---|
| Unit tests, clean checkout | **PASS** | `138 passed in 3.95s` in a detached worktree at `b217fcb` |
| Unit tests, current working directory | **FAIL** | `137 passed, 1 failed`; `test_presets.py::test_twelve_presets_are_loadable` |
| Cause of local failure | environment artefact | `design-presets/atlas.yaml` is deliberately listed in `.gitignore` as a local research artefact; `list_presets()` scans the directory, so the local file makes the count 13 |
| Test collection | 138 tests / 12 files | `pytest --collect-only -q` |
| Full local gate | NOT_RUN in this audit | `tests/run_all.sh` regenerates every example and compares pixel baselines; it was not executed before changes |
| GeoBoundary repository audit | **PASS** | v0.6.0 clone at `317613f`; real SDK/fetch verified on 2026-12-05 |

The local preset failure is not a repository regression: a clean worktree passes 138/138.
It does expose a real design defect: preset enumeration depends on the contents of the
working directory instead of an explicit manifest. The V2 fix is to ignore files whose
`schema`/`id` is not part of the shipped registry, or to enumerate a manifest.

## 2. Current architecture

```mermaid
flowchart TD
    subgraph Docs["Documents"]
        README[README.md] --> DESIGN[DESIGN_SYSTEM.md]
        DESIGN --> SKILLIDX[SKILL_INDEX.md]
        SKILLIDX --> ENGINESEL[ENGINE_SELECTION.md]
        ENGINESEL --> REPORT[ENGINEERING_REPORT.md]
    end

    subgraph Skills["9 Claude Code Skills"]
        VD[visual-director] --> SC[statistical-charts]
        VD --> CART[scientific-cartography]
        CART --> TR[terrain-relief]
        CART --> MD[multidimensional-visualization]
        SC --> LAYOUT[scientific-layout]
        TR --> LAYOUT
        MD --> LAYOUT
        LAYOUT --> RQA[rendering-qa]
        COLOR[color-intelligence] -.-> SC
        COLOR -.-> CART
        TYPE[typography] -.-> LAYOUT
    end

    subgraph Config["Executable design tokens"]
        PRESET[design-presets/*.yaml]
        PAL[palettes/catalog.yaml]
        FONT[font discovery + fallback]
    end

    subgraph Core["tools/gsvi Python package"]
        PRESETS[presets.py] --> PRESET
        PALETTES[palettes.py] --> PAL
        FONTS[fonts.py] --> FONT
        GRAD[gradients.py]
        CART2[cartography.py]
        TERRAIN[terrain.py]
        ADV[advanced.py]
        DATA[data.py synthetic fixtures]
        REAL[realdata.py thin IO]
        RENDER[render.py save_figure/save_image/save_pyvista]
        QA[qa/ inspect_figure + inspect_image + inspect_pdf + aggregate]
        ENGINE[engines.py registry probe]
        REGRESS[regression.py dHash + SSIM]
        CLI[cli.py]
    end

    Skills --> Config
    Skills --> Core
    RENDER --> QA
    RENDER --> PRESETS
    RENDER --> FONTS
    CLI --> ENGINE
    CLI --> QA
    CLI --> REGRESS
```

### Layer responsibilities

| Layer | Implemented by | Does | Does not |
|---|---|---|---|
| Documents | 7 root Markdown files | Design rules, routing, engine matrix, acceptance report | Execute code |
| Skills | `skills/*/SKILL.md` + one-level `references/` | Decision workflows and handoff contracts for an agent | Render figures |
| Design tokens | `design-presets/*.yaml`, `palettes/catalog.yaml` | Executable rcParams / Plotly / ggplot2 / CSS / JSON tokens | Validate scientific meaning |
| Core library | `tools/gsvi/*.py` | Data fixtures, palettes, fonts, gradients, terrain math, cartography furniture, rendering, QA, regression | Provide geospatial data providers, scientific QA, figure planning |
| Examples / templates | `examples/`, `templates/` | 37 executable demonstrations with sidecars | Validate real scientific data |
| Tests / gate | `tests/test_*.py`, `tests/run_all.sh`, `baselines/` | Structural contracts, QA sidecars, export sizes, pixel regression | Prove scientific correctness |

### Key interfaces (as implemented)

- `gsvi.render.save_figure(fig, path, preset, formats, dpi, run_qa, meta)` writes PNG/PDF/SVG/TIFF,
  a `.meta.json` sidecar and **one** `.qa.json` report.
- `gsvi.render.save_pyvista(plotter, path, width, height, dpi, text_sizes_px)` saves an offscreen
  raster and merges raster checks into the same `.qa.json`.
- `gsvi.qa.aggregate(checks, context)` maps `Check(status ∈ pass|warn|fail|not_run)` to one verdict.
  `Check.category` already allows `scientific | visual | output`, but `aggregate()` does not
  separate categories, and no module generates real scientific checks.
- `gsvi.presets.load_preset()` resolves `extends` by deep merge and validates required blocks.
  `list_presets()` scans `design-presets/*.yaml` (defect 5.1).
- `gsvi.engines.detect()` reports `available | missing | runtime_only | unknown`; it does not
  distinguish installed → executable → verified → applicable to a task.
- `gsvi.realdata` exposes four thin loaders (`read_vector`, `write_vector`, `read_raster`,
  `read_netcdf`, `read_hgt`); there is no provider abstraction, CRS policy or provenance record.
- `gsvi.terrain` provides NumPy hillshade, slope/aspect, TRI, TPI, hypsometric tint,
  hillshade blending and profiles. It assumes lon/lat extent + shape, not a CRS-aware raster object.

## 3. Findings

### 3.1 Confirmed strengths

1. Deterministic synthetic fixtures with explicit "synthetic" metadata.
2. Honest engine probing; missing engines are not advertised as available.
3. Real five-state verdict vocabulary; `NOT_RUN ≠ PASS` is enforced by `aggregate()`.
4. Physical-size export checks (`files_mm`) and pixel regression are already wired into the gate.
5. Executable presets with `extends` deep merge and four export adapters.
6. 138 unit tests pass on a clean checkout; the real-data gallery has provenance in
   `data/real/SOURCES.json`.

### 3.2 Defects and architectural bottlenecks

| # | Severity | Finding | Evidence | V2 action |
|---|---|---|---|---|
| 5.1 | important | Preset enumeration is directory-scan based; an ignored local file breaks the 12-preset contract | local `137 passed, 1 failed` vs clean `138 passed` | enumerate shipped presets / validate id against known set |
| 5.2 | important | QA categories are not separated in aggregation or output | `aggregate()` sums all categories; `save_figure` writes one report | split Scientific QA and Visual QA reports, merge for compatibility |
| 5.3 | important | No scientific checks exist: data shape, missingness, units, CRS, projection, statistics | `inspect_figure` "scientific.*" checks are really label/colorbar checks | new `gsvi.qa.scientific` module |
| 5.4 | important | Visual QA has no CVD/greyscale/contrast/legend-occlusion/panel-spacing/canvas-ratio checks | `inspect_image` covers ink, blank bands, tonal contrast only | new `gsvi.qa.visual` module |
| 5.5 | important | No structured Figure Plan; `visual-director` is prose-only | no plan object or `figure-plan.json` | new `gsvi.plan` with dataclass + rules |
| 5.6 | moderate | Engine status lacks executable/verified/applicable levels and a uniform adapter | `engines.detect()` only probes import/binary | extend registry + adapter status |
| 5.7 | important | Geography is thin IO; no CRS policy, geometry validity, clipping, boundary provenance | `realdata.py` is 66 lines of one-liners | new `gsvi.geodata` providers |
| 5.8 | important | No data-source registry, cache policy, checksum or provenance tracking | downloads live in `scripts/fetch_real_data.py` only | new `gsvi.datasources` |
| 5.9 | moderate | Statistical catalogue is far smaller than the V2 target | `advanced.py` has only Taylor, target, Hovmöller | add statcharts module incrementally |
| 5.10 | moderate | No climate/ERA5 workflow (time/level/units/anomaly/trend) | no xarray workflow module | new `gsvi.climate` |
| 5.11 | moderate | Metadata lacks dependency versions, data hashes, processing steps | `save_figure` sidecar has preset/dpi/files only | extend sidecar schema |
| 5.12 | moderate | CI matrix is Ubuntu + macOS only | `.github/workflows/ci.yml` | add Windows |
| 5.13 | moderate | GeoBoundary had no audited interface | initial remote audit failed; later cloned and real fetch verified | adapter + real integration; officiality still `NOT_RUN` |

### 3.3 Known but intentional limits (do not "fix" by faking)

- The bundled island and provinces are fictional; the real-data province lines are
  Natural Earth illustrative boundaries, **not** Chinese official administrative boundaries.
- Structure QA cannot prove scientific conclusions.
- R/GMT/QGIS/GRASS/SAGA/ParaView/Blender are not installed and must stay `missing` until probed.
- The four journal-inspired palettes are transcription references with unknown licensing.

## 4. V2 target architecture

```mermaid
flowchart LR
    subgraph Input["Input & understanding"]
        DATA[CSV / NetCDF / GeoTIFF / SHP / GPKG / Zarr]
        PLAN[Figure Plan<br/>question → data → statistics → chart → engine → output]
    end

    subgraph Providers["Data providers"]
        VEC[Vector Provider<br/>SHP GeoJSON GPKG Parquet FlatGeobuf]
        RAS[Raster Provider<br/>GeoTIFF COG NetCDF GRIB HDF5 Zarr]
        BND[Boundary Provider<br/>official provenance gate]
        HYD[Hydrography / Infrastructure]
        GB[GeoBoundary Adapter<br/>optional, capability-gated]
        REG[Data Source Registry<br/>licence + version + cache + checksum]
    end

    subgraph Render["Rendering"]
        ADAPT[Engine Adapter<br/>registered → installed → executable → verified → applicable]
        GRAD[Gradient system]
        DESIGN[Four visual systems<br/>Cute / Academic / Nature-Science / Modern Data]
        OUT[save_figure / save_pyvista / save_animation]
    end

    subgraph QA["Two independent QA systems"]
        SQA[Scientific QA<br/>data · statistics · geoscience]
        VQA[Visual QA<br/>hierarchy · type · contrast · CVD · layout · journal]
    end

    DATA --> PLAN
    PLAN --> VEC & RAS & BND & HYD & GB & REG
    PLAN --> ADAPT
    ADAPT --> DESIGN --> GRAD --> OUT
    OUT --> SQA
    OUT --> VQA
    SQA --> MERGE[scientific-qa.json]
    VQA --> MERGE2[visual-qa.json]
```

### Design rules for V2

1. **Two QA systems, one vocabulary.** `Check(category ∈ scientific|visual|output)` stays.
   Scientific and visual reports are written separately (`<stem>.scientific-qa.json`,
   `<stem>.visual-qa.json`) and merged into `<stem>.qa.json` for backward compatibility.
   The merged verdict is the **worse** of the two.
2. **No science by default.** A scientific check that cannot inspect the data returns
   `not_run` (→ `INSUFFICIENT_EVIDENCE`), never `pass`.
3. **Providers return evidence.** Every vector/raster load records CRS, geometry validity,
   resolution, nodata, source path, and a SHA-256 checksum.
4. **Boundary provenance gate.** A boundary layer carries `official: true|false|unknown` and
   `publisher`, `version`, `scale`, `license`. Plotting an unofficial boundary is allowed only
   with a visible label and a `CONDITIONAL_PASS` QA note.
5. **Engine honesty.** Status is a chain: `registered` → `installed` → `executable` →
   `verified` (a probe actually rendered) → `applicable(task)`. Only `verified` can be claimed
   in metadata; `installed` alone is not "tested".
6. **Figure Plan is data, not prose.** `FigurePlan.to_dict()` is serialised next to every
   output and is the handoff between `visual-director` and rendering.
7. **Light dependencies.** Core stays NumPy/Matplotlib/Pandas/SciPy/Pillow/PyYAML. Geo,
   climate and 3D extras remain optional; providers degrade to `NOT_RUN` with a clear reason.

## 5. Phase plan and file ownership

| Phase | Deliverable | New / changed files | Status |
|---|---|---|---|
| 0 | Audit + baseline | `ARCHITECTURE.md` | **PASS** (this document) |
| 1 | Scientific QA and Visual QA separation | `tools/gsvi/qa/scientific.py`, `tools/gsvi/qa/visual.py`, `qa/report.py`, `qa/__init__.py`, `render.py`, tests | **PASS** |
| 2 | Four visual systems | `design-presets/systems.yaml`, `systems.py`, `DESIGN_SYSTEM.md` | **CONDITIONAL_PASS** (no dedicated example per system) |
| 3 | Statistical catalogue | `tools/gsvi/statcharts.py`, tests | **CONDITIONAL_PASS** (functions tested; not every chart has an example) |
| 4 | Geographic providers | `tools/gsvi/geodata.py`, `datasources.py`, `geofeatures.py`, tests | **CONDITIONAL_PASS** (no downloaders; GeoBoundary not installed) |
| 5 | DEM / 3D | `terrain.py`, `multidimensional` examples | **CONDITIONAL_PASS** (PyVista paths exist; no Plotly 3D / PyGMT adapter) |
| 6 | GeoBoundary adapter | `tools/gsvi/geoboundary_adapter.py`, adapter tests | **CONDITIONAL_PASS** (real SDK/fetch `PASS`; officiality `NOT_RUN`) |
| 7 | Engine adapter | `engines.py`, `engine_registry.yaml` | **PASS** |
| 8 | Figure Plan | `tools/gsvi/plan.py`, tests | **CONDITIONAL_PASS** (plan only; no automated execution loop) |
| 9 | Climate workflow | `tools/gsvi/climate.py`, tests | **CONDITIONAL_PASS** (synthetic fixtures; real ERA5 `NOT_RUN`) |
| 10 | Templates, docs, CI | docs, `.github/workflows/ci.yml` | **CONDITIONAL_PASS** (Windows CI configured, not executed) |

Current measured baseline for 0.2.0: 240 passed, 1 skipped; full gate `GATE_EXIT=0`; 34 QA sidecars (9 `PASS`, 25 `CONDITIONAL_PASS`, 0 `FAIL`); 62 export sizes; 29 + 5 regression images `PASS`. See [V2_UPGRADE_REPORT.md](V2_UPGRADE_REPORT.md).

File ownership rule: one agent per shared file. `qa/report.py`, `render.py` and `cli.py` are
shared-core files and must be edited by a single owner; new modules are added alongside.

## 6. Verification policy for V2

- Unit tests must pass on a **clean checkout** as well as the working directory.
- Integration tests that need an optional package (GeoPandas, Rasterio, PyVista, xarray) are
  marked `skip` with an explicit reason when the package is missing; skipped is reported as
  `NOT_RUN`, never as `PASS`.
- Regression baselines are never re-captured to hide a rendering change. A re-capture requires
  a documented reason and a visual review.
- Any feature not exercised by a test is reported as `NOT_RUN` in the final report.
