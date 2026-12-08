# GeoScience Visual Intelligence — Design System

> Executable design tokens live in `design-presets/*.yaml` and
> `palettes/catalog.yaml`. This document explains the rules behind them.
> A value is not a house style until the YAML implements it and a rendered
> example demonstrates it.

## 1. Principles

1. **Scientific integrity first.** No invented boundaries, no altered data
   relationships, no misleading projections, no hidden outliers, no exaggerated
   relief without a stated factor, no truncated axes without a note.
2. **Visual diversity with a reason.** Gradient, texture, shadow and 3D are
   tools for encoding or hierarchy, never decoration that implies meaning.
3. **Engine agnostic.** Matplotlib is one option among Matplotlib, R/ggplot2,
   Plotly, PyVista, GMT, QGIS, Three.js and others. The engine follows the
   scientific task, not the reverse.
4. **Reproducibility.** Every output gets a script, a preset id, palette ids,
   data provenance, and a `.meta.json` + `.qa.json` sidecar.

## 2. Colour semantics

| Role | Use for | Never use for |
|---|---|---|
| Sequential | ordered magnitude, density, concentration | signed anomalies, unordered classes |
| Diverging | signed deviation with a meaningful midpoint (0, threshold, reference) | skewed data with no meaningful centre |
| Qualitative | nominal categories, land cover, groups | continuous values, ordered magnitude |
| Cyclic | direction, phase, diurnal/seasonal angle | linear magnitude |
| Terrain | elevation, bathymetry, relief | thematic values that compete with relief |
| Density | point/field density, probability | sparse categorical data |

Rules:

- The midpoint of a diverging map is **0 or a stated reference**, never the
  sample mean by default.
- Qualitative palettes are never interpolated into a gradient. `gsvi.palettes.
  to_cmap()` returns a `ListedColormap` for them on purpose.
- Rainbow/jet is prohibited for continuous scientific fields. Use a
  perceptually uniform map (`batlow`, `vik`, `viridis`, `cividis`, `thermal`).
- Maximum eight qualitative categories; beyond that, group, facet, or use
  direct labels.
- Red–green alone is not a categorical encoding. Run the CVD analyser.
- Check the palette on white, black, and in greyscale before publication.

Executable check:

```bash
.venv/bin/python -m gsvi palette-preview --kind sequential --out palettes/preview
.venv/bin/python -m gsvi palette-analyze --id vik --json
```

The analyser reports `PASS`, `CONDITIONAL_PASS`, `FAIL` or
`INSUFFICIENT_EVIDENCE` with measured ΔE, lightness order, CVD and greyscale
metrics. Do not trust a palette tag without the measurement.

### Journal-inspired reference sets

Four transcribed sets are available as `journal-soft`, `journal-muted`,
`journal-earth` and `journal-pastel` (10–12 colours each). They are
**user-supplied reference transcriptions**, not official journal palettes and
not the original figures. Use them as taste references, then measure.

| Palette | Character | Measured verdict (full set) | Recommended subset |
|---|---|---|---|
| `journal-soft` | warm red/blue/teal pastel | FAIL (greyscale collapse) | `[0,1,3,8]` → CONDITIONAL_PASS |
| `journal-muted` | low-chroma slate/mint/red | FAIL (CVD + greyscale) | `[3,4,5,6,7]` → CONDITIONAL_PASS |
| `journal-earth` | earthy slate/tan/rust | FAIL (greyscale) | `[0,2,3,6,8]` → CONDITIONAL_PASS |
| `journal-pastel` | pink/blue/mint + grey anchor | CONDITIONAL_PASS | `[0,1,2,3,5,11]` → CONDITIONAL_PASS |

Rules:

- Never cycle through all 10–12 members in a multi-group figure. Use a 4–6
  colour subset (`gsvi.palettes.subset_palette`) plus direct labels.
- The very light members (`#DDF0EA`, `#F7F3EE`, `#D1ECF5`) are fills or page
  backgrounds, never thin lines on white.
- The grey `#535252` / `#C8C8C8` members are text/outline anchors, not a
  substitute for a category colour.
