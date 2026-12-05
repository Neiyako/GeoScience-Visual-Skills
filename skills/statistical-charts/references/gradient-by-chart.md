# Gradient by Chart

A gradient is a colour ramp across space, time or magnitude. It becomes
scientific only when its position on the ramp maps to a variable the reader can
name. This reference ties each `gsvi.gradients` helper to a chart, a variable
and an honesty condition.

## 1. Three gradient types

| Type | What varies | Allowed on | Required evidence | Forbidden on |
|---|---|---|---|---|
| Data-driven | Colour position encodes a real variable | Scatter, line, matrix, field, map | Colorbar or labelled legend | Unordered categories |
| Within-mark shading | Light-to-dark version of the mark's own value | Bars, violins, area fills | A note that width/height already encodes the value | A second hidden variable |
| Decorative | Background bands, headers, separators | Figure background, section headers | None, because it touches no data mark | Any data mark |

The design system's rule is stricter than "it looks good": a gradient on a data
mark must either encode a variable or be visibly derived from the mark's own
value. Otherwise it is chart junk.

## 2. Choosing the gradient for a chart

| Chart | Gradient helper | What the gradient encodes | Add a colorbar? |
|---|---|---|---|
| Vertical bar | `gradient_bar` | Each bar's own magnitude, lightened at the base | No; height already encodes it |
| Horizontal bar | `gradient_barh` | Each bar's own magnitude, lightened at the left | No |
| Histogram | `gradient_histogram` | Each bin's count, lightened at the base | No |
| Line, colour by time | `gradient_line` with `c=time` | Time along the path | Yes |
| Line, colour by residual | `gradient_line` with `c=residual`, `norm=TwoSlopeNorm(0)` | Signed residual | Yes |
| Confidence ribbon | `gradient_fill_between` | The filled region encodes the interval; the vertical ramp is decorative | No; label the interval |
| Violin | `gradient_violin` | Group colour or the mark's own density | No; width encodes density |
| Scatter, third variable | `gradient_scatter` | A measured third variable | Yes |
| Scatter, density | `gradient_scatter` with `c=density` | Local point density | Yes |
| Arbitrary area | `gradient_polygon` | The polygon's own magnitude or a stated variable | Only if it encodes a variable |
| Correlation matrix | `imshow` + `gsvi.palettes.to_cmap` | Signed correlation, centred at 0 | Yes |
| Hovmöller / spectrogram | `pcolormesh` + `to_cmap` | Field value or power | Yes |
| Pie / donut | None | Nothing | Not applicable |

## 3. API map

```python
from gsvi.gradients import (
    gradient_bar, gradient_barh, gradient_histogram, gradient_line,
    gradient_fill_between, gradient_violin, gradient_scatter, gradient_polygon,
)
from gsvi.palettes import get_palette, to_cmap
```

| Function | Signature anchors | Returns |
|---|---|---|
| `gradient_bar` | `ax, x, height, width=0.8, bottom=0.0, cmap="viridis", lighten=0.45` | list of `(image, rect)` |
| `gradient_barh` | `ax, y, width, height=0.8, left=0.0, cmap="viridis"` | list of `(image, rect)` |
| `gradient_histogram` | `ax, values, bins=30, cmap="viridis", range=None, density=False` | `(counts, edges, artists)` |
| `gradient_line` | `ax, x, y, c=None, cmap="viridis", norm=None, linewidth=1.4` | `LineCollection` |
| `gradient_fill_between` | `ax, x, y1, y2=0.0, cmap="viridis", alpha=0.95` | `(image, patch)` |
| `gradient_violin` | `ax, datasets, positions=None, cmap="viridis", colors=None, width=0.8` | list of `(image, outline)` |
| `gradient_scatter` | `ax, x, y, c, cmap="viridis", s=20, alpha=0.9, norm=None` | `PathCollection` |
| `gradient_polygon` | `ax, vertices, cmap="viridis", direction="vertical"` | `(image, patch)` |

Every helper accepts a catalog palette id (`"batlow"`, `"vik"`,
`"gsvi-monsoon"`) or a Matplotlib colormap object. A qualitative id becomes a
`ListedColormap`; it is never interpolated into a smooth ramp.

