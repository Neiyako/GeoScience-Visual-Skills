# Gradient Recipes

`gsvi.gradients` contains eight helpers. Each one exists to solve a specific
chart problem; none of them is a general-purpose decoration. Before using one,
classify the gradient.

## 1. The three gradient classes

| Class | Definition | May encode | May appear on | Evidence required |
|---|---|---|---|---|
| Data-driven | Colour position is a real variable (value, residual, density, time) | A second or primary quantitative variable | Marks whose colour is mapped through a norm | A labelled colorbar with units; the norm recorded in the sidecar |
| Within-mark | A light-to-dark version of the mark's own value | Nothing new; it restates the value already encoded by length, position or area | Bars, histogram bins, violins, filled marks | The primary encoding (height/position) remains sufficient in greyscale |
| Decorative | Aesthetic shading with no quantitative meaning | Nothing | Backgrounds, headers, section bands, annotation polygons | It never touches data marks; it cannot be confused with a variable |

The taxonomy is the same as `DESIGN_SYSTEM.md` §2. A gradient that maps a
category to an intermediate colour violates all three classes.

## 2. Common rules

- Use a catalog palette id for `cmap`; `gsvi.gradients` resolves strings through
  `gsvi.palettes.to_cmap`.
- A data-driven gradient always gets a colorbar or a labelled legend. "The
  colours are explained in the caption" is not a colorbar.
- `lighten` is a visual parameter, not data. It controls how far the light end
  moves toward white; keep it between 0.18 and 0.50 and constant across a figure
  series. Presets declare a value: `nature` 0.30, `gradient` 0.18, `terrain`
  0.22. Read it with `load_preset(...).get("gradient.lighten", 0.45)`.
- Alpha blends with the background. Check the result on white, cream and dark
  faces; do not use alpha to encode uncertainty unless the legend says so.
- The fill helpers draw an `imshow` raster clipped to the mark. In PDF/SVG
  output the gradient remains an embedded raster; that is expected, but it
  increases file size and is not editable as vector art. Flat fills are better
  for strict vector workflows. `gradient_line` and `gradient_scatter` use native
  Matplotlib collections instead.
- The `imshow`-based helpers restore the axes limits to their pre-call values.
  Set explicit `xlim`/`ylim` after drawing; otherwise a tight bounding box can
  inflate dramatically (a measured 1051 × 708 px figure once became
  1071 × 17,991 px). This is a display bug, not a data bug.
- Greyscale is the fallback test: if the only difference between two marks is
  the light end of a gradient, the figure fails.

## 3. Setup

All recipes assume this preamble and synthetic data from `gsvi.data` (no
network access):

```python
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from gsvi import data
from gsvi.gradients import (
    gradient_bar, gradient_barh, gradient_fill_between, gradient_line,
    gradient_histogram, gradient_violin, gradient_polygon, gradient_scatter,
)
from gsvi.palettes import get_palette, to_cmap
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.style import add_colorbar

rc = matplotlib_rc("nature")
lighten = load_preset("nature").get("gradient.lighten", 0.45)
```

`matplotlib_rc` returns a dict; wrap drawing in `plt.rc_context(rc)`.

## 4. Recipes

### 4.1 `gradient_bar` — within-mark shading on vertical bars

```python
df = data.experiment_groups()
means = df.groupby("group", sort=False)["response"].mean().to_numpy()
labels = ["Control", "Treatment A", "Treatment B"]

with plt.rc_context(rc):
    fig, ax = plt.subplots()
    gradient_bar(ax, np.arange(len(means)), means, width=0.62,
                 cmap="batlow", lighten=lighten)
    ax.set_xticks(np.arange(len(means)), labels)
    ax.set_ylabel("Mean response")
```

The bar height is the encoding; the gradient only restates each bar's value.
No colorbar is needed. Use `gsvi-monsoon` instead of `batlow` when the values
are precipitation or wetness, not a generic response. If a colorbar is added
for a report, build it from the same normalization so its limits match the
data:

```python
sm = ScalarMappable(norm=Normalize(means.min(), means.max()),
                    cmap=to_cmap("batlow"))
fig.colorbar(sm, ax=ax, label="Mean response")
```