- A full-set `FAIL` means "do not use all of them together"; it does not mean
  the palette is worthless. Report the subset you actually used.
- The `journal-reference` preset demonstrates a measured four-colour subset.

### 2026 journal-style and gradient reference sets

Fourteen further sets were transcribed from user-supplied screenshot
references (2026-12-07): seven single-hue ramps, two diverging pairs, one
biomedical pastel set and four multi-hue "gradient" sets. They are palette
studies, not official journal palettes; the rights caveat above applies.

| Palette | Kind / character | Measured verdict (full set) | Recommended use |
|---|---|---|---|
| `journal-nature` | sequential, warm red-orange | PASS | all 6 |
| `journal-science` | sequential, deep purple | PASS | all 6 |
| `journal-lancet` | sequential, clinical blue | PASS | all 6 |
| `journal-nejm` | sequential, medical red | PASS | all 6, one-signed data only |
| `journal-cell` | sequential, clean blue | PASS | all 6 |
| `journal-wong` | sequential, amber | CONDITIONAL_PASS (compressed lightness, CVD) | add direct labels or dark outline |
| `journal-medical` | sequential, neutral grey | CONDITIONAL_PASS (CVD steps) | contours or labels for fine steps |
| `journal-immunology` | diverging, green/white/purple | CONDITIONAL_PASS (arm asymmetry) | label both poles |
| `journal-diverging` | diverging, red/white/blue | CONDITIONAL_PASS (arm asymmetry) | label both poles; RdBu is stricter |
| `journal-biomed-pastel` | qualitative, pastel | FAIL (greyscale collapse) | `[1,0,3,2]` → CONDITIONAL_PASS |
| `gradient-2026-dusk` | qualitative, blue-rose | PASS | all 5 |
| `gradient-2026-spring` | qualitative, teal-amber-green | CONDITIONAL_PASS | `[0,2,3,4]` |
| `gradient-2026-magenta` | qualitative, magenta-teal | CONDITIONAL_PASS | `[0,2,3,4]` |
| `gradient-2026-pastel` | qualitative, lilac-butter-sky | CONDITIONAL_PASS | `[0,1,2,3]` |

The four `gradient-2026-*` sets are categorical aesthetics, not perceptually
uniform ramps. Interpolate them only for decorative fills
(`to_cmap(..., listed=False)`), never for quantitative encoding.

### Multi-panel reference sheet (2026-12-08)

Seven further sets were transcribed from one user-supplied multi-panel
screenshot: one nine-colour categorical strip and six three-step single-hue
ramps. They are palette studies, not official journal palettes; the rights
caveat above applies. Every measured verdict is CONDITIONAL_PASS, driven by
compressed lightness range or small adjacent CVD steps.

| Palette | Kind / character | Measured verdict | Recommended use |
|---|---|---|---|
| `journal-spectrum` | qualitative, muted nine-colour | CONDITIONAL_PASS (greyscale 1.9 L*, CVD 5.7) | `[0,2,3,4]` + direct labels; light sky member is a fill |
| `journal-sky` | sequential, pale blue | CONDITIONAL_PASS (lightness 12.3 L*, flat steps) | small ordered keys or fills; not continuous encoding |
| `journal-cobalt` | sequential, medium blue | CONDITIONAL_PASS (lightness 24.9 L*, CVD step) | three ordered levels with labels |
| `journal-orchid` | sequential, pink-purple | CONDITIONAL_PASS (lightness 17.0 L*, CVD step) | three ordered levels with labels |
| `journal-blush` | sequential, cream-peach-rose | CONDITIONAL_PASS (lightness 13.0 L*) | area stacks and decorative fills |
| `journal-ochre` | sequential, amber | CONDITIONAL_PASS (lightness 13.3 L*) | three ordered levels with labels |
| `journal-rose` | sequential, rose-crimson | CONDITIONAL_PASS (CVD step 1.5) | three ordered levels with labels |

The three-step ramps are reference transcriptions, not substitutes for the
six- to seven-step `gsvi-*` ramps when a continuous scale needs fine
discrimination.

### Gradient taxonomy

1. **Data-driven gradient** — colour position encodes a real variable
   (value, time, density). Add a colourbar or a labelled legend.