## 4. Limit-setting requirement (measured)

These helpers place an `imshow` layer and restore the axis limits that existed
*before* the call. If those limits were the default `(0, 1)`, or if a later
artist autoscales, the image extent can inflate the tight output bounding box.

Measured on this repository: a bar figure that should be 1051 × 708 px at
300 dpi became 1071 × 17,991 px. Adding explicit limits after the gradient call
restored 1051 × 708 px. Treat the limits as part of the recipe:

```python
gradient_bar(ax, x, values, width=0.6, cmap="gsvi-monsoon")
ax.set_xlim(-0.6, len(x) - 0.4)
ax.set_ylim(0, float(values.max()) * 1.10)
```

The same rule applies to `gradient_barh`, `gradient_histogram`,
`gradient_violin`, `gradient_polygon` and `gradient_fill_between`. For
histograms, use the returned `edges` and `counts`:

```python
counts, edges, _ = gradient_histogram(ax, values, bins=32, cmap="batlow")
ax.set_xlim(edges[0], edges[-1])
ax.set_ylim(0, float(counts.max()) * 1.10)
```

## 5. Recipes

### 5.1 Vertical bars: magnitude only

`gradient_bar` normalises by `abs(height)`. Negative heights therefore receive
the same colour as their positive magnitude, which is wrong for signed data.
Use it only when the bar length itself is a magnitude and zero is the baseline.

```python
import numpy as np
import matplotlib.pyplot as plt
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.gradients import gradient_bar
from gsvi.data import experiment_groups

df = experiment_groups(n_per=60)
summary = df.groupby("group")["response"].agg(["mean", "std", "count"])
sem = summary["std"] / np.sqrt(summary["count"])
x = np.arange(len(summary))
lighten = load_preset("nature").get("gradient.lighten")  # 0.30

with plt.rc_context(matplotlib_rc("nature")):
    fig, ax = plt.subplots()
    gradient_bar(ax, x, summary["mean"].to_numpy(), width=0.6,
                 cmap="gsvi-monsoon", lighten=lighten)
    ax.errorbar(x, summary["mean"], yerr=1.96 * sem, fmt="none",
                ecolor="#1a1a1a", capsize=2, linewidth=0.8)
    ax.set_xlim(-0.6, len(x) - 0.4)
    ax.set_ylim(0, float((summary["mean"] + 1.96 * sem).max()) * 1.18)
    ax.set_xticks(x, summary.index)
    ax.set_xlabel("Group")
    ax.set_ylabel("Response (a.u.)")
```

`gradient_bar` and `gradient_barh` default to `lighten=0.45` and do not read the
selected preset. Pass the preset's `gradient.lighten` explicitly as above when
the shading must follow it: 0.30 in `design-presets/nature.yaml`, 0.18 in
`design-presets/gradient.yaml`.

### 5.2 Horizontal bars: ranked categories

```python
from gsvi.gradients import gradient_barh

order = np.argsort(values)          # ascending, so the largest bar is on top
y = np.arange(len(values))
gradient_barh(ax, y, values[order], height=0.6, cmap="batlow")
ax.set_yticks(y, labels[order])
ax.set_xlim(0, float(values.max()) * 1.10)
ax.set_ylim(-0.6, len(values) - 0.4)
ax.set_xlabel("Share of total")
ax.set_ylabel("Category")
```

### 5.3 Histogram: within-mark shading only

The gradient repeats the height information. That is allowed as within-mark
shading, but it must not be described as a second variable.

```python
from gsvi.gradients import gradient_histogram

counts, edges, _ = gradient_histogram(ax, values, bins=32, cmap="batlow")
ax.set_xlim(edges[0], edges[-1])
ax.set_ylim(0, float(counts.max()) * 1.10)
ax.set_xlabel("Response (a.u.)")
ax.set_ylabel("Count")
```

### 5.4 Line coloured by time

When colour follows the path order, it adds temporal information. Add a
colorbar and label it with the time unit.

