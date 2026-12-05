# Advanced Charts

This reference covers charts that need more than a mark and an axis:
multivariate structure, model evaluation, time–frequency analysis, flows and
worked interdisciplinary examples. All code uses `gsvi` APIs and synthetic
data. Nothing downloads or calls a network.

## 1. Multivariate structure

### 1.1 Correlation matrix

Use a correlation matrix when the question is "which variables move together?"
It is not a causal diagram and it is not a substitute for scatter plots.

Rules:

- State **Pearson** (linear, approximately normal) or **Spearman** (monotonic,
  ordinal, robust to outliers).
- Show n per pair or state the complete-case n. Pairwise deletion changes the
  effective sample and can create inconsistent matrices.
- Use a diverging palette with `vmin=-1, vmax=1`; zero must be neutral.
- Do not annotate every cell in a large matrix. Annotate when ≤ 8 variables and
  the canvas allows 7 pt text.
- With many tests, report a corrected threshold or label the matrix as
  exploratory.
- Order variables by a meaningful grouping or hierarchical clustering, not by
  accident; state the ordering rule.

```python
import numpy as np
import matplotlib.pyplot as plt
from gsvi.presets import matplotlib_rc
from gsvi.palettes import to_cmap
from gsvi.data import multivariate_sample
from gsvi.style import add_colorbar

df = multivariate_sample(n=240)
features = [f"Feature {i}" for i in range(1, 7)]
X = df[features].to_numpy(dtype=float)
corr = np.corrcoef(X.T)

with plt.rc_context(matplotlib_rc("nature")):
    fig, ax = plt.subplots()
    im = ax.imshow(corr, cmap=to_cmap("vik"), vmin=-1, vmax=1)
    ax.set_xticks(range(len(features)), [f"F{i}" for i in range(1, 7)],
                  rotation=45, ha="right")
    ax.set_yticks(range(len(features)), [f"F{i}" for i in range(1, 7)])
    ax.set_xlabel("Variable")
    ax.set_ylabel("Variable")
    add_colorbar(fig, im, ax, preset="nature", label="Pearson r")
```

### 1.2 Pair plot

A pair plot is a small-multiple scatter matrix with distributions on the
diagonal. It is for 3–8 variables, not for 20.

Rules:

- Share x limits within a column and y limits within a row; otherwise shapes
  are not comparable.
- Colour by at most eight groups; overlay group medians or contours only when
  they add information.
- Above ~1,000 rows, sample or use hexbin; a pair plot of 100,000 points is a
  solid block.
- A pair plot at 89 mm is unreadable. Use 160–183 mm or split the matrix.
- Structural QA may report tick-label overlap and "missing" internal axis labels
  because a pair plot shares labels at the margins. Record that reason when
  accepting a `CONDITIONAL_PASS`; still open the PNG and check the margins.

```python
groups = ["Group A", "Group B"]
colors = ["#0072B2", "#D55E00"]
show = features[:3]

with plt.rc_context(matplotlib_rc("nature")):
    fig, axes = plt.subplots(3, 3, figsize=(6.0, 6.0))
    for i in range(3):
        for j in range(3):
            ax = axes[i, j]
            if i == j:
                for color, group in zip(colors, groups):
                    mask = (df["group"] == group).to_numpy()
                    ax.hist(df.loc[mask, show[i]], bins=20, density=True,
                            color=color, alpha=0.5, linewidth=0)
            else:
                for color, group in zip(colors, groups):
                    mask = (df["group"] == group).to_numpy()
                    ax.scatter(df.loc[mask, show[j]], df.loc[mask, show[i]],
                               s=5, color=color, alpha=0.6, linewidths=0)
            if i == 2:
                ax.set_xlabel(show[j])
            if j == 0:
                ax.set_ylabel(show[i])
    for j in range(3):
        lo = min(axes[i, j].get_xlim()[0] for i in range(3) if i != j)
        hi = max(axes[i, j].get_xlim()[1] for i in range(3) if i != j)
        for i in range(3):
            axes[i, j].set_xlim(lo, hi)
    for i in range(3):
        lo = min(axes[i, j].get_ylim()[0] for j in range(3) if j != i)
        hi = max(axes[i, j].get_ylim()[1] for j in range(3) if j != i)
        for j in range(3):
            if i != j:
                axes[i, j].set_ylim(lo, hi)
```

