# Layout patterns

This reference turns a panel list into a plate: grid, panel sizes, gutters,
shared scales, labels, insets and visual hierarchy. It owns composition only.
Chart grammar stays in `statistical-charts`; CRS, projections and map furniture
stay in `scientific-cartography`. Every worked example uses deterministic
synthetic data from `gsvi.data`; nothing here downloads data.

## 1. Pattern catalogue

Choose the smallest grid that carries every distinct scientific message. An
empty cell is a layout defect, not whitespace.

| Pattern | Grid | Default size (mm) | Reading order | Use when | Avoid when |
|---|---|---|---|---|---|
| Single | 1×1 | 89×60 (`nature`), 89×65 (`science`) | one panel | One claim, one dataset, no comparison | The caption needs more than one panel letter |
| 1×2 comparison | 1 row × 2 cols | 183×70 | left → right | Two conditions, models or sites of equal weight | One side is only context; use a small inset instead |
| 2×2 | 2×2 | 183×160 | a,b top; c,d bottom | Four messages; two factors crossed; before/after × two sites | Three messages (leave no empty cell; span one panel instead) |
| 2×3 | 2×3 | 183×120 | a,b,c top; d,e,f bottom | Six comparable panels, e.g. three variables × two periods | Any panel needs more width than 56 mm |
| 3×3 | 3×3 | 183×180 | row-major | Nine comparable small multiples with identical scales | Panels need long axis labels or map furniture |
| Map + profile + scatter | 2×2 with the map spanning the top row | 183×160 | a map; b profile; c scatter | A spatial field plus a transect and a station relationship | The three panels do not share one scientific question |
| Map + inset | map + locator inset | 183×120 | map first; inset is context | The study area needs geographic context | The inset would cover thematic data |
| Shared-axis stack | 3×1 | 120×140 or 183×150 | top → bottom | Several series on one time or distance axis | Series use different units or ranges |

Schematics (letters are panel labels, not journal rules):

```text
1×2                         2×2                     2×3
┌────────┬────────┐         ┌────┬────┐            ┌────┬────┬────┐
│   a    │   b    │         │ a  │ b  │            │ a  │ b  │ c  │
└────────┴────────┘         ├────┼────┤            ├────┼────┼────┤
                            │ c  │ d  │            │ d  │ e  │ f  │
                            └────┴────┘            └────┴────┴────┘

map + profile + scatter
┌──────────────────────────┐
│            a             │  map spans the full top row
├─────────────┬────────────┤
│      b      │     c      │  profile          scatter
└─────────────┴────────────┘
```

## 2. Sizing arithmetic

A plate is planned in millimetres, not in arbitrary inches. For `c` columns,
outer margin `m` on each side and `c-1` gutters of `g` mm:

```text
panel_width  = (plate_width  - 2m - (c - 1)g) / c
panel_height = (plate_height - 2m - (r - 1)g) / r
```

Planning values used below: `m = 3 mm` and `g = 2 mm` at 89 mm; `m = 4 mm`
and `g = 2.5 mm` at 120 mm; `m = 4 mm` and `g = 3 mm` at 183 mm; `m = 4 mm`
and `g = 3.5 mm` at 190 mm. Constrained layout may redistribute a millimetre or
two; verify the rendered PNG, do not trust the arithmetic alone.

| Plate width | 1 column | 2 columns | 3 columns | Verdict |
|---|---|---|---|---|
| 89 mm | 83.0 mm | 40.5 mm | 26.3 mm | Two columns maximum; 26 mm cannot carry 7 pt ticks and units |
| 120 mm | 112.0 mm | 54.8 mm | 35.7 mm | Two columns comfortable; three only for compact small multiples |
| 183 mm | 175.0 mm | 86.0 mm | 56.3 mm | All three patterns work |
| 190 mm | 182.0 mm | 89.3 mm | 58.3 mm | All three patterns work |

Cell sizes for the documented plates:

| Plate | Size (mm) | Cells | Cell width × height (mm) | Note |
|---|---|---|---|---|
| Single | 89×60 | 1 | 83 × 54 | One message per column |
| 1×2 | 183×70 | 2 | 86 × 62 | Shared y makes the comparison honest |
| 2×2 | 183×160 | 4 | 86 × 74.5 | Near 7:6 cells; room for a colorbar |
| 2×3 | 183×120 | 6 | 56.3 × 54.5 | Near-square cells; short labels |
| 3×3 | 183×180 | 9 | 56.3 × 55.3 | Near-square; identical limits required |
| 2×2 at 190 | 190×150 | 4 | 89.3 × 69.3 | Slightly wider than tall (g = 3.5 mm) |
| 2×3 at 190 | 190×115 | 6 | 58.3 × 51.8 | Compact AGU/AMS-style plate (g = 3.5 mm) |
| 3×3 at 190 | 190×185 | 9 | 58.3 × 56.7 | Near-square; check 6 pt floor |

Raster arithmetic at 300 dpi (`px = mm / 25.4 × dpi`):

| Width | Pixels at 300 dpi | Pixels at 600 dpi |
|---|---|---|
| 89 mm | 1051 | 2102 |
| 120 mm | 1417 | 2835 |
| 183 mm | 2161 | 4323 |
| 190 mm | 2244 | 4488 |

Minimum cell widths by content: 38 mm for a chart with four or fewer tick
labels at 7 pt; 45 mm for a map that carries a scale bar and a colorbar; 30 mm
only for a shared-axis sparkline row with no y tick labels. Below those widths,
reduce the column count rather than shrinking type below 6 pt.

## 3. Row and column logic

- **Rows encode a factor, columns encode another factor.** In a 2×2, write the
  row factor and column factor into the caption; if no factor exists, use rows
  for the primary grouping and columns for the secondary.
- **Reading order is row-major.** Letter panels left to right, top to bottom.
  A spanning panel is read at its first cell and counts once.
- **Equal cells mean equal importance.** Use a span or a larger row ratio only
  when one panel is the primary result. A 2:1 height ratio is enough; beyond
  3:1 the small panel becomes a strip.
- **Group by proximity.** Use the smaller gutter inside a group and the larger
  gutter between groups. Do not use uniform gaps for panels that belong to
  different questions.
- **Never leave an empty cell.** For three messages choose 1×3 or let one panel
  span two columns in a 2×2. `visual.empty_axes` in QA will warn about the hole.

## 4. Shared axes

Share an axis only when the panels encode the same variable, unit and range.
Sharing different units is a scientific error even if the numbers happen to
overlap.

```python
import matplotlib.pyplot as plt
from gsvi.data import experiment_groups
from gsvi.palettes import get_palette
from gsvi.presets import matplotlib_rc
from gsvi.style import subplots, panel_labels

df = experiment_groups(n_per=60, seed=101)
groups = ["Control", "Treatment A"]
color = get_palette("okabe-ito").colors[4]

with plt.rc_context(matplotlib_rc("nature")):
    fig, axes = subplots("nature", 1, 2, width_mm=183, height_mm=70, sharey=True)
    for ax, group in zip(axes, groups):
        sub = df[df["group"] == group]
        ax.scatter(sub["covariate"], sub["response"], s=8, color=color)
        ax.set_xlabel("Covariate (years)")
    axes[0].set_ylabel("Response (score points)")
    axes[1].tick_params(labelleft=False)   # keep ticks, hide repeated labels
    panel_labels(fig, axes, "nature", labels=list("ab"))
```

| Situation | Share? | Implementation | Reason |
|---|---|---|---|
| Same variable, same unit, same range | Yes | `sharex="col"` or `sharey="row"` | Position is comparable across panels |
| Same variable, one panel is a zoom | No | Independent limits; state the zoom in the caption | A shared axis would hide the zoom |
| Different units (mm vs °C) | No | Independent axes, both labelled | A shared scale would imply a false conversion |
| Diverging field with a meaningful zero | Yes, when ranges match | Symmetric limits centred on zero | The zero line must align across panels |
| Categorical axis | Yes, when categories match | Same category order, `sharex` | Reordered categories break comparison |
| Shared time axis with uneven gaps | Yes | Real time values, not sample indices | Gaps must stay visible |

Rules:

- Keep tick marks on interior panels; hide only repeated tick labels.
- Put the axis title once, on the outer edge of the group, not on every panel.
- Align zero lines exactly when panels share a signed scale.
- Do not use `sharex` to force two panels into one column if their x variables
  differ; align the grid, not the data.

## 5. Shared colorbars and legends

One colorbar serves one variable, one unit and one range. Panels that encode
different variables get separate colorbars even when they use the same palette.
Given `fig`, `axes`, synthetic `lon`, `lat` and `field` from the panels:

```python
from gsvi.style import add_colorbar
from gsvi.palettes import to_cmap
from matplotlib.colors import Normalize

norm = Normalize(vmin=0, vmax=2500)
for ax in axes[:, 1]:
    mesh = ax.pcolormesh(lon, lat, field, cmap=to_cmap("gsvi-monsoon"),
                         norm=norm, shading="auto")
add_colorbar(fig, mesh, list(axes[:, 1]), "nature",
             label="Precipitation (mm yr⁻¹)")
```

| Case | Colorbar count | Placement | Rule |
|---|---|---|---|
| Same field in every panel | One for the plate | Right of the column or below the row | Same `norm` object on every panel |
| Same field, row-wise panels | One per row | Right of each row | Equal ranges; label units once per bar |
| Different variables | One per variable | Beside its own panel/group | Never imply one shared scale |
| Discrete classes | One stepped bar or legend | Grouped with the class panels | State the class breaks |
| Categorical groups | One legend for the plate | Outside the data area | Direct labels inside panels are better |

Colorbar geometry: 3–4 mm wide, 7 pt ticks, 8–9 pt label, outline on only when
the preset says so (AGU/AMS uses an outline; Nature-like styles do not). Reserve
10–12 mm on the right for a vertical bar and its label. A colorbar that is
taller than its panel group or that repeats an identical bar six times is
furniture noise. For row placement:

```python
add_colorbar(fig, mesh, list(axes[0, :]), "nature",
             label="Anomaly (°C)", orientation="horizontal",
             fraction=0.06, pad=0.04)
```

## 6. Panel labels

- Default to lowercase `a, b, c` for Nature-like and general journal plates;
  use uppercase `A, B, C` for traditional print layouts. Choose one convention
  per figure and never mix `a` with `B`.
- Letter every data panel, including a spanning panel. Do not letter colorbars,
  insets, legends or decorative strips.
- Use `gsvi.style.panel_labels`; it applies the preset's size, weight and
  position. Defaults are `(-0.10, 1.02)` in axes coordinates, bold, 10–12 pt.
- Keep one offset for all panels. If a panel is against the canvas edge, move
  the whole label column inward rather than changing one panel.
- The caption uses the same letters in the same order. "Left panel" is not a
  label.

```python
from gsvi.style import panel_labels

panel_labels(fig, axes.ravel(), "nature", labels=list("abcd"))   # lowercase
panel_labels(fig, axes.ravel(), "science", labels=list("ABCD"))  # uppercase
```

## 7. Margins, whitespace and visual weight

| Space | 89 mm | 120 mm | 183 mm | 190 mm | Rule |
|---|---|---|---|---|---|
| Outer margin | 3 mm | 4 mm | 4 mm | 4 mm | Never crop axis text or panel letters |
| Gutter inside a group | 2 mm | 2.5 mm | 3 mm | 3.5 mm | Smaller than the group gap |
| Gutter between groups | 3–4 mm | 4–5 mm | 5–6 mm | 5–6 mm | Whitespace carries grouping |
| Panel-letter reserve | 3 mm left/top | 3 mm | 4 mm | 4 mm | Labels live outside the axes |
| Colorbar reserve | 8 mm right | 10 mm | 11 mm | 12 mm | Bar + label + tick labels |
| Minimum text-to-axis gap | 1.5 mm | 2 mm | 2 mm | 2 mm | No label touching a tick |

- **Whitespace is hierarchy.** Put the largest gap around the primary panel or
  between groups, not evenly around every panel.
- **One primary panel.** It should be identifiable by area or position at arm's
  length, not by a heavier frame or a louder fill. Keep its share of the plate
  at or below half the total area unless it is a map that carries the argument.