```python
from gsvi.gradients import gradient_line

lc = gradient_line(ax, x, y, c=x, cmap="viridis", linewidth=1.4)
cb = fig.colorbar(lc, ax=ax)
cb.set_label("Day of year")
ax.set_xlabel("Day of year")
ax.set_ylabel("Value (unit)")
```

If `c` is omitted, `gradient_line` colours by `y`. That is redundant with the
vertical position: either keep it as a deliberate continuity cue without a
colorbar, or use a single colour.

### 5.5 Line coloured by signed residual

A diverging palette must be centred at zero with `TwoSlopeNorm`; otherwise the
neutral colour does not sit at zero.

```python
from matplotlib.colors import TwoSlopeNorm

m = float(np.abs(residual).max()) or 1.0
norm = TwoSlopeNorm(vmin=-m, vcenter=0.0, vmax=m)
lc = gradient_line(ax, x, y, c=residual, cmap="vik", norm=norm,
                   linewidth=1.4)
cb = fig.colorbar(lc, ax=ax)
cb.set_label("Residual (a.u.)")
```

Symmetric limits give both signs equal visual weight. Use asymmetric limits
only when unequal arms are scientifically required, and say so. `TwoSlopeNorm`
requires `vmin < vcenter < vmax`; a symmetric range guarantees that even when
the observed residuals happen to fall on one side of zero.

### 5.6 Confidence ribbon or area

`gradient_fill_between` fills exactly between `y1` and `y2`; only the vertical
ramp is decorative. The region itself must be the interval you claim.

```python
from gsvi.gradients import gradient_fill_between

gradient_fill_between(ax, day, ci_low, ci_high, cmap="gsvi-glacier", alpha=0.35)
ax.plot(day, value, color="#1a1a1a", linewidth=1.0)
ax.set_xlim(day.min(), day.max())
ax.set_ylim(float(ci_low.min()), float(ci_high.max()))
ax.set_xlabel("Day of year")
ax.set_ylabel("Value (unit)")
```

Caption pattern: "Line, daily mean; ribbon, 95% bootstrap confidence interval
(2,000 resamples) of the mean." Do not call a ribbon an SD band unless it is
one.

### 5.7 Violin: group colour or density

```python
from gsvi.gradients import gradient_violin
from gsvi.palettes import get_palette

positions = np.arange(1, len(groups) + 1)
gradient_violin(ax, groups, positions=positions,
                colors=get_palette("okabe-ito").colors, width=0.7)
ax.set_xlim(0.4, len(groups) + 0.6)
ax.set_ylim(float(min(g.min() for g in groups)),
            float(max(g.max() for g in groups)))
ax.set_xticks(positions, labels)
ax.set_ylabel("Response (a.u.)")
```

Width still encodes density. The colour gradient inside each violin does not
encode a second variable; describe it as shading of the group colour.

### 5.8 Scatter with a real third variable

```python
from gsvi.gradients import gradient_scatter
from gsvi.style import add_colorbar

sc = gradient_scatter(ax, feature1, feature2, feature3,
                      cmap="batlow", s=12, alpha=0.85)
add_colorbar(fig, sc, ax, preset="nature", label="Feature 3 (a.u.)")
ax.set_xlabel("Feature 1 (a.u.)")
ax.set_ylabel("Feature 2 (a.u.)")
```

If `c` is a computed point density, label the colorbar "Local density" and say
how it was estimated. If `c` is a category code, use a qualitative legend, not
a continuous colorbar.

### 5.9 Arbitrary polygon

```python
from gsvi.gradients import gradient_polygon

vertices = np.array([[0.1, 0.1], [1.0, 0.2], [1.2, 0.9], [0.2, 0.8]])
gradient_polygon(ax, vertices, cmap="gsvi-glacier")
ax.set_xlim(0, 1.3)
ax.set_ylim(0, 1.0)
```

Use this for an area mark, not for a decorative blob behind text.

### 5.10 Signed anomaly bars

`gradient_bar` cannot encode sign. Build the bar colours explicitly with
`TwoSlopeNorm` and a diverging palette.

