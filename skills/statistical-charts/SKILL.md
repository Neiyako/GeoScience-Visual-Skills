---
name: statistical-charts
description: Domain-neutral statistical chart design for biology, medicine, engineering, social science, geoscience and other fields. Selects a chart from the scientific question and data type, applies sample-size thresholds to distribution marks, fixes axis and uncertainty conventions, and gives gradient recipes that stay tied to a real variable. Use when choosing or building line, bar, histogram, scatter, area, pie/donut, box, violin, raincloud, KDE, ECDF, error-bar, confidence-interval, regression, correlation-matrix, pair-plot, PCA-biplot, Taylor-diagram, target-diagram, Hovmoller, spectrogram, FFT-spectrum, residual, QQ, Sankey or parallel-coordinates figures; when deciding SD vs SE vs CI, ensemble spread or significance annotation; when displaying anomalies and outliers; or when a gradient fill risks replacing a statistical encoding. 触发词：统计图、图表选择、误差棒、置信区间、显著性、箱线图、小提琴图、散点图、相关性、PCA、泰勒图、异常值、梯度填充。
---

# Statistical Charts (Domain-Neutral)

Statistical figures for biology, medicine, engineering, social science,
geoscience and any other field. This skill owns chart grammar, statistical
encodings, axes, uncertainty and gradients. It does **not** assume latitude,
longitude, a CRS or map layers; maps and map furniture belong to
`scientific-cartography`. Every example here uses deterministic synthetic data
(`gsvi.data` fixtures or fixed-seed arrays); nothing downloads or calls a
network.

**Design gate.** Every agent-rendered chart goes through
`gsvi.design.DesignSession` with a shipped preset at `strict` unless the user
approves a documented exception. Colours come from `session.tokens` palette
roles, never from a local hex list or a helper's default; the fixed faces are
Comic Sans MS + Xiaolai. A data-driven gradient must use the preset's
sequential/diverging role. After saving, the session audits the live figure and
the PNG/PDF/SVG artifacts and refuses a failed STRICT delivery. `save_figure`
alone is not design evidence.

## When to use

Use this skill when the request is about:

- choosing a chart from a scientific question, data type and sample size;
- distributions, group comparisons, relationships, trends, composition,
  multivariate structure, model skill, time–frequency content or flows;
- SD vs SE vs CI, ensemble spread, significance annotation, anomaly and
  outlier display;
- gradient fills on bars, lines, ribbons, violins or scatter, and whether the
  gradient encodes a real variable;
- journal, slide, report or teaching figures that are not maps.

Do not use it for CRS, projections, scale bars, north arrows, basemaps or
raster/vector map layers. Do not use it to hide missing data, truncate axes
without disclosure, or decorate unordered categories with gradients.

## Workflow

1. State the scientific question and the decision the figure must support.
2. Inventory the data: variable types, units, n per group, pairing, missingness,
   censoring, anomalies and the uncertainty that matters.
3. Pick the chart from the decision tree below; check the sample-size threshold
   before committing to a distribution mark.
4. Choose the strongest encoding available: position and length first, then
   colour, then gradient. A gradient is never the primary statistical encoding.
5. Choose the uncertainty display (SD, SE, CI, IQR, ensemble band) and write
   its definition into the caption.
6. Choose a preset at `strict` and consume its semantic palette roles:
   categorical, sequential, diverging, cyclic or density. A role substitution
   is a STANDARD exception or CUSTOM tokens, not an agent preference.
7. Fix axes: bar and area baselines, truncation notes, log labels, tick counts,
   units, true minus, no accidental dual axis.
8. Render a synthetic fixture first; only then substitute project data.
9. Save inside the `DesignSession`. `session.save` writes `.meta.json`,
   `.qa.json`, `.design-qa.json` and the artifact set, and blocks a failed
   STRICT design delivery.
10. Inspect the PNG at final print size, in greyscale and under deuteranopia;
    run `gsvi design audit`; iterate at most three rounds and report what remains.