### 1.3 PCA biplot

PCA is a projection, not a discovery machine. State the standardisation, the
variance explained and the loading scaling.

Rules:

- Centre every variable. Standardise (z-score) when units differ; otherwise
  the largest-variance variable dominates.
- Compute the SVD of the centred matrix: `X = U S Vt`. Scores are `U S`;
  loadings are `Vt`.
- Report the percentage of variance on each axis: `S**2 / sum(S**2)`.
- Arrow length has no absolute meaning; it depends on the arbitrary biplot
  scaling. Use arrows for direction, not for precise magnitude.
- Component sign is arbitrary. Do not interpret "PC1 positive means healthy"
  unless the loading direction supports it.
- Do not draw confidence ellipses unless you state the method and level.

```python
X = df[features].to_numpy(dtype=float)
X = (X - X.mean(axis=0)) / X.std(axis=0, ddof=1)   # z-score for mixed units
U, S, Vt = np.linalg.svd(X, full_matrices=False)
scores = U[:, :2] * S[:2]
loadings = Vt[:2].T
explained = S**2 / np.sum(S**2)
arrow_scale = 1.6 * np.abs(scores).max() / np.abs(loadings).max()

with plt.rc_context(matplotlib_rc("nature")):
    fig, ax = plt.subplots()
    for color, group in zip(colors, groups):
        mask = (df["group"] == group).to_numpy()
        ax.scatter(scores[mask, 0], scores[mask, 1], s=12, color=color,
                   alpha=0.75, label=group, linewidths=0)
    for j, name in enumerate(features):
        ax.annotate("", xy=(loadings[j, 0] * arrow_scale,
                            loadings[j, 1] * arrow_scale),
                    xytext=(0, 0),
                    arrowprops={"arrowstyle": "->", "color": "#1a1a1a", "lw": 0.6})
        ax.text(loadings[j, 0] * arrow_scale * 1.06,
                loadings[j, 1] * arrow_scale * 1.06,
                name.replace("Feature ", "F"), fontsize=6, clip_on=True)
    lim = max(np.abs(scores).max(), np.abs(loadings * arrow_scale).max()) * 1.18
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_xlabel(f"PC1 ({explained[0]:.0%} variance)")
    ax.set_ylabel(f"PC2 ({explained[1]:.0%} variance)")
    ax.legend(frameon=False)
```

### 1.4 Parallel coordinates

Parallel coordinates show profiles across many standardised variables. They
are a screening tool, not a significance test.

Rules:

- Standardise each variable when units differ; otherwise the axis scales are
  incomparable.
- Order axes by meaning or correlation, not alphabetically.
- Colour by one variable or one group; do not colour every line by a different
  gradient.
- Use alpha 0.1–0.3 and thin lines; above ~500 lines the plot becomes a texture.
- Do not read crossings as interactions without a model.

```python
Z = (X[:, :4] - X[:, :4].mean(axis=0)) / X[:, :4].std(axis=0, ddof=1)

with plt.rc_context(matplotlib_rc("nature")):
    fig, ax = plt.subplots()
    for color, group in zip(colors, groups):
        mask = (df["group"] == group).to_numpy()
        ax.plot(np.arange(4), Z[mask].T, color=color, alpha=0.18, linewidth=0.4)
    ax.set_xticks(np.arange(4), [f"F{i}" for i in range(1, 5)])
    ax.set_xlabel("Variable")
    ax.set_ylabel("Standardised value (z)")
```

## 2. Model evaluation

### 2.1 Taylor diagram

A Taylor diagram places each model by three related quantities:

- angle `theta = arccos(r)`, where `r = corr(obs, model)`;
- radius `s = sd(model) / sd(obs)` (normalised) or `sd(model)` (absolute);
- distance from the reference point `(theta=0, radius=1)` equals the centred
  RMSD divided by `sd(obs)`.

Formulas:

```text
centered_RMSD^2 = sd_model^2 + sd_obs^2 - 2 * sd_model * sd_obs * r
```

Reading rules:

- A model at the reference point has perfect correlation and identical
  variability.