- **Equal visual weight for equal evidence.** Use one line weight, one marker
  size range and one font family across panels. A panel with a 2 pt frame beside
  a 0.6 pt frame reads as more certain, which is rarely true.
- **Data ink dominates furniture.** Legends, ticks and labels should not cover
  data. Move a legend to a shared position or use direct labels.
- **Per-panel titles or a plate title, not both.** Use plate-level context in the
  caption; use short per-panel titles only when panels answer different
  sub-questions.

## 8. Inset maps and inset charts

A locator inset is context, not a second data map.

| Rule | Value |
|---|---|
| Size | 20–30% of the parent axes width and height |
| Context extent | At least 3× the study span in each direction |
| Study-area box | `#b5483a`, 0.9 pt, no fill, red only for the box |
| Labels and graticule | None inside the inset |
| Placement | Empty water or outside the map frame; never over thematic data |
| Border | 0.5–0.8 pt, same preset as the parent |

For bundled synthetic examples, build the inset from `gsvi.data.synthetic_geography`
geometry. `gsvi.cartography.add_locator_inset` reads Natural Earth data from the
network or a pre-populated cache only when `land_geometry` is omitted; passing a
synthetic `land_geometry` is download-free and is the supported example path.
A default call without geometry is for real-data projects with a documented
cache.

```python
import cartopy.crs as ccrs
from gsvi.cartography import study_area_box

pos = ax_map.get_position()
iax = fig.add_axes(
    [pos.x0 + 0.01 * pos.width, pos.y1 - 0.27 * pos.height,
     0.26 * pos.width, 0.26 * pos.height],
    projection=ccrs.PlateCarree(),
)
iax.set_facecolor("#dce8ee")
iax.set_extent([-2, 12, 38, 52], crs=ccrs.PlateCarree())
iax.add_geometries([geo["land"]], ccrs.PlateCarree(),
                   facecolor="#f2efe9", edgecolor="#8c8c8c", linewidth=0.4)
study_area_box(iax, [0, 10, 40, 50])
iax.set_xticks([])
iax.set_yticks([])
```

An inset chart follows the same size ceiling (25–35% of the parent). Type inside
it may drop by 1 pt but never below 6 pt. State in the caption what the inset
adds; an inset that repeats the parent is decoration.

## 9. Map + profile + scatter composite

The composite is three grammars on one plate. The map panel owns CRS, extent,
layers and furniture. The profile owns a Cartesian transect axis. The scatter
owns a Cartesian relationship axis. Do not let map furniture leak into the
charts, and do not let chart spines replace the map frame.

```python
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import cartopy.crs as ccrs

from gsvi.data import synthetic_geography, synth_precip_field
from gsvi.palettes import get_palette, to_cmap
from gsvi.presets import matplotlib_rc
from gsvi.style import add_colorbar, panel_labels, style_geoaxes
from gsvi.render import save_figure

geo = synthetic_geography(seed=31)
lon, lat, precip, data_meta = synth_precip_field(seed=11)
stations = geo["stations"]
station_color = get_palette("gsvi-earth").colors[1]

with plt.rc_context(matplotlib_rc("cartography")):
    fig = plt.figure(figsize=(183 / 25.4, 160 / 25.4), layout="constrained")
    grid = fig.add_gridspec(2, 2, height_ratios=[1.25, 1.0])
    ax_map = fig.add_subplot(grid[0, :], projection=ccrs.PlateCarree())
    ax_profile = fig.add_subplot(grid[1, 0])
    ax_scatter = fig.add_subplot(grid[1, 1])

    ax_map.set_extent([0, 10, 40, 50], crs=ccrs.PlateCarree())
    mesh = ax_map.pcolormesh(
        lon, lat, precip, transform=ccrs.PlateCarree(),
        cmap=to_cmap("gsvi-monsoon"), shading="auto", rasterized=True,
    )
    ax_map.add_geometries(
        [geo["land"]], ccrs.PlateCarree(), facecolor="none",
        edgecolor="#8c8c8c", linewidth=0.6, zorder=3,
    )
    style_geoaxes(ax_map, "cartography", labels=True)
    add_colorbar(fig, mesh, ax_map, "cartography",
                 label="Precipitation (mm yr⁻¹)")

    profile = precip.mean(axis=0)
    ax_profile.plot(lon, profile, color="#1a1a1a", linewidth=0.9)
    ax_profile.set_xlim(0, 10)
    ax_profile.set_xlabel("Longitude (°E)")
    ax_profile.set_ylabel("Zonal mean (mm yr⁻¹)")

    ax_scatter.scatter(stations["lon"], stations["value"], s=14,
                       color=station_color, edgecolor="#1a1a1a", linewidth=0.3)
    ax_scatter.set_xlim(0, 10)
    ax_scatter.set_xlabel("Longitude (°E)")
    ax_scatter.set_ylabel("Station value (a.u.)")

    panel_labels(fig, [ax_map, ax_profile, ax_scatter],
                 "cartography", labels=list("abc"))
    save_figure(fig, "out/map_profile_scatter.png", preset="cartography",
                formats=("png", "pdf"),
                meta={"title": "Map, profile and scatter composite",
                      "data": {"synthetic": True,
                               "generators": ["synthetic_geography(seed=31)",
                                              "synth_precip_field(seed=11)"]}})
```