```python
import numpy as np
from gsvi.data import experiment_groups
from gsvi.design import DesignSession
from gsvi.gradients import gradient_bar

df = experiment_groups(n_per=60)
summary = df.groupby("group")["response"].agg(["mean", "std", "count"])
sem = summary["std"] / np.sqrt(summary["count"])
x = np.arange(len(summary))

with DesignSession("nature", level="strict") as session:
    tokens = session.tokens
    fig, ax = session.subplots()
    gradient_bar(
        ax, x, summary["mean"].to_numpy(), width=0.6,
        cmap=tokens.role_cmap("sequential"),
        lighten=float(tokens.gradient.get("lighten", 0.30)))
    ax.errorbar(x, summary["mean"], yerr=1.96 * sem, fmt="none",
                ecolor=tokens.ink.get("primary", tokens.axes_edgecolor),
                capsize=2, linewidth=0.8)
    # Required: gradient helpers restore pre-call limits; set the view afterwards.
    ax.set_xlim(-0.6, len(x) - 0.4)
    ax.set_ylim(0, float((summary["mean"] + 1.96 * sem).max()) * 1.18)
    ax.set_xticks(x, summary.index)
    ax.set_xlabel("Group")
    ax.set_ylabel("Response (a.u.)")
    result = session.save(
        fig, "out/groups", formats=("png", "pdf"),
        meta={"title": "Group means with 95% CI"})
print(result["design_qa"]["verdict"])
```

## Decision rules

### By scientific question and data type

```
Scientific question
├─ How is one variable distributed?
│  ├─ n < 20 per group → strip/dot + median and IQR
│  ├─ 20–199 → box, violin or raincloud (+ all points when n < 50)
│  └─ ≥ 200 → histogram, KDE or ECDF
├─ Do groups differ?
│  ├─ 2 groups → dot/box + effect size + CI
│  ├─ 3–8 groups → box/violin/raincloud with n shown
│  └─ ≥ 2 factors → facet or interaction plot, never a 3D bar chart
├─ Is there a relationship between two variables?
│  ├─ both continuous → scatter (+ regression); n > 1,000 → hexbin/2D histogram
│  ├─ ordinal → rank correlation or cumulative curve
│  └─ categorical × categorical → mosaic or grouped bar
├─ How does a variable change over time?
│  ├─ one series → line (+ CI ribbon); many series → small multiples
│  └─ time × ordered position → Hovmöller
├─ What is the composition?
│  ├─ one snapshot, ≤ 5 parts → stacked bar or donut
│  └─ over time → stacked area
├─ What is the multivariate structure?
│  ├─ pairwise → correlation matrix or pair plot
│  └─ low-dimensional projection → PCA biplot
├─ How good is a model?
│  ├─ correlation + variability → Taylor diagram
│  ├─ bias + error → target diagram
│  └─ diagnostics → residual plot + QQ plot
├─ What frequencies are present?
│  ├─ stationary signal → FFT spectrum
│  └─ time-varying signal → spectrogram
└─ How do quantities flow between categories?
   ├─ conserved flows → Sankey
   └─ many variables across units → parallel coordinates
```

### Sample-size thresholds

| n per group | Preferred distribution mark | Also show | Avoid | Reason |
|---|---|---|---|---|
| < 20 | Dot/strip plot with jitter | Median, IQR, every point | Violin, KDE | Density cannot be estimated from a handful of points |
| 20–49 | Box plot | All points or a strip | Violin without a unimodality check | Quartiles are stable; tails are not |
| 50–199 | Box, violin or raincloud | n and median/IQR | Histogram alone | Both summary and shape are readable |
| 200–999 | Histogram, KDE or ECDF | Median/IQR annotation | Dense strip overplot | Individual points stop being readable |
| ≥ 1,000 | Histogram, KDE or ECDF | Summary inset, n | Scatter without binning/density | Overplotting saturates the mark |

Two-dimensional scatter: < 200 points can be drawn directly; 200–1,000 use
small markers and alpha; 1,000–100,000 use hexbin or a 2D histogram;
> 100,000 rasterise or use a density engine (see `ENGINE_SELECTION.md`).

### Chart catalogue

