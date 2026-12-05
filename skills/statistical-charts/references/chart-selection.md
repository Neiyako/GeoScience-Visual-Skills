# Chart Selection

Use this reference after stating the scientific question. The order is fixed:
question → data shape → sample size → statistical encoding → mark. Choosing a
mark before the question is how bar charts end up on distributions and pie
charts on time series.

## 1. Decision sequence

1. **What is the question?** Distribution, comparison, relationship, trend,
   composition, multivariate structure, model skill, frequency content or flow.
2. **What is the data shape?** One continuous variable, one categorical plus
   one continuous, two continuous, a matrix, a time series, a time × position
   field, a node–flow table.
3. **What is n?** Per group for comparisons, total for distributions, and the
   number of points for scatter density.
4. **What is the strongest encoding?** Position along a common scale, then
   length, then angle/area, then colour. Gradient is last and never primary.
5. **What uncertainty matters?** Between-unit spread, precision of an estimate,
   an interval, ensemble spread or a test result. They are not interchangeable.

## 2. Expanded decision tree

```
Q1. Distribution of one variable
├─ n < 20 → strip/dot + median and IQR; annotate every point
├─ 20–49 → box + points; violin only after checking unimodality
├─ 50–199 → box, violin or raincloud; show n and median
└─ ≥ 200 → histogram, KDE or ECDF; add median/IQR annotation

Q2. Compare groups
├─ 2 independent groups → dot/box + CI + standardised effect size
├─ 2 paired groups → slope/paired dot plot, not two independent bars
├─ 3–8 groups → box/violin/raincloud; order by median or a meaningful sequence
├─ ≥ 9 groups → small multiples or a dot plot with a shared scale
└─ ≥ 2 factors → facet grid or interaction plot; never 3D bars

Q3. Relationship between two variables
├─ continuous × continuous → scatter + regression; hexbin above 1,000 points
├─ ordinal × ordinal → Spearman correlation or rank scatter
├─ categorical × categorical → mosaic plot or grouped bar of proportions
└─ one variable has a detection limit → censored-data plot, not a scatter of zeros

Q4. Time trend
├─ one or few series → line; CI ribbon when uncertainty exists
├─ many series → small multiples; a spaghetti plot is not a comparison
├─ irregular sampling → real time axis with visible gaps
└─ time × position → Hovmöller (see advanced-charts.md)

Q5. Composition
├─ one snapshot, ≤ 5 parts → stacked bar or donut
├─ one snapshot, > 5 parts → sorted bar, not a pie
├─ over time → stacked area; parts must sum to a constant
└─ flows between nodes → Sankey (see advanced-charts.md)

Q6. Multivariate structure
├─ ≤ 8 variables → correlation matrix and/or pair plot
├─ many variables → PCA biplot or parallel coordinates
└─ hypothesis test on groups → ordination with group ellipses, stated method

Q7. Model evaluation
├─ correlation + variability → Taylor diagram
├─ bias + error → target diagram
├─ conditional fit → residual vs fitted + QQ
└─ forecast horizon → error by lead time, not one aggregate score

Q8. Frequency content
├─ stationary → FFT spectrum
├─ time-varying → spectrogram
└─ short transient → wavelet or a zoomed spectrogram with stated window
```

## 3. Sample-size thresholds and why they exist

These are engineering thresholds, not laws. They prevent density estimates
from being drawn where no density can be estimated.

| Per-group n | Distribution mark | Optional addition | Do not use | Rationale |
|---|---|---|---|---|
| 1–9 | Dot/strip with jitter | Median line, individual labels | Box, violin, KDE, SD | Quartiles and bandwidth are unstable |
| 10–19 | Dot/strip + median/IQR | Box with all points | Violin, KDE | Tails cannot be estimated |
| 20–29 | Box + strip | Median/IQR; violin only after a bandwidth/unimodality check | KDE | Box is robust; density still noisy |
| 30–49 | Box or violin | Raincloud | KDE with automatic bandwidth | Violin becomes interpretable at ~30 |
| 50–199 | Box, violin or raincloud | Histogram inset | Dense strip of every point | Summary and shape both work |
| 200–999 | Histogram, KDE or ECDF | Box inset | Fully overplotted strip | Individual points saturate |
| ≥ 1,000 | Histogram, KDE or ECDF | Summary statistics | Scatter without binning | Overplotting hides density |

Scatter thresholds:

| n points | Mark | Note |
|---|---|---|
| < 200 | Scatter, small markers | Alpha 0.6–0.9; no trend line required |
| 200–1,000 | Scatter with alpha and size 4–8 | Add marginal density if shape matters |
| 1,000–100,000 | Hexbin or 2D histogram | Label the colourbar as count or density |
| > 100,000 | Rasterised/density engine | Datashader or equivalent; keep a static fallback |

Violin caveat: a violin is a mirrored KDE. With n < 30 the bandwidth choice can
create or erase modes. If a violin is used, state the bandwidth rule and check
that the shape survives two reasonable bandwidths.