Composite rules:

1. Give the map the full width or full height when it carries the argument; do
   not shrink it into a quarter cell beside three charts.
2. The profile may share the map's x coordinate only when it is a true
   west–east or south–north transect. Label the transect line on the map.
3. The scatter is a statistical panel: Cartesian axes, units, n and uncertainty
   in the caption. No graticule, north arrow or scale bar.
4. One preset and one font theme across the plate. `cartography` may govern the
   plate while chart panels keep their own chart grammar.
5. One shared colorbar for the map field only. The profile and scatter get their
   own axes and legends.
6. Caption each panel and state the synthetic island explicitly.

## 10. Anti-patterns and fixes

| Symptom | Cause | Fix |
|---|---|---|
| Empty quarter in a 2×2 | Three messages forced into four cells | Span one panel, or use 1×3 |
| Three columns at 89 mm | Width planned from panel count, not content | Use 1×2 or a single panel |
| Six identical colorbars | One bar per panel by habit | One bar per variable per row/column |
| Shared y axis, different units | Convenience | Independent axes, both labelled |
| `a` and `B` in one plate | Two label conventions | Choose lowercase or uppercase once |
| Serif title over sans ticks | Manual font overrides | One preset, `matplotlib_rc` only |
| Map graticule on a scatter panel | Copying map axes | Rebuild the chart panel from Cartesian axes |
| Inset covering the thematic field | Corner chosen without inspecting the map | Move to empty water; shrink to 20–25% |
| Panel letters clipped at the canvas | Negative offset outside the fixed canvas | Move the grid inward; keep labels inside |
| Legend larger than the data | Legend placed inside a small panel | Shared legend outside the panel group |
| Uneven margins around equal panels | Manual `subplots_adjust` | Constrained layout, one gutter value |
| Caption says "left/right" | No label convention | Use the panel letters consistently |

## 11. Layout QA checklist

Run `.venv/bin/python -m gsvi qa <figure>.png --json` and read the check ids,
then open the PNG at final print width.

| Gate | Check id | Pass condition |
|---|---|---|
| Canvas | `figure.text_inside_canvas` | No visible text outside the saved canvas |
| Font floor | `visual.min_font_size`, `visual.small_font_warning` | No text below 4.5 pt; no warning below 6 pt |
| Text collisions | `visual.text_overlap` | No severe text–text overlap |
| Axis labels | `scientific.axis_labels` | Every numeric axis has a label with units |
| Colorbar labels | `scientific.colorbar_label` | Every colorbar names its variable and unit |
| Empty axes | `visual.empty_axes` | No unintended empty panel |
| Edges | `visual.edge_clipping`, `visual.blank_band` | Content is not clipped; no blank band over 60% |
| Ink | `visual.ink_coverage`, `visual.blank_figure` | Ink is present and the plate is not blank |
| Output | `output.dpi_metadata`, `output.pdf_fonts_embedded` | DPI metadata present; PDF fonts embedded |

A layout is not finished until the PNG has been opened, the panel letters have
been checked against the caption, and greyscale plus deuteranopia have been
inspected. Code inspection is not visual evidence.