| Chart | Question | Data shape | Non-negotiable rule |
|---|---|---|---|
| Line | Trend over time or order | Ordered x, continuous y | Real spacing; state gaps; no smoothing without a stated method |
| Bar | Compare magnitudes | Categorical x, non-negative y | Baseline zero; signed changes around a non-zero baseline need a dot plot |
| Histogram | Distribution shape | One continuous variable, n ≥ 200 | State bin width; no unequal bins without a reason |
| Scatter | Relationship | Two continuous variables | Show n; bin or density when overplotted |
| Area | Cumulative magnitude | Ordered x, non-negative y | Baseline zero; stacked parts must sum to the total |
| Pie / donut | Part-to-whole snapshot | ≤ 5 categories, one time point | No 3D, no gradient, no more than 5 slices |
| Box | Robust summary | Continuous y by group | Show n; whiskers defined (1.5 IQR default) |
| Violin | Distribution shape by group | n ≥ 30 per group | State that width is density; do not read tails as data |
| Raincloud | Distribution + summary + points | 20–500 per group | Points, box and density must share one scale |
| KDE | Smooth density | n ≥ 200 per group | State bandwidth and boundary handling |
| ECDF | Whole distribution | Any n, especially skewed | No smoothing; useful for quantiles and dominance |
| Error bar | Precision or spread | Estimate + SD/SE/CI | Say which quantity; n in caption |
| Confidence interval | Interval estimate | Estimate + CI level/method | Ribbon or bar with the level stated |
| Regression | Conditional relationship | x, y, model form | Show fit and uncertainty; report model, not only p |
| Correlation matrix | Pairwise association | 3–15 variables, rows = samples | Diverging palette centred at 0; state Pearson or Spearman |
| Pair plot | Pairwise structure | 3–8 variables | Shared limits per row/column; larger canvas |
| PCA biplot | Low-dimensional structure | Multivariate samples | State standardisation and variance explained; arrows are arbitrary length |
| Taylor diagram | Model skill | Obs + ≥ 2 models | Normalise consistently; label correlation and σ ratio |
| Target diagram | Bias vs error | Obs + ≥ 2 models | State normalisation; circles are total RMSD |
| Hovmöller (Hovmoller) | Propagation in time × position | 2D field, one value | "Space" is any ordered coordinate; no map projection implied |
| Spectrogram | Time-varying frequency | 1D signal, n ≥ 256 | State window, overlap and dB convention |
| FFT spectrum | Stationary frequency content | 1D signal, n ≥ 256 | State detrending, window, Nyquist and normalisation |
| Residual | Model diagnostics | Fitted + residual | Plot residual vs fitted; include zero and ±2 SD lines |
| QQ | Distributional agreement | Sample + reference distribution | n ≥ 20; name the reference distribution |
| Sankey | Conserved flows | Balanced node/flow table | Flows must balance; ≤ 8 nodes; no decorative gradient |
| Parallel coordinates | Multivariate profiles | 3–10 standardised variables | Standardise when units differ; colour by one variable only |

### Axis rules

- **Bar and stacked area: baseline zero.** A bar encodes magnitude by length;
  a truncated bar exaggerates. If the story is a small change around a
  non-zero baseline, use a dot plot with an interval, not a truncated bar.
- **Truncation is allowed only for line/scatter axes, only with disclosure.**
  Put the limits or a break marker in the figure and the caption; never crop
  to make a difference look larger.
- **Log scales only for positive values.** Label the axis `log10(x)` or state
  "log scale"; show ticks as powers; use `symlog` when zero must stay visible;
  state that a log transform changes what slope means.
- **Dual axis: avoid by default.** If two units are unavoidable, label both
  axes with units and match series colours; never imply correlation by
  crossing curves; consider indexing both series to a common baseline instead.
- **Time on a real time axis** unless sampling is regular and the axis is
  labelled as a sample index. Irregular gaps must stay visible.
- **3–7 major ticks per axis**, units in the axis label, a thin space before
  units (`25.3 °C`), a true minus sign, and no 3D bars or pies.

### Colour and gradient rules