- A model on the unit arc has the right variability but imperfect correlation.
- A model far from the reference has a large centred RMSD.
- A model can have high correlation and still be far from the reference because
  its variability is wrong. Say which failure mode dominates.

```python
import numpy as np
import matplotlib.pyplot as plt
from gsvi.presets import matplotlib_rc
from gsvi.data import model_ensemble

df = model_ensemble(n=140)
obs = df["observation"].to_numpy(dtype=float)
models = [c for c in df.columns if c != "observation"]
colors = ["#E69F00", "#56B4E9", "#009E73", "#D55E00"]

with plt.rc_context(matplotlib_rc("nature")):
    fig = plt.figure()
    ax = fig.add_subplot(projection="polar")
    ax.set_thetamin(0)
    ax.set_thetamax(180)
    for color, name in zip(colors, models):
        model = df[name].to_numpy(dtype=float)
        r = float(np.corrcoef(obs, model)[0, 1])
        ratio = float(model.std(ddof=0) / obs.std(ddof=0))
        ax.scatter(np.arccos(r), ratio, s=28, color=color, label=name,
                   edgecolor="#1a1a1a", linewidth=0.4, zorder=3)
    ax.scatter([0], [1], marker="*", s=70, color="#1a1a1a",
               label="Observation", zorder=4)
    ticks = [0, 30, 60, 90, 120, 150, 180]
    ax.set_thetagrids(ticks, labels=[f"{np.cos(np.deg2rad(t)):.2f}" for t in ticks])
    ax.set_rlabel_position(22.5)
    ax.set_xlabel("Normalised standard deviation")
    ax.set_ylabel("σ / σ_ref", labelpad=14)
    ax.legend(loc="upper right", bbox_to_anchor=(1.28, 1.05),
              frameon=False, fontsize=6)
```

Caption pattern: "Taylor diagram, statistics normalised by the observed
standard deviation; correlation is the angular coordinate; radial distance is
the standard-deviation ratio; the star is the observation."

### 2.2 Target diagram

The target diagram separates bias from random error:

- x-axis: `bias / sd(obs)`, signed;
- y-axis: `centered_RMSD / sd(obs)`, non-negative;
- distance from the origin: `total_RMSD / sd(obs)`.

```python
import matplotlib.pyplot as plt
import numpy as np
from gsvi.presets import matplotlib_rc
from gsvi.data import model_ensemble

df = model_ensemble(n=140)
obs = df["observation"].to_numpy(dtype=float)
sigma_o = obs.std(ddof=0)
models = [c for c in df.columns if c != "observation"]
colors = ["#E69F00", "#56B4E9", "#009E73", "#D55E00"]

with plt.rc_context(matplotlib_rc("nature")):
    fig, ax = plt.subplots()
    for color, name in zip(colors, models):
        model = df[name].to_numpy(dtype=float)
        r = float(np.corrcoef(obs, model)[0, 1])
        ratio = float(model.std(ddof=0) / sigma_o)
        bias = float((model.mean() - obs.mean()) / sigma_o)
        crmse = float(np.sqrt(ratio**2 + 1 - 2 * ratio * r))
        ax.scatter(bias, crmse, s=28, color=color, label=name,
                   edgecolor="#1a1a1a", linewidth=0.4, zorder=3)
    for radius in (0.5, 1.0, 1.5):
        ax.add_patch(plt.Circle((0, 0), radius, fill=False, color="#8c8c8c",
                                linewidth=0.5, linestyle="--", zorder=1))
    ax.axhline(0, color="#1a1a1a", linewidth=0.5)
    ax.axvline(0, color="#1a1a1a", linewidth=0.5)
    ax.set_aspect("equal")
    ax.set_xlabel("Normalised bias")
    ax.set_ylabel("Normalised centered RMSD")
    ax.legend(frameon=False, fontsize=6)
```

Reading rules:

- The origin is perfect: zero bias and zero random error.
- A point on the vertical axis has no bias but may still have large random
  error.
- A point on the horizontal axis has no random error but a systematic offset.
- State whether radii are total RMSD or centered RMSD; do not mix.

### 2.3 Residual plot

Plot residuals against fitted values, not against the response. Include a zero
line and ±2 SD reference lines. Look for curvature, fanning, clusters and
influential points.