2. **Within-mark shading** — a lighter-to-darker version of the mark's own
   value. Decorative but consistent; it must not imply a second variable.
3. **Decorative gradient** — background bands, headers, section separators.
   Never on data marks, never on unordered categories.

## 3. Typography

### Font themes

| Theme | Latin | CJK | Math | Use |
|---|---|---|---|---|
| A Academic Classic | Comic Sans MS → Times New Roman | Xiaolai → Songti / Source Han Serif | STIX | formal-venue layout with serif fallbacks; primary faces unchanged |
| B Comic Creative | Comic Sans MS | Xiaolai / Source Han Sans | DejaVu | default gallery style |
| C Modern Scientific | Comic Sans MS → Arial/Helvetica | Xiaolai / PingFang | DejaVu/STIX | slides, multi-panel |
| D Chinese Academic | Comic Sans MS → Times New Roman | Xiaolai → Songti | STIX | 中文学位论文、基金申请 |
| E Editorial | Comic Sans MS → Helvetica Neue | Xiaolai / Source Han Sans | STIX | features, reports |

**User decision (2026-12-08, supersedes the earlier theme table):** every
shipped preset fixes **Comic Sans MS** first in its Latin stack and
**Xiaolai (小赖字体)** first in its CJK stack. Arial, Times, Source Han and
Songti remain glyph/platform fallbacks. A venue that forbids informal faces
requires an *explicit user request* for another primary face, recorded as a
STANDARD `DesignException` or CUSTOM tokens; switching the preset alone does
not change the fixed primary faces.

### Size hierarchy (final print size)

| Element | Size | Weight |
|---|---|---|
| Panel letter | 9–14 pt | bold |
| Figure title | 9–12 pt | bold |
| Axis title / colorbar label | 8–9 pt | normal |
| Tick labels | 7–8 pt | normal |
| Legend | 7–8 pt | normal |
| Annotation | 7–8 pt | normal |
| Minimum anywhere | 6 pt | — |

Mixed Chinese–English: keep Latin in Comic Sans MS and CJK in Xiaolai, the
gallery default; Arial/Times and Source Han/Noto or Songti/STHeiti remain
fallbacks. Never fake bold. Units use a thin space except for `°` and
`%` (`25.3 °C`, `120 mm`, `35°N`, `45%`). Coordinates use `100°E–110°E`,
`35°N`, with true minus for negative values.

## 4. Theme cards

### 4.1 Nature Inspired — `nature.yaml`

- Size: 89 mm single column, 183 mm double; 300–600 dpi.
- Type: Comic Sans MS + Xiaolai 7 pt; Arial/Helvetica fallback; title 9 pt bold; panel letters 10 pt bold.
- Colour: `okabe-ito` categorical; `batlow` sequential; `vik` diverging;
  `twilight` cyclic; `inferno` density.
- Frame: left/bottom spines only, 0.6 pt; no grid; legend frame off.
- Use: journal figures, multi-panel comparisons, maps that must survive
  greyscale and CVD.
- Avoid: playful or promotional graphics.

### 4.2 Science Classic — `science.yaml`

- Size: 89 mm; Comic Sans MS + Xiaolai 8 pt; Times New Roman/STIX serif fallbacks; boxed axes; ticks in; primary faces fixed to Comic Sans MS + Xiaolai.
- Colour: `okabe-ito`/`gsvi-earth`; `RdBu`/`vik`; muted.
- Use: spectra, profiles, time series, traditional print-first journals.
- Avoid: dense map panels where the formal serif alternative becomes noisy.

### 4.3 AGU / AMS Earth Science — `agu.yaml`

- Size: 190 mm double column; Comic Sans MS + Xiaolai 8 pt; Arial fallback; boxed; light grid.
- Colour: `batlow`/`thermal`; `gsvi-temperature`; colorbar outline on.
- Use: atmospheric, oceanic, hydrological maps and process figures.
- Avoid: single-column thumbnails; minimal editorial layouts.
- Note: visual reference only; verify the journal's current author guidelines.

### 4.4 Modern Minimal — `minimal.yaml`