| Data semantics | Palette role | Example ids |
|---|---|---|
| Unordered categories | Qualitative, ≤ 8 | `okabe-ito`, `gsvi-earth`, `Set2` |
| Ordered magnitude | Sequential | `batlow`, `viridis`, `cividis`, `gsvi-monsoon` |
| Signed deviation, meaningful zero | Diverging, centred at 0 | `vik`, `gsvi-anomaly`, `gsvi-temperature`, `RdBu` |
| Phase or direction | Cyclic | `twilight`, `gsvi-windrose` |
| Point density | Density | `inferno`, `gsvi-density-ink` |

- A colour that encodes a variable needs a colorbar or a labelled legend.
- A gradient must not replace length, position, area or an interval mark.
- `gradient_bar` and `gradient_barh` normalise by `abs(value)`; use them for
  non-negative magnitudes only. For signed values use plain bars with
  `TwoSlopeNorm(vcenter=0)` and a diverging palette.
- Never gradient-fill unordered categories, never interpolate a qualitative
  palette, and never use rainbow/jet for a continuous field.
- After `gradient_bar`, `gradient_barh`, `gradient_histogram`,
  `gradient_violin`, `gradient_polygon` or `gradient_fill_between`, set the
  axis limits explicitly. These helpers use `imshow`; without explicit limits
  the tight output canvas can inflate (a measured 1051 × 708 px figure once
  became 1071 × 17,991 px). This is a display bug, not a data bug.

### Uncertainty rules

| Quantity | What it encodes | Use when | Never |
|---|---|---|---|
| SD | Spread of observations | Showing unit-to-unit variability | Call it the "error of the mean" |
| SE | Precision of the mean | Comparing means, with n stated | Show SE while hiding n |
| 95% CI | Interval estimate | Mean or effect estimate | Treat overlap as proof of no difference |
| IQR / 2.5–97.5% | Robust spread | Skewed data or small n | Assume normality |
| Ensemble band | Model or member spread | ≥ 10 members; state member count | Show only the ensemble mean |
| Significance | Result of a named test | Test, n and multiplicity stated | Stars without a test or effect size |

Detailed formulas, bootstrap recipes and annotation code live in
`references/uncertainty.md`.

### Anomalies and outliers

- Define the anomaly baseline in the caption (climatology, control mean,
  pre-treatment) and use a diverging palette centred at zero.
- Never delete outliers silently. Show them or state the exclusion rule
  (1.5 IQR, 3 SD, domain threshold) and show the rule in the figure or caption.
- With n < 50, plot every point. Use median/IQR or MAD for robust summaries.
- If values are clipped or winsorised, say so and give the percentile bounds.

## Engine and tooling

Matplotlib is the primary engine; Seaborn is acceptable for quick statistical
layers, and R/ggplot2 when the analysis is R-first. Plotly/Altair are for
interactive exploration, not for unverified print export. See
`ENGINE_SELECTION.md` for the full matrix.

| Module | Use |
|---|---|
| `gsvi.design` | `DesignSession`, `DesignTokens`, adapters, auditor, STRICT delivery gate |
| `gsvi.presets` | Token source; `matplotlib_rc` and Plotly/ggplot/CSS exports for legacy code |
| `gsvi.style` | `figure`, `subplots`, `panel_labels`, `add_colorbar`, `significance_bracket`, `despine` |
| `gsvi.gradients` | `gradient_bar`, `gradient_barh`, `gradient_histogram`, `gradient_line`, `gradient_fill_between`, `gradient_violin`, `gradient_scatter`, `gradient_polygon` |
| `gsvi.palettes` | `get_palette`, `to_cmap`, `analyze`, `register_colormaps` |
| `gsvi.data` | Deterministic synthetic fixtures; no network |
| `gsvi.render` | Legacy `save_figure`, `save_animation`; the design gate is `DesignSession.save` |
| `gsvi.qa` | `check`, `aggregate`, `write_report`, `to_markdown`; verdict vocabulary |

### Synthetic fixtures