```python
from matplotlib.colors import TwoSlopeNorm
from gsvi.palettes import to_cmap

anomaly = value - baseline
m = float(np.abs(anomaly).max()) or 1.0
norm = TwoSlopeNorm(vmin=-m, vcenter=0.0, vmax=m)
colors = to_cmap("vik")(norm(anomaly))
ax.bar(x, anomaly, color=colors, width=1.0, linewidth=0)
ax.axhline(0, color="#1a1a1a", linewidth=0.6)
sm = plt.cm.ScalarMappable(norm=norm, cmap=to_cmap("vik"))
cb = fig.colorbar(sm, ax=ax)
cb.set_label("Anomaly (unit)")
ax.set_ylabel("Anomaly vs stated baseline")
```

### 5.11 Matrices and fields

For correlation matrices, Hovmöller diagrams and spectrograms, pass a catalog
colormap directly:

```python
im = ax.imshow(corr, cmap=to_cmap("vik"), vmin=-1, vmax=1)
fig.colorbar(im, ax=ax, label="Pearson r")

mesh = ax.pcolormesh(time, position, field.T, cmap=to_cmap("batlow"),
                     shading="auto")
fig.colorbar(mesh, ax=ax, label="Amplitude (unit)")
```

For signed matrices, always set `vmin=-1, vmax=1` or a symmetric limit. For
positive fields, a sequential palette with a colorbar is sufficient.

## 6. Palette roles by chart

| Chart | Semantic role | Recommended ids | Why |
|---|---|---|---|
| Grouped bars | Qualitative | `okabe-ito`, `gsvi-earth` | Categories are unordered |
| Magnitude bars | Sequential | `batlow`, `gsvi-monsoon`, `viridis` | Length is ordered |
| Histogram | Sequential | `batlow`, `cividis` | Count is ordered |
| Line by time | Sequential | `viridis`, `batlow` | Time is ordered |
| Line by residual | Diverging | `vik`, `gsvi-anomaly` | Zero is meaningful |
| Anomaly bars | Diverging | `vik`, `gsvi-temperature`, `RdBu` | Sign is the story |
| Correlation matrix | Diverging | `vik`, `RdBu` | −1 to +1 with zero neutral |
| Density scatter | Density | `inferno`, `gsvi-density-ink` | Density is positive and hot |
| Phase / direction | Cyclic | `twilight`, `gsvi-windrose` | The scale must close |
| Violin groups | Qualitative | `okabe-ito`, `Set2` | Groups are unordered |

Do not use a terrain palette for a statistical chart unless elevation is
actually the variable; it imports map semantics into a non-map figure.

## 7. Anti-patterns

| Anti-pattern | Failure | Fix |
|---|---|---|
| `gradient_bar` on signed values | Colour encodes magnitude, not sign | Plain bars + `TwoSlopeNorm` |
| Rainbow/jet on a continuous field | Non-monotonic lightness creates false boundaries | `batlow`, `viridis`, `vik` |
| Gradient on pie slices | Unordered categories appear ordered | Flat qualitative colours |
| Gradient without a colorbar | Reader cannot decode it | Add a labeled colorbar or remove the gradient |
| Gradient instead of error bars | Decoration replaces uncertainty | Error bar, ribbon or CI |
| Lightening direction changes between marks | Inconsistent perceptual order | Fix `lighten` and ramp direction |
| Qualitative palette interpolated | Invents colours that mean nothing | `ListedColormap` via `to_cmap` |
| Gradient over text | Reduces contrast and legibility | Solid or very low-contrast band |
| Missing limits after a helper | Output canvas inflates | Set `xlim`/`ylim` after the call |
| Colorbar label missing units | Colour is unreadable as a measurement | Add units to the label |

## 8. Checks

- Does the gradient map to a variable? If yes, is there a labeled colorbar?
- If it repeats the mark's own value, is it described as shading rather than a
  second variable?
- Is a diverging palette centred at the stated reference (usually zero)?
- Is the palette in `palettes/catalog.yaml`, and does `palette-analyze` pass?
- Are axis limits set after every `imshow`-based helper?
- Does the figure survive greyscale? A gradient that vanishes in greyscale was
  probably carrying no necessary information.
- Is the output size normal? Run `gsvi qa`; a huge pixel count points to a
  missing limit.
