# Uncertainty, Anomalies and Outliers

Uncertainty is not one number. Decide what the reader must judge: the spread
of units, the precision of a mean, an interval for an effect, the spread of an
ensemble, or the result of a test. Then choose the mark. This reference gives
the formulas, the display rules and the annotation code.

## 1. Vocabulary

| Quantity | Definition | Answers | Does not answer |
|---|---|---|---|
| SD | `sqrt(sum((x - mean)^2) / (n - 1))` | How spread are the observations? | How precise is the mean? |
| SE | `SD / sqrt(n)` | How precise is the mean? | How spread are the observations? |
| 95% CI (mean) | `mean ± t(0.975, n-1) * SE` | Plausible range for the mean | Range containing 95% of observations |
| 95% prediction interval | `mean ± t * SD * sqrt(1 + 1/n)` | Range for a new observation | Precision of the mean |
| IQR | `Q3 - Q1` | Robust spread | A confidence statement |
| MAD (scaled) | `median(abs(x - median(x))) * 1.4826` | Robust spread on a normal scale | Interval estimate |
| 2.5–97.5 percentile | Empirical quantiles | Spread without normality | A confidence level unless bootstrapped |
| Ensemble band | Percentiles across members | Model or member spread | Observational uncertainty |
| Credible interval | Posterior quantiles | Bayesian interval | A frequentist CI |
| RMSE | `sqrt(mean((model - obs)^2))` | Typical error magnitude | Bias direction |
| Bias | `mean(model - obs)` | Systematic offset | Random error |
| Centered RMSD | `sqrt(mean(((model - mean(model)) - (obs - mean(obs)))^2))` | Random error after removing bias | Total error alone |

## 2. Choosing the display

| What must be judged | Display | State in caption |
|---|---|---|
| Unit-to-unit variability | SD bars, box, violin, raw points | "Error bars, ±1 SD" |
| Precision of a mean | SE bars or 95% CI | "Error bars, ±1 SE" or "95% CI" |
| Effect estimate | Dot with 95% CI | Level, method, n |
| Skewed or small sample | Median + IQR, all points, bootstrap CI | "Median and IQR"; "BCa bootstrap, 2,000 resamples" |
| Ensemble spread | Percentile band (5–95%) plus median | Member count and percentile range |
| Test result | Significance bracket | Test name, statistic, p, effect size, correction |
| Model error | Taylor, target or residual | Normalisation and reference |
| Field significance | Stippling or hatching over the field | Test and threshold |

## 3. Computing intervals

### Mean and t interval

```python
import numpy as np
from scipy import stats

def mean_ci(values, level=0.95):
    x = np.asarray(values, dtype=float)
    n = x.size
    mean = float(x.mean())
    se = float(x.std(ddof=1) / np.sqrt(n))
    t = float(stats.t.ppf(0.5 + level / 2.0, df=n - 1))
    return mean, mean - t * se, mean + t * se
```

Use the t interval for an approximately normal mean with n ≥ 2. With strong
skew, heavy tails or n < 20, prefer a bootstrap interval and show all points.

### Bootstrap percentile interval

```python
def bootstrap_ci(values, level=0.95, n_boot=2000, seed=2026):
    x = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, x.size, size=(n_boot, x.size))
    boot = x[idx].mean(axis=1)
    alpha = (1.0 - level) / 2.0
    return tuple(float(v) for v in np.percentile(boot, [100 * alpha, 100 * (1 - alpha)]))
```

The percentile bootstrap is simple but can be biased at very small n. Use BCa
when the bias matters, and always state the number of resamples and the seed
for reproducibility.

### Standardised effect size

```python
def cohens_d(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    n1, n2 = a.size, b.size
    pooled = np.sqrt(((n1 - 1) * a.var(ddof=1) + (n2 - 1) * b.var(ddof=1))
                     / (n1 + n2 - 2))
    return float((a.mean() - b.mean()) / pooled)
```

Report the effect size with its interval; a p-value alone does not say whether
the effect is large enough to matter.