| Function | Returns | Typical chart |
|---|---|---|
| `experiment_groups(n_per=60)` | 3 groups × n, covariate, batch | Box, violin, raincloud, ANCOVA scatter |
| `sensor_series(n=365)` | 3 sensors × days with `ci_low`/`ci_high` | Line, CI ribbon, anomaly |
| `multivariate_sample(n=240)` | 6 correlated features, 2 groups | Correlation, pair plot, PCA, parallel coordinates |
| `model_ensemble(n=140)` | Observations + 4 models | Taylor, target, residual |
| `dose_response(n=90)` | 6 doses × 15 replicates | Regression, log axis, residual |
| `composition_series(n=24)` | 4 shares summing to 1 | Stacked area, donut, Sankey input |
| `time_space_field()` | 240 × 120 propagating wave | Hovmöller |

### Presets

| Preset | Use | Avoid |
|---|---|---|
| `nature` | Journal figures, multi-panel comparisons | Playful outreach |
| `science` | Serif, print-first spectra and time series | Dense map panels |
| `minimal` | Slides, reports, editorial layouts | Dense multi-panel figures |
| `comic` | Teaching and explainers | Journal or grant submission |
| `chinese-academic` | 中文学位论文、基金申请、双语报告 | Purely English journal submission |
| `editorial` | Features and annual reports | Dense journal multi-panels |

### Commands

```bash
.venv/bin/python -m gsvi preset --name nature --format rc
.venv/bin/python -m gsvi palette-analyze --id vik --json
.venv/bin/python -m gsvi font-check --preset nature --preview out/fonts.png
.venv/bin/python -m gsvi design audit out/groups.png out/groups.pdf out/groups.svg --preset nature
.venv/bin/python -m gsvi qa out/groups.png --json-out out/groups.qa.json
```

## Quality gates

`DesignSession.save(..., run_qa=True)` writes `.qa.json`,
`.visual-qa.json`, `.scientific-qa.json` (when supplied) and
`.design-qa.json`. Each verdict is `PASS`, `CONDITIONAL_PASS`, `FAIL`,
`INSUFFICIENT_EVIDENCE` or `NOT_RUN`; a check-level `not_run` is not a pass.
A `CONDITIONAL_PASS` needs a written reason; a `FAIL` blocks release.

| Gate | Pass condition | Evidence |
|---|---|---|
| Uncertainty defined | Caption names SD, SE, CI level or ensemble size | Caption text and `.meta.json` |
| n visible | n per group or total n shown | Figure annotation or caption |
| Axis integrity | Bar/area baseline zero; truncation disclosed; log stated | Axis limits and caption |
| Colour integrity | Colorbar or legend present; palette role matches semantics | `palette-analyze --json` |
| Gradient honesty | Gradient maps to a variable, not a category | Colorbar label or single-colour mark |
| Distribution honesty | Mark matches n thresholds above | Workflow step 3 |
| Outliers | Shown or exclusion rule stated | Figure and caption |
| Output | 300–600 dpi, vector where required, text inside canvas | `.qa.json` and visual check |

```bash
.venv/bin/python -m gsvi qa out/groups.png --json-out out/groups.qa.json
.venv/bin/python -m gsvi palette-analyze --id vik --json
.venv/bin/python -m gsvi font-check --preset nature --preview out/fonts.png
```

Open the PNG, not only the code; check at final print width, in greyscale and
under deuteranopia. Stop after three iterations and report what remains.

## References

- `references/chart-selection.md` — expanded decision tree, sample-size
  thresholds, 26-chart catalogue and anti-patterns.
- `references/gradient-by-chart.md` — gradient types, per-chart recipes,
  signed-value handling, palette roles and the limit-setting requirement.
- `references/uncertainty.md` — SD/SE/CI formulas, bootstrap, ensemble bands,
  significance annotation, anomaly and outlier display.
- `references/advanced-charts.md` — correlation, pairs, PCA, Taylor, target,
  residual, QQ, Hovmöller, spectrogram, FFT, Sankey, parallel coordinates and
  cross-disciplinary worked examples.

The repository gallery for this skill is `examples/statistical/`;
`SKILL_INDEX.md` names `examples/statistical/output/01_gradient_bar.png` as
the QA smoke path. Open those outputs instead of copying figures into this
skill. All gallery data are synthetic.