```python
import numpy as np
import matplotlib.pyplot as plt
from gsvi.presets import matplotlib_rc
from gsvi.data import dose_response

df = dose_response(n=90)
dose = df["dose"].to_numpy(dtype=float)
response = df["response"].to_numpy(dtype=float)
x = np.log1p(dose)
y = response
coef = np.polyfit(x, y, 1)
fitted = np.polyval(coef, x)
residual = y - fitted
sd = residual.std(ddof=1)

with plt.rc_context(matplotlib_rc("nature")):
    fig, ax = plt.subplots()
    ax.scatter(fitted, residual, s=9, color="#0072B2", alpha=0.7, linewidths=0)
    ax.axhline(0, color="#1a1a1a", linewidth=0.6)
    ax.axhline(2 * sd, color="#8c8c8c", linewidth=0.5, linestyle="--")
    ax.axhline(-2 * sd, color="#8c8c8c", linewidth=0.5, linestyle="--")
    ax.set_xlabel("Fitted value (a.u.)")
    ax.set_ylabel("Residual (a.u.)")
```

### 2.4 QQ plot

A QQ plot compares sample quantiles with a reference distribution. It answers
"how far from this distribution are the tails?" It does not prove normality.

Rules:

- Name the reference distribution and its estimated parameters.
- n ≥ 20; below that the plot is suggestive at best.
- Read tail departures: points above the line at the right indicate a heavy
  right tail; below at the left indicates a heavy left tail.
- Do not use QQ alone to choose a transformation; pair it with residual and
  domain reasoning.

```python
from scipy import stats

(osm, osr), (slope, intercept, r_value) = stats.probplot(residual, dist="norm")
ax.scatter(osm, osr, s=9, color="#0072B2", alpha=0.7, linewidths=0)
ax.plot(osm, slope * osm + intercept, color="#1a1a1a", linewidth=0.6)
ax.set_xlabel("Theoretical normal quantile")
ax.set_ylabel("Sample quantile")
```

## 3. Time and frequency

### 3.1 Hovmöller diagram

A Hovmöller diagram shows one value as colour on a time × position grid. Use it
when propagation, phase speed or a moving front is the question.

The "position" axis is any ordered coordinate: distance along a transect,
depth, station index, sensor position or a generic spatial coordinate. This
skill makes **no** assumption about latitude, longitude or a CRS; if the
position axis is a real map coordinate, route the map parts to
`scientific-cartography`.

```python
import matplotlib.pyplot as plt
from gsvi.presets import matplotlib_rc
from gsvi.palettes import to_cmap
from gsvi.data import time_space_field
from gsvi.style import add_colorbar

time, position, field, meta = time_space_field()

with plt.rc_context(matplotlib_rc("nature")):
    fig, ax = plt.subplots()
    mesh = ax.pcolormesh(time, position, field.T, cmap=to_cmap("batlow"),
                         shading="auto")
    add_colorbar(fig, mesh, ax, preset="nature", label="Amplitude (unit)")
    ax.set_xlabel("Time step")
    ax.set_ylabel("Position (unit)")
```

Reading rules:

- A tilted band means propagation. The slope of the band in position per unit
  time (`d(position)/dt`) is the phase speed; the sign gives the direction.
- A vertical band is a standing oscillation or an instantaneous change.
- A horizontal band is a persistent feature at one position.
- Use a diverging palette only when the field is signed with a meaningful zero;
  otherwise use a sequential palette.
- State units and the sampling interval; a colourbar without units is not a
  measurement.

### 3.2 Spectrogram

A spectrogram trades time resolution against frequency resolution through the
window length.

| Window length | Time resolution | Frequency resolution | Use |
|---|---|---|---|
| Short (64–128 samples) | Good | Poor | Transients, onsets |
| Medium (256–512) | Balanced | Balanced | General signals |
| Long (1,024+) | Poor | Good | Slowly varying tones |

Rules:

- State the window function, segment length, overlap and sampling rate.
- Use 50–75% overlap; zero overlap produces visible banding.
- Convert power to dB and label the colorbar "Power (dB)".
- The frequency axis stops at Nyquist (`fs/2`).