## 4. Plotting uncertainty

### Error bars

```python
ax.errorbar(x, mean, yerr=sd, fmt="o", color="#1a1a1a",
            ecolor="#1a1a1a", capsize=2, linewidth=0.6)
ax.set_ylabel("Response, mean ± 1 SD (a.u.)")
```

| `yerr` value | Means | When |
|---|---|---|
| `sd` | ±1 standard deviation | Showing spread among units |
| `sem` | ±1 standard error | Showing precision of the mean |
| `1.96 * sem` | Approximate 95% CI | Large-n normal mean |
| `t * sem` | Exact t 95% CI | Small-n normal mean |

Never write "error bars" without saying which quantity. Never show SE bars and
omit n; SE shrinks as n grows, so the same figure can look more precise merely
because the sample is larger.

### Ribbon

```python
from gsvi.gradients import gradient_fill_between

gradient_fill_between(ax, x, low, high, cmap="gsvi-glacier", alpha=0.35)
ax.plot(x, mean, color="#1a1a1a", linewidth=1.0)
ax.set_xlim(x.min(), x.max())
ax.set_ylim(float(low.min()), float(high.max()))
```

Caption: "Ribbon, 95% CI of the mean (t interval, n = 30)." A ribbon that
encodes a prediction interval must say "prediction interval"; it is wider than
a CI and answers a different question.

### Ensemble band

```python
members = np.vstack(member_series)          # shape: members × time
median = np.median(members, axis=0)
low, high = np.percentile(members, [5, 95], axis=0)

ax.fill_between(x, low, high, color="#93c3c5", alpha=0.45, linewidth=0)
ax.plot(x, median, color="#1a1a1a", linewidth=1.0)
ax.set_ylabel("Value (unit)")
```

State the member count, the percentile range and whether spread is structural
(different models/parameters) or statistical (resampling). Show individual
members when the count is small; a band over five members is not an ensemble
distribution.

## 5. Significance annotation

A significance mark is a claim about a test. It is only allowed when all of the
following are known:

1. the test name and whether it is paired or unpaired;
2. the assumptions and whether they were checked;
3. n per group;
4. the exact p-value or a threshold, plus any multiplicity correction;
5. an effect size and its interval;
6. the comparison family (which pairs were tested).

```python
from gsvi.style import significance_bracket

ax.set_ylim(0, 38)
significance_bracket(ax, 0, 1, y=31.5, text="*", h=0.015)
significance_bracket(ax, 1, 2, y=33.5, text="**", h=0.015)
ax.set_ylabel("Response (a.u.)")
```

Caption: "Welch two-sample t-test; * p < 0.05, ** p < 0.01; Holm correction
across three comparisons; n = 60 per group; Cohen's d = 0.62 (95% CI
0.25–0.99)."

Rules:

- Stars without a test are forbidden. So are stars whose meaning is not in the
  caption or legend.
- Do not annotate every pair in a 6-group figure; pre-specify contrasts or use
  a model-based effect plot.
- Overlapping 95% CIs do not prove "no difference"; a formal test or an
  equivalence margin is required.
- A significant result on n = 1,000 can be trivially small; report the effect
  size and its interval, not only the p-value.
- Never put significance brackets on a correlation scatter to imply causation.

## 6. Anomalies

An anomaly is a difference from a stated reference. The reference is part of
the definition, not an afterthought.

| Anomaly type | Formula | Display |
|---|---|---|
| Absolute | `value - baseline` | Diverging bars or line, zero-centred |
| Relative | `(value - baseline) / baseline` | Diverging bars, label as % or fraction |
| Standardised | `(value - baseline) / baseline_sd` | Diverging, label as z-score |
| Detrended | Residual from a stated trend model | Diverging residual plot |