- Size: 120 mm; Comic Sans MS + Xiaolai 8 pt; Arial fallback; thin partial frame; no grid; generous whitespace.
- Colour: muted categorical + one accent; sequential `batlow`.
- Use: slides, reports, editorial layouts.
- Avoid: dense multi-panel figures that need strong alignment cues.

### 4.5 Creative Gradient — `gradient.yaml`

- Size: 140 mm; Comic Sans MS + Xiaolai 8 pt; Arial fallback; 1.1–1.5 pt strokes; gradient fills.
- Colour: `thermal`, `gsvi-temperature`, `gsvi-earth`; lighten factor 0.18.
- Use: outreach, data journalism, covers, summary graphics where gradients
  encode magnitude or progress.
- Avoid: journal submission unless the gradient has a stated encoding; never
  gradient-fill unordered categories.

### 4.6 Professional Cartography — `cartography.yaml`

- Size: 183 mm; Comic Sans MS + Xiaolai titles 8–11 pt; Times New Roman/STIX serif and Arial-like sans labels are fallbacks; primary faces remain Comic Sans MS + Xiaolai.
- Basemap: land `#f2efe9`, water `#dce8ee`, boundary `#8c8c8c`,
  graticule `#bdbdbd`, highlight `#b5483a`.
- Layers: ocean → land → coast → rivers/lakes → admin boundaries → thematic
  raster → labels → graticule → scale bar/north arrow/legend/inset.
- Use: regional/global thematic maps, atlas plates, multi-region comparisons.
- Avoid: statistical charts without a spatial component; tiny thumbnails where
  furniture dominates.
- Integrity: real maps require authoritative boundaries; the bundled examples
  use a **fictional island** and say so.

### 4.7 Terrain — `terrain.yaml`

- Size: 183 mm; warm hypsometric tints; subdued boundaries.
- Type: inherits `cartography.yaml`; Comic Sans MS + Xiaolai 8–11 pt; Times New Roman/STIX fallback.
- Colour: `gsvi-hypsometric` + `gsvi-bathymetry`; hillshade alpha 0.3–0.6.
- Use: relief maps, slope/aspect, profiles, 2.5D physiographic panels.
- Avoid: weather maps where relief must be subdued; categorical land cover
  where hypsometric tints compete.
- Integrity: state vertical exaggeration; no fake cast shadows.

### 4.8 3D Scientific — `3d.yaml`

- Size: 160 mm; white studio; Comic Sans MS + Xiaolai 8 pt; Arial fallback; scalar bar 7 pt.
- Colour: `batlow`, `cividis`, `vik`, `inferno`; neutral background; no 2D chart frame.
- Use: surfaces, isosurfaces, volume rendering, point clouds.
- Avoid: flat statistical charts; quantitative comparisons distorted by
  perspective.

### 4.9 Comic Creative — `comic.yaml`

- Size: 160 mm; Comic Sans MS + Xiaolai 11 pt; cream `#fffaf0`; 2 pt strokes; dotted grid.
- Colour: `gsvi-pastel`; playful but still distinguishable.
- Use: informal warmth for any audience; teaching, explainers, workshop handouts, children's science.
- Avoid: venues whose guidelines explicitly forbid informal faces; another primary face requires an explicit user request and a recorded STANDARD exception or CUSTOM tokens.

### 4.10 Chinese Academic — `chinese-academic.yaml`

- Size: 140 mm; Comic Sans MS + Xiaolai 10 pt; Times New Roman + Source Han Serif/Songti fallbacks; primary faces remain Comic Sans MS + Xiaolai; 1.35 leading.
- Use: 中文学位论文、期刊图、基金申请、双语报告.
- Avoid: purely English journal submission; CJK fallback fonts add file size.

### 4.11 Editorial — `editorial.yaml`

- Size: 170 mm; Comic Sans MS + Xiaolai 8.5 pt; Helvetica Neue/Arial fallback;
  strong title hierarchy; `gsvi-earth` + `gsvi-glacier`.
- Use: long-form features, annual reports, museum panels.
- Avoid: dense journal multi-panels; greyscale reproduction without a check.