```python
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import spectrogram
from gsvi.presets import matplotlib_rc
from gsvi.palettes import to_cmap
from gsvi.style import add_colorbar

fs = 100.0
t = np.arange(0.0, 20.0, 1.0 / fs)
signal = (np.sin(2 * np.pi * 8 * t)
          + 0.5 * np.sin(2 * np.pi * (3 + 0.2 * t) * t)
          + np.random.default_rng(0).normal(0, 0.25, t.size))
freq, tseg, power = spectrogram(signal, fs, nperseg=256, noverlap=192,
                                window="hann")

with plt.rc_context(matplotlib_rc("nature")):
    fig, ax = plt.subplots()
    mesh = ax.pcolormesh(tseg, freq, 10 * np.log10(power + 1e-12),
                         cmap=to_cmap("batlow"), shading="auto")
    add_colorbar(fig, mesh, ax, preset="nature", label="Power (dB)")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Frequency (Hz)")
```

### 3.3 FFT spectrum

An FFT spectrum answers "which frequencies are present?" for a stationary
signal.

Rules:

- Remove the mean and any trend before the FFT; a trend leaks into low
  frequencies.
- Apply a window (Hann is a reasonable default) and divide by the window sum
  when you want amplitude.
- The frequency resolution is `fs / n`; the Nyquist limit is `fs / 2`.
- Use a log y-axis when amplitudes span orders of magnitude, and say so.
- Do not compare spectra computed with different windows, segment lengths or
  normalisations without stating the difference.

```python
import numpy as np

n = signal.size
window = np.hanning(n)
centered = (signal - signal.mean()) * window
spectrum = np.fft.rfft(centered)
amplitude = 2.0 * np.abs(spectrum) / window.sum()
amplitude[0] /= 2.0
if n % 2 == 0:
    amplitude[-1] /= 2.0
freq = np.fft.rfftfreq(n, 1.0 / fs)

ax.semilogy(freq, amplitude, color="#0072B2", linewidth=0.8)
ax.set_xlim(0, 30)
ax.set_xlabel("Frequency (Hz)")
ax.set_ylabel("Amplitude")
```

## 4. Flows

### 4.1 Sankey diagram

A Sankey diagram encodes conserved flows by width. It is correct only when the
flows balance at every node.

Rules:

- The sum of inputs equals the sum of outputs (within rounding); state the
  balance.
- Use at most eight nodes; more becomes a hairball.
- Order nodes by process stage, not alphabetically.
- Label flows with values and units; width alone is not readable.
- Colour by source or destination node. A gradient along a flow is decorative
  and must not imply a second variable.
- No cycles unless the system genuinely recycles; state the recycle flow.

```python
import matplotlib.pyplot as plt
from matplotlib.sankey import Sankey
from gsvi.presets import matplotlib_rc

with plt.rc_context(matplotlib_rc("nature")):
    fig, ax = plt.subplots()
    Sankey(ax=ax,
           flows=[40, 25, -35, -20, -10],
           labels=["Input A", "Input B", "Product", "Loss", "Recycle"],
           orientations=[0, 1, -1, 0, 1],
           scale=0.6).finish()
    ax.set_axis_off()
```

## 5. Cross-disciplinary worked examples

### 5.1 Medicine / pharmacology: dose–response

Question: does response increase with dose, and how large is the residual
variation? Non-geoscience example.

Design: scatter of dose vs response on a stated `log1p` axis (zero dose stays
visible), fitted line, 95% CI band from a bootstrap of the fit, and a residual
panel. State that the transform is `log(1 + dose)`, not `log(dose)`.