```python
from matplotlib.colors import TwoSlopeNorm
from gsvi.palettes import to_cmap

anomaly = value - baseline
m = float(np.abs(anomaly).max()) or 1.0
norm = TwoSlopeNorm(vmin=-m, vcenter=0.0, vmax=m)
colors = to_cmap("gsvi-anomaly")(norm(anomaly))
ax.bar(x, anomaly, color=colors, width=1.0, linewidth=0)
ax.axhline(0, color="#1a1a1a", linewidth=0.6)
ax.set_ylabel("Anomaly vs 1991–2020 baseline (unit)")
```

Rules:

- State the baseline period or control group in the caption and on the axis
  when space allows.
- Use a diverging palette only when zero is meaningful; centre it at zero, not
  at the sample mean.
- Do not compute anomalies on a non-stationary series without stating the
  trend removal. "Anomaly" implies a reference, not a detrending method.
- For a single series, show the baseline as a horizontal line or a shaded band.

## 7. Outliers

An outlier is a data point flagged by a stated rule, not a point you dislike.

| Rule | Threshold | Use |
|---|---|---|
| Tukey | outside `Q1 - 1.5 IQR` to `Q3 + 1.5 IQR` | Box-plot fliers, general screening |
| Modified z | `0.6745 * (x - median) / MAD_raw > 3.5` | Robust screening with skew; `MAD_raw` is the unscaled median absolute deviation |
| Standard z | `abs(x - mean) / SD > 3` | Approximately normal data only |
| Domain rule | e.g. negative concentration, impossible age | Always investigate regardless of statistics |

```python
q1, q3 = np.percentile(values, [25, 75])
iqr = q3 - q1
low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
flagged = values[(values < low) | (values > high)]
```

Display rules:

- Never delete outliers silently. Show them, label them, or state the exclusion
  rule and how many points were removed.
- With n < 50, show every point; a box plot alone hides the evidence.
- Use median and IQR as the summary when outliers are retained.
- If values are winsorised, state the percentile bounds and show the original
  range in the caption or a supplement.
- A point can be an outlier and still be correct. Investigate before removing.

## 8. Model-evaluation uncertainty

| Quantity | Formula | Read as |
|---|---|---|
| Bias | `mean(model - obs)` | Systematic offset; sign matters |
| RMSE | `sqrt(mean((model - obs)^2))` | Total error, sensitive to large errors |
| MAE | `mean(abs(model - obs))` | Typical absolute error, robust to outliers |
| Centered RMSD | `sqrt(mean((model' - obs')^2))` with primed anomalies | Random error after bias removal |
| Correlation | `corr(obs, model)` | Pattern agreement, insensitive to bias |
| Standard deviation ratio | `sd(model) / sd(obs)` | Variability match |

Identity used by the Taylor and target diagrams:

```text
centered_RMSD^2 = sd_model^2 + sd_obs^2 - 2 * sd_model * sd_obs * r
total_RMSD^2    = bias^2 + centered_RMSD^2
```

State whether the diagram uses absolute units or values normalised by the
observation standard deviation. Do not mix the two in one panel.

## 9. Common mistakes

| Mistake | Why it misleads | Fix |
|---|---|---|
| Calling SD "SEM" | SD does not shrink with n | Label the quantity and show n |
| SE bars with no n | Precision looks better for larger n | Show n or use CI |
| CI overlap as a test | Overlap is not a p-value | Run the test or show the difference with CI |
| Error bars on a bar chart as the only uncertainty | Hides distribution and n | Add points or a distribution mark |
| Bootstrap with 5 points | Resamples only the observed values | Show all points, use a range or a model |
| Ensemble mean without spread | Hides disagreement | Add a percentile band and member count |
| Stars without a test | Unfalsifiable claim | Name test, p, effect size, correction |
| p-value without effect size | Significance is not importance | Add standardised effect and CI |
| Removing "bad" points | Biases the result | State rule, show points, sensitivity analysis |
| Anomaly without baseline | Reader cannot interpret zero | State baseline period or control |
| One-sided bar of signed change | Truncated baseline | Dot plot with interval or diverging bars |
| Prediction interval called CI | Wrong width and meaning | Name the interval explicitly |