## 4. Chart catalogue

| Chart | Best for | Data shape | Minimum n | Encoding | Avoid when |
|---|---|---|---|---|---|
| Line | Trend, trajectory | Ordered x, continuous y | 2 | Position | x is unordered categories |
| Bar | Magnitude comparison | Categorical x, non-negative y | 1 per category | Length from zero | Values are signed changes around a baseline |
| Histogram | Distribution shape | One continuous variable | 50 (200 preferred) | Area/count per bin | n < 50; bin width arbitrary |
| Scatter | Relationship, clusters | Two continuous variables | 10 | Position | Overplotting exceeds ~1,000 points |
| Area | Cumulative total | Ordered x, non-negative y | 2 | Area from zero | Parts do not sum to a meaningful total |
| Pie/donut | Part-to-whole snapshot | ≤ 5 categories, one time point | 1 | Angle/area | More than 5 parts; comparison across pies |
| Box | Robust summary | Continuous y by category | 5 per group | Position + IQR | Distribution is multimodal or n < 5 |
| Violin | Shape by group | Continuous y by category | 30 per group | Width = density | n < 30; bounded data with boundary pile-up |
| Raincloud | Shape + summary + points | Continuous y by category | 20 per group | Position + density + points | Too many groups for the canvas |
| KDE | Smooth density | One continuous variable | 200 | Height | Bounded support without boundary correction |
| ECDF | Whole distribution, quantiles | One continuous variable | 20 | Cumulative position | Reader needs local density shape |
| Error bar | Precision or spread | Estimate + uncertainty | 1 estimate | Length | Quantity (SD/SE/CI) is not named |
| Confidence interval | Interval estimate | Estimate + CI | 1 estimate | Band or bar | Level and method are omitted |
| Regression | Conditional relationship | x, y, model | 20 | Line + band | Model form is not stated |
| Correlation matrix | Pairwise association | 3–15 variables | 20 per pair | Diverging colour | Causal language; mixed units |
| Pair plot | Pairwise structure | 3–8 variables | 50 | Position + colour | More than 8 variables; tiny panels |
| PCA biplot | Low-dimensional structure | Multivariate samples | 30 | Position + arrows | Standardisation or variance explained is omitted |
| Taylor diagram | Model skill | Obs + ≥ 2 models | 30 | Angle + radius | Absolute and normalised versions are mixed |
| Target diagram | Bias vs error | Obs + ≥ 2 models | 30 | Position + radii | Normalisation is omitted |
| Hovmöller | Propagation | Time × ordered position | 50 × 20 | Colour | "Space" is unordered categories |
| Spectrogram | Time-varying frequency | 1D signal | 256 samples | Colour | Window and overlap are omitted |
| FFT spectrum | Stationary frequency content | 1D signal | 256 samples | Position | Trend or window is not handled |
| Residual | Model diagnostics | Fitted + residual | 20 | Position | Only a histogram of residuals is shown |
| QQ | Distributional agreement | Sample + reference | 20 | Position | Reference distribution is unnamed |
| Sankey | Conserved flows | Balanced node–flow table | 3 nodes | Width | Flows do not balance; > 8 nodes |
| Parallel coordinates | Multivariate profiles | 3–10 standardised variables | 20 | Position + colour | Units differ and no standardisation |

## 5. Special data structures

| Structure | Wrong default | Correct approach |
|---|---|---|
| Paired before/after | Two independent bars | Slope plot or paired difference with CI |
| Unequal group n | Same-width violins | Show n; use box or dot with group n annotated |
| Zero-inflated counts | Gaussian box/violin | Show zero fraction; consider a two-part or hurdle display |
| Compositional shares | Ordinary correlation of shares | State closure; analyse log-ratios or show shares with a total |
| Ordinal Likert | Mean ± SD bar | Stacked proportion bars or median with IQR |
| Censored values | Plot detection limit as a real zero | Show censoring limit and fraction below it |
| Irregular time | Index axis that hides gaps | Real datetime/duration axis with gaps visible |
| Spatial coordinates | Treat x/y as generic scatter | Route to `scientific-cartography`; this skill does not handle CRS |

## 6. Cross-disciplinary chooser

| Field | Typical question | Default chart | Add |
|---|---|---|---|
| Medicine / pharmacology | Does response change with dose? | Scatter + regression on a stated dose transform | CI band, residual panel, n per dose |
| Biology | Do treatment groups differ? | Raincloud or box + points | Effect size, n, significance test |
| Engineering | Is a sensor drifting? | Line + CI ribbon | Anomaly panel, tolerance band |
| Social science | Are two groups different after adjustment? | Dot plot with CI or coefficient plot | Effect size, model, sample size |
| Psychology | Is a scale distribution skewed? | ECDF or histogram | Median/IQR, floor/ceiling annotation |
| Geoscience | How does a signal propagate? | Hovmöller | Colorbar, slope interpretation |
| Any field | Which model is best? | Taylor or target diagram | Normalisation and model count |