```python
import numpy as np
import matplotlib.pyplot as plt
from gsvi.presets import matplotlib_rc
from gsvi.data import dose_response
from gsvi.gradients import gradient_fill_between
from gsvi.style import panel_labels

df = dose_response(n=90)
dose = df["dose"].to_numpy(dtype=float)
x = np.log1p(dose)
y = df["response"].to_numpy(dtype=float)
coef = np.polyfit(x, y, 1)
fitted = np.polyval(coef, x)
residual = y - fitted

rng = np.random.default_rng(2026)
boot_lines = []
for _ in range(500):
    idx = rng.integers(0, x.size, x.size)
    boot_lines.append(np.polyval(np.polyfit(x[idx], y[idx], 1),
                                 np.linspace(x.min(), x.max(), 100)))
band = np.percentile(np.vstack(boot_lines), [2.5, 97.5], axis=0)
grid = np.linspace(x.min(), x.max(), 100)

with plt.rc_context(matplotlib_rc("nature")):
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8))
    axes[0].scatter(x, y, s=8, color="#4d4d4d", alpha=0.55, linewidths=0)
    gradient_fill_between(axes[0], grid, band[0], band[1],
                          cmap="gsvi-glacier", alpha=0.35)
    axes[0].plot(grid, np.polyval(coef, grid), color="#1a1a1a", linewidth=1.0)
    axes[0].set_xlim(x.min(), x.max())
    axes[0].set_ylim(float(band[0].min()), float(band[1].max()))
    axes[0].set_xlabel("log(1 + dose)")
    axes[0].set_ylabel("Response (a.u.)")
    axes[1].scatter(fitted, residual, s=8, color="#0072B2", alpha=0.7, linewidths=0)
    axes[1].axhline(0, color="#1a1a1a", linewidth=0.6)
    sd = residual.std(ddof=1)
    axes[1].axhline(2 * sd, color="#8c8c8c", linewidth=0.5, linestyle="--")
    axes[1].axhline(-2 * sd, color="#8c8c8c", linewidth=0.5, linestyle="--")
    axes[1].set_xlabel("Fitted value (a.u.)")
    axes[1].set_ylabel("Residual (a.u.)")
    panel_labels(fig, axes)
```

Caption pattern: "Points, individual replicates (n = 15 per dose); line, ordinary
least squares on log(1 + dose); ribbon, 95% bootstrap CI of the fitted line
(500 resamples); right, residual vs fitted with ±2 SD."

### 5.2 Social science: group comparison with effect size

Question: do two groups differ, and by how much? Non-geoscience example.

Design: raincloud or dot plot with 95% CI, n per group, Welch t-test, Cohen's
d and its bootstrap interval. Build the raincloud from the two selected groups
with the recipe in `chart-selection.md` (it places groups at positions 1..n),
then annotate it with the test result. The test is named; stars are not the only
message.

```python
import numpy as np
from scipy import stats
from gsvi.data import experiment_groups
from gsvi.style import significance_bracket

df = experiment_groups(n_per=60)
names = ["Control", "Treatment B"]
groups = [df.loc[df["group"] == name, "response"].to_numpy() for name in names]
control, treated = groups
t_stat, p_value = stats.ttest_ind(treated, control, equal_var=False)

def cohens_d(a, b):
    n1, n2 = a.size, b.size
    pooled = np.sqrt(((n1 - 1) * a.var(ddof=1)
                      + (n2 - 1) * b.var(ddof=1)) / (n1 + n2 - 2))
    return float((a.mean() - b.mean()) / pooled)

d = cohens_d(treated, control)

# `ax` is the raincloud recipe run on `groups` alone, so the two groups sit at
# positions 1 and 2 — the same convention as the recipe.
pos = np.arange(1, len(groups) + 1)
hi = max(float(g.max()) for g in groups)
ax.set_ylim(0, hi * 1.15)
significance_bracket(ax, *pos, y=hi * 1.05,
                     text=f"Welch p = {p_value:.3g}", h=0.012)
ax.set_xticks(pos, names)
ax.set_xlabel("Group")
ax.set_ylabel("Response (a.u.)")
print(f"Welch t = {t_stat:.2f}, p = {p_value:.3g}, d = {d:.2f}")
```

Caption: report n per group, the test, the statistic, the exact p-value or
threshold, Cohen's d and its bootstrap interval. The synthetic fixture is
deliberately built with a large treatment effect, so use the printed values
rather than copying an unrelated example. If the test is not significant, say
so and report the interval; do not hide the result. At 89 mm, multi-panel tick
labels can overlap; `gsvi qa` reports this as a warning. Widen the figure or
reduce the tick count, then re-render.

### 5.3 Engineering: sensor trend and vibration spectrum

Question: is a sensor drifting, and which frequencies dominate the vibration?
Non-geoscience example.