## 5. Layout tokens

- Panel letters: lowercase `a`, `b`, `c` for Nature-like; uppercase `A`, `B`
  for traditional journals. One convention per figure.
- Panel letter position: axes-relative `(-0.10, 1.02)`, bold, 10–12 pt.
- Shared colorbar: one per row/column, not one per panel, unless panels encode
  different variables or ranges.
- Multi-panel sizing: 2×2 at 183×160 mm; 2×3 at 183×120 mm; 3×3 at 183×180 mm.
  These are starting points, not universal truths.
- Margins: 0.02 figure units; constrained layout is the default; panel labels
  must remain inside the declared canvas. Export uses the standard bounding box
  (`bbox_inches="standard"`) so the delivered PNG/PDF matches the declared
  millimetre size; `files_mm` in the sidecar records the measured page size.
- Whitespace is a hierarchy tool, not wasted space.

## 6. Accessibility targets

| Check | Target |
|---|---|
| Sequential lightness order | ≥ 85% monotonic; ≥ 25 L* range |
| Diverging arms | ≥ 80% monotonic per arm; midpoint lighter than ends |
| Qualitative pairwise ΔE76 | ≥ 10 (warn below), ≥ 5 (fail below) |
| CVD pairwise ΔE76 | ≥ 6 (warn below), ≥ 3 (fail below) |
| Greyscale pairwise ΔL | ≥ 3 (warn below); add texture/labels if lower |
| Text/background contrast | ≥ 4.5:1 for body text; ≥ 3:1 for large text/lines |
| Minimum font | 6 pt in final print |

A palette can pass colour-blindness and fail greyscale (Okabe–Ito is a classic
example); that is a `CONDITIONAL_PASS`, not a silent pass.

## 7. Executable use

```python
import matplotlib.pyplot as plt
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure

with plt.rc_context(matplotlib_rc("nature")):
    fig, ax = plt.subplots()
    ...
    save_figure(fig, "out/figure1.png", preset="nature",
                formats=("png", "pdf"), meta={"title": "Figure 1"})
```

Engine adapters:

```python
from gsvi.presets import to_plotly_template, to_ggplot_theme, to_css, to_tokens
to_plotly_template("nature")   # Plotly template + colour scales
to_ggplot_theme("nature")      # standalone R theme + palette vectors
to_css("nature")               # CSS custom properties
to_tokens("nature")            # JSON design tokens
```

## 8. Four visual systems

`design-presets/systems.yaml` groups the twelve presets into four systems. A
system is a routing contract, not a second copy of tokens: fonts, palettes and
presets stay in their existing YAML files.

| System | Default preset | Presets | Use | Avoid |
|---|---|---|---|---|
| `cute` | `comic` | `comic` | teaching, outreach, lab meetings, open-source figures | venues that forbid informal type |
| `academic` | `chinese-academic` | `chinese-academic`, `science` | theses, Chinese journals, formal reports | playful explainers |
| `nature-editorial` | `nature` | `nature`, `agu`, `journal-reference`, `cartography`, `terrain` | journal submission, formal maps and relief | decorative gradients without data meaning |
| `modern-data` | `minimal` | `minimal`, `gradient`, `editorial`, `3d` | slides, dashboards, data-journalism-style reports | dump of 3D when 2D suffices |

```python
from gsvi.systems import get_system, preset_for, validate_systems

get_system("nature-editorial")["default_preset"]   # "nature"
preset_for("academic", None)                        # "chinese-academic"
validate_systems()                                  # issues, not warnings hidden
```

Rules:

- A preset may belong to one system only; `validate_systems()` reports
  duplicates and unknown references.
- A preset that is not assigned to any system is rejected by
  `gsvi.plan._system_for`; it does not silently fall back to `cute`.
- Switching systems changes typography, palette semantics and layout rules
  together; it is not a cosmetic font swap.
- The system does not override the venue. A journal's current author
  guidelines still win; see §9.

## 9. Journal disclaimer

Nature, Science, AGU and AMS presets are **visual references**, not official
submission specifications. Always check the target journal's current figure
guidelines for width, font, dpi, format, colour policy and caption style.