## 7. Code patterns

### ECDF

```python
import numpy as np
import matplotlib.pyplot as plt
from gsvi.presets import matplotlib_rc

values = np.asarray(values, dtype=float)
x = np.sort(values)
y = np.arange(1, x.size + 1) / x.size
with plt.rc_context(matplotlib_rc("nature")):
    fig, ax = plt.subplots()
    ax.step(x, y, where="post", color="#0072B2", linewidth=1.0)
    ax.set_xlabel("Response (a.u.)")
    ax.set_ylabel("Cumulative fraction")
```

### KDE with a stated bandwidth

```python
from scipy.stats import gaussian_kde

kde = gaussian_kde(values, bw_method=0.35)
grid = np.linspace(values.min(), values.max(), 300)
ax.plot(grid, kde(grid), color="#1a1a1a", linewidth=0.9)
ax.set_xlabel("Response (a.u.)")
ax.set_ylabel("Density")
```

State `bw_method` or "Scott's rule" in the caption. Do not compare KDE curves
computed with different bandwidths without saying so.

### Raincloud (density + box + points)

```python
import numpy as np
import matplotlib.pyplot as plt
from gsvi.presets import matplotlib_rc
from gsvi.palettes import get_palette

groups = [g["response"].to_numpy() for _, g in df.groupby("group")]
pos = np.arange(1, len(groups) + 1)
colors = get_palette("okabe-ito").colors
rng = np.random.default_rng(0)

with plt.rc_context(matplotlib_rc("nature")):
    fig, ax = plt.subplots()
    parts = ax.violinplot(groups, positions=pos, widths=0.7, showextrema=False)
    for body, color in zip(parts["bodies"], colors):
        body.set_facecolor(color)
        body.set_edgecolor("#1a1a1a")
        body.set_linewidth(0.5)
        body.set_alpha(0.45)
    ax.boxplot(groups, positions=pos, widths=0.14, patch_artist=True,
               showfliers=False,
               boxprops={"facecolor": "#ffffff", "edgecolor": "#1a1a1a",
                         "linewidth": 0.6},
               whiskerprops={"color": "#1a1a1a", "linewidth": 0.6},
               capprops={"color": "#1a1a1a", "linewidth": 0.6},
               medianprops={"color": "#1a1a1a", "linewidth": 0.9})
    for p, vals, color in zip(pos, groups, colors):
        ax.scatter(p - 0.26 + rng.uniform(-0.09, 0.09, vals.size),
                   vals, s=4, color=color, alpha=0.7, linewidths=0)
    ax.set_xticks(pos, [f"Group {i + 1}" for i in range(len(groups))])
    ax.set_xlim(0.4, len(groups) + 0.6)
    ax.set_xlabel("Group")
    ax.set_ylabel("Response (a.u.)")
```

### Hexbin for dense scatter

```python
from gsvi.palettes import to_cmap

hb = ax.hexbin(x, y, gridsize=30, cmap=to_cmap("batlow"), mincnt=1)
ax.figure.colorbar(hb, ax=ax, label="Count")
ax.set_xlabel("Predictor (unit)")
ax.set_ylabel("Response (a.u.)")
```

`to_cmap` resolves catalog ids such as `batlow`; Matplotlib does not know those
ids on its own, so never pass a bare id to `hexbin`, `imshow` or `pcolormesh`.

### Paired slope plot

```python
for before, after in zip(before_values, after_values):
    ax.plot([0, 1], [before, after], color="#8c8c8c", alpha=0.5, linewidth=0.5)
ax.scatter(np.zeros_like(before_values), before_values, s=10, color="#0072B2")
ax.scatter(np.ones_like(after_values), after_values, s=10, color="#D55E00")
ax.set_xticks([0, 1], ["Before", "After"])
ax.set_xlabel("Condition")
ax.set_ylabel("Measured value (unit)")
```

## 8. Anti-patterns

| Anti-pattern | Why it lies | Replacement |
|---|---|---|
| Bar chart of a distribution | Length from zero hides shape | Histogram, box, ECDF |
| Truncated bar baseline | Exaggerates differences | Zero baseline or dot plot with CI |
| Pie with 12 slices | Angles are hard to compare | Sorted bar |
| 3D bar or pie | Perspective distorts magnitude | 2D bar |
| Dual axis implying correlation | Two scales can create a story | Index both series or use two panels |
| Violin at n = 8 | Bandwidth invents shape | Dot plot |
| Mean ± SE without n | Precision looks better with larger n | State n and use CI or SD as appropriate |
| Rainbow continuous scale | Non-monotonic lightness | Perceptually uniform sequential |
| Gradient on unordered categories | Colour implies order that does not exist | Flat qualitative colours |
| Correlation matrix with no method | Pearson vs Spearman changes the answer | State method and n |
| Regression line without model | A line implies a functional form | State model and uncertainty |
| Hovmöller without a colorbar | Colour has no readable scale | Label the colorbar with units |