Do not pass a qualitative palette as `cmap`: heights would be quantized into
category bins. The helper is designed for non-negative magnitudes. For signed
values prefer plain bars with a diverging palette and
`TwoSlopeNorm(vcenter=0)`; if `gradient_bar` is used, the gradient runs
bottom-to-top regardless of sign, so verify mixed-sign bars or use a flat fill
and encode the sign with the zero line.

### 4.2 `gradient_barh` — within-mark shading on horizontal bars

```python
mv = data.multivariate_sample()
means = mv[[f"Feature {i}" for i in range(1, 7)]].mean().to_numpy()

with plt.rc_context(rc):
    fig, ax = plt.subplots()
    gradient_barh(ax, np.arange(len(means)), means, height=0.6,
                  cmap="batlow", lighten=lighten)
    ax.set_yticks(np.arange(len(means)), [f"Feature {i}" for i in range(1, 7)])
    ax.invert_yaxis()
    ax.set_xlabel("Mean value")
```

Use for ranked feature importance or group means. Length is the encoding; the
gradient is redundant. Keep the category order identical in every panel.

### 4.3 `gradient_histogram` — within-mark shading on bins

```python
values = df["response"].to_numpy()

with plt.rc_context(rc):
    fig, ax = plt.subplots()
    counts, edges, artists = gradient_histogram(
        ax, values, bins=25, cmap="batlow"
    )
    ax.set_xlabel("Response")
    ax.set_ylabel("Count")
```

`bins=25` is reasonable for n ≈ 180; use `bins="auto"` when n varies. The shade
is tied to bin count and duplicates bar height. Do not colour bins by a second
variable: use a separate panel or a scatter instead.

### 4.4 `gradient_line` — data-driven colour along a line

```python
series = data.sensor_series()
one = series[series.sensor == "Sensor 1"]
t = np.arange(len(one))
y = one["value"].to_numpy()

with plt.rc_context(rc):
    fig, ax = plt.subplots()
    lc = gradient_line(ax, t, y, c=y, cmap="batlow", linewidth=1.2)
    add_colorbar(fig, lc, ax, preset="nature", label="Sensor value")
    ax.set_xlabel("Day")
    ax.set_ylabel("Value")
```

The colour is driven by `c` (the sensor value here), so the colorbar is
mandatory. If `c` is a signed residual, use a diverging palette and a symmetric
`norm`:

```python
residual = y - y.mean()
lim = float(np.abs(residual).max())
lc = gradient_line(ax, t, residual, c=residual, cmap="vik",
                   norm=Normalize(-lim, lim))
```

If `c` is omitted, the helper colours by `y`; that is still data-driven, and the
colorbar label must name `y`.

### 4.5 `gradient_fill_between` — decorative gradient inside a data interval

```python
with plt.rc_context(rc):
    fig, ax = plt.subplots()
    ax.plot(t, y, color="0.1", linewidth=0.9)
    gradient_fill_between(
        ax, t, one["ci_low"].to_numpy(), one["ci_high"].to_numpy(),
        cmap="gsvi-glacier", alpha=0.35,
    )
    ax.set_xlabel("Day")
    ax.set_ylabel("Value (95% interval)")
```

This is **decorative** in the vertical direction: the band boundaries encode the
interval; the shading adds depth but no variable. If a reviewer could read the
gradient as a density or probability, replace it with a flat fill at the same
alpha. Never use this helper to imply that colour magnitude changes inside the
band.

### 4.6 `gradient_violin` — within-mark shading plus categorical identity

```python
groups = [g["response"].to_numpy() for _, g in df.groupby("group", sort=False)]

with plt.rc_context(rc):
    fig, ax = plt.subplots()
    gradient_violin(
        ax, groups, positions=[1, 2, 3],
        colors=list(get_palette("okabe-ito").colors[:3]),
        width=0.8,
    )
    ax.set_xticks([1, 2, 3], ["Control", "Treatment A", "Treatment B"])
    ax.set_ylabel("Response")
```

Each violin gets its group's categorical colour plus a within-mark light-to-dark
shading. The gradient does not encode a second variable. Do not pass a
sequential `cmap` with ordered positions unless the groups really are ordered;
then say so and treat the group axis as ordinal. The default outline is a dark
neutral; keep it visible in greyscale.