Design: two panels. Left, daily mean with 95% CI ribbon and a stated tolerance
band. Right, FFT amplitude spectrum with a Hann window and a log y-axis.

```python
import numpy as np
import matplotlib.pyplot as plt
from gsvi.presets import matplotlib_rc
from gsvi.data import sensor_series
from gsvi.gradients import gradient_fill_between
from gsvi.style import panel_labels

df = sensor_series(n=365)
s = df[df["sensor"] == "Sensor 1"].reset_index(drop=True)
day = np.arange(s.shape[0])

fs = 100.0
t = np.arange(0.0, 20.0, 1.0 / fs)
vibration = (np.sin(2 * np.pi * 12 * t)
             + 0.4 * np.sin(2 * np.pi * 31 * t)
             + np.random.default_rng(4).normal(0, 0.15, t.size))
window = np.hanning(vibration.size)
spectrum = np.fft.rfft((vibration - vibration.mean()) * window)
amplitude = 2.0 * np.abs(spectrum) / window.sum()
amplitude[0] /= 2.0
if vibration.size % 2 == 0:
    amplitude[-1] /= 2.0
freq = np.fft.rfftfreq(vibration.size, 1.0 / fs)

with plt.rc_context(matplotlib_rc("nature")):
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8))
    gradient_fill_between(axes[0], day, s["ci_low"], s["ci_high"],
                          cmap="gsvi-glacier", alpha=0.35)
    axes[0].plot(day, s["value"], color="#1a1a1a", linewidth=1.0)
    axes[0].axhline(20.0, color="#b5483a", linewidth=0.6, linestyle="--",
                    label="Tolerance limit")  # stated tolerance
    axes[0].legend(frameon=False, fontsize=6)
    axes[0].set_xlim(day.min(), day.max())
    axes[0].set_ylim(float(s["ci_low"].min()), float(s["ci_high"].max()))
    axes[0].set_xlabel("Day of year")
    axes[0].set_ylabel("Value (unit)")
    axes[1].semilogy(freq, amplitude, color="#0072B2", linewidth=0.8)
    axes[1].set_xlim(0, 50)
    axes[1].set_xlabel("Frequency (Hz)")
    axes[1].set_ylabel("Amplitude")
    panel_labels(fig, axes)
```

### 5.4 Biology: multivariate PCA

Question: do samples separate by group, and which features drive the
separation? Non-geoscience example.

Use the PCA biplot from section 1.3 with `multivariate_sample`. Report variance
explained and do not claim that a group difference is significant from the
projection alone; a PERMANOVA or a multivariate test is a separate analysis.

### 5.5 Geoscience: Hovmöller of a propagating signal

Question: how does a signal propagate through an ordered medium? Use
`time_space_field` and the code in section 3.1. The position axis is a generic
ordered coordinate, not a geographic one; this skill does not assume latitude,
longitude, a CRS or map layers. If the request is a map, route it to
`scientific-cartography`.

## 6. QA checklist for advanced charts

| Chart | Must state | Common failure |
|---|---|---|
| Correlation matrix | Pearson/Spearman, n, missing-data handling | Causal language; non-centred palette |
| Pair plot | Variables, groups, shared limits | Tiny panels; overplotting |
| PCA biplot | Standardisation, variance explained, scaling | Loading arrows read as precise |
| Parallel coordinates | Standardisation, axis order, colour variable | Overplotting; implying significance |
| Taylor diagram | Normalisation, reference, model count | Mixing absolute and normalised |
| Target diagram | Normalisation, radii meaning | Calling centered RMSD total RMSD |
| Residual plot | Model, fitted definition, SD bands | Residual vs observed instead of fitted |
| QQ plot | Reference distribution, parameters | Claiming proof of normality |
| Hovmöller | Time and position units, colorbar | No colorbar; spatial CRS assumed |
| Spectrogram | Window, overlap, sampling rate, dB | Missing window; zero overlap |
| FFT spectrum | Window, detrending, Nyquist, normalisation | Raw FFT with a trend |
| Sankey | Flow units, balance, node count | Unbalanced flows; > 8 nodes |

All examples use synthetic data (`gsvi.data` fixtures or fixed-seed arrays).
No example downloads data or calls a network API.