### 4.7 `gradient_polygon` — decorative fill for an annotation

```python
verts = np.array([[1, 1], [4, 1], [5, 4], [3, 6], [1, 4]], float)

with plt.rc_context(rc):
    fig, ax = plt.subplots()
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    gradient_polygon(ax, verts, cmap="gsvi-arid", direction="vertical", alpha=0.5)
    ax.annotate("Study region", xy=(3, 3.5), ha="center")
```

The helper accepts only geometry, not values, so it cannot legitimately encode
a variable. Use it for a shaded study area, a callout or a decorative panel.
If the fill must represent a field, use `pcolormesh`/`contourf` with a colorbar
instead.

### 4.8 `gradient_scatter` — data-driven colour on points

```python
rng = np.random.default_rng(11)
x = rng.normal(size=120)
y = x + rng.normal(0, 0.4, 120)
c = x - y
lim = float(np.abs(c).max())

with plt.rc_context(rc):
    fig, ax = plt.subplots()
    art = gradient_scatter(ax, x, y, c, cmap="vik", s=18,
                           norm=Normalize(-lim, lim))
    add_colorbar(fig, art, ax, preset="nature", label="Residual")
    ax.set_xlabel("Predictor")
    ax.set_ylabel("Response")
```

The colour is a real variable: the colorbar and norm are mandatory. For signed
`c`, use a diverging id and symmetric limits. For many overlapping points,
switch to a density id (`gsvi-density-ink` on light, `inferno` on dark) or a 2D
histogram rather than overplotting.

## 5. Which helper for which task

| Task | Helper | Gradient class | Palette kind and ids |
|---|---|---|---|
| Ranked bars | `gradient_bar`, `gradient_barh` | Within-mark | Sequential: `batlow`, `gsvi-monsoon`, `gsvi-glacier` |
| Distribution histogram | `gradient_histogram` | Within-mark | Sequential: `batlow`, `gsvi-monsoon` |
| Trend with value colour | `gradient_line` | Data-driven | Sequential, or diverging `vik` if signed |
| Confidence band | `gradient_fill_between` | Decorative | Low-chroma sequential: `gsvi-glacier` |
| Group distributions | `gradient_violin` | Within-mark | Qualitative colours: `okabe-ito`, `gsvi-earth` subset with direct labels |
| Scatter with third variable | `gradient_scatter` | Data-driven | Sequential, diverging (`vik`) or density (`inferno` on dark) |
| Annotation region | `gradient_polygon` | Decorative | Sequential at low alpha; no colorbar |
| Header or background band | none of the above | Decorative | Preset gradient colour; never on data marks |

Palette choice follows `references/palette-catalog.md`; accessibility follows
`references/accessibility.md`. A gradient does not exempt a palette from the
CVD and greyscale gates.

## 6. Gradient QA checklist

- [ ] The gradient class is named in the caption or sidecar: data-driven,
      within-mark or decorative.
- [ ] Every data-driven gradient has a colorbar with units and the norm recorded.
- [ ] Within-mark shading does not imply a second variable; the primary encoding
      still reads in greyscale.
- [ ] Decorative gradients appear only on backgrounds, headers, callouts or
      annotation polygons.
- [ ] The palette id is in `palettes/catalog.yaml`; `palette-analyze` verdict is
      not `FAIL`.
- [ ] Signed colour variables use a symmetric norm centred at zero or a stated
      reference.
- [ ] Qualitative palettes are never passed as `cmap` for magnitude; group
      colours come through the `colors=` argument of `gradient_violin`.
- [ ] Alpha was checked against the actual background, not assumed.
- [ ] At final print size there is no visible banding and no unreadable light
      end.
- [ ] PDF/SVG output was inspected: raster gradients are expected, but they must
      not hide missing labels or axes.

## 7. Related files and examples

- `references/palette-catalog.md` — ids, semantics, background and consistency.
- `references/accessibility.md` — thresholds and verdict policy.
- `examples/statistical/` — accepted gradient charts, including
  `examples/statistical/output/01_gradient_bar.png` referenced in
  `SKILL_INDEX.md`.
- `examples/bad-practices/` — gradients rejected for encoding a category or
  implying a second variable.
