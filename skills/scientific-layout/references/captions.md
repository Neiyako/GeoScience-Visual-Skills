# Captions

A caption is the figure's methods paragraph. It must let a reader interpret the
plate without the main text: what the figure claims, what each panel shows, where
the data came from, how it was processed, how many observations support it, what
the uncertainty means, and whether the data are synthetic. The caption is written
at the same time as the layout, not after the render.

## 1. Required order

Use this order for every multi-panel figure. A single-panel figure keeps the same
order but omits the panel list.

| # | Field | What it must contain | Failure if missing |
|---|---|---|---|
| 1 | Title sentence | One declarative claim, not "Figure showing…" | Reader cannot state the finding |
| 2 | Panel description | One clause per panel, in letter order | Reader cannot map letters to content |
| 3 | Data provenance | Generator/seed for synthetic data; source, version, licence and CRS for real data | Result is not reproducible |
| 4 | Methods | Processing, fit, aggregation, projection, scale, classification | Reader cannot judge the comparison |
| 5 | n | Per panel and per group; exclusions stated | Inference is unsupported |
| 6 | Uncertainty | SD, SE, CI level and method, IQR, ensemble size or "no uncertainty" | Intervals are uninterpretable |
| 7 | Synthetic-data note | Explicit statement that data are synthetic; fictional island for maps | Synthetic output can be mistaken for observation |

Optional additions, after the required fields: abbreviations, software and
version, scale-bar ground width, vertical exaggeration, and a data-availability
statement. Put colourbar units in the figure, not only in the caption.

## 2. Title sentence

- One sentence, active voice, one claim. Target 12–20 words.
- State the direction and the object: "Treatment B raises the adjusted response"
  is a claim; "Response by treatment" is a label.
- Do not start with "Figure 1", "This figure", "We show" or "Here we".
- Do not put methods, n or uncertainty in the title sentence; those belong later.
- If the figure is descriptive rather than inferential, use a descriptive claim:
  "Precipitation peaks on the windward ridge of the synthetic island."

| Weak | Better | Why |
|---|---|---|
| Response by group | Treatment B shifts the response distribution upward | Declarative and specific |
| Map of precipitation | Simulated precipitation peaks on the windward ridge | Names the pattern |
| Correlation of covariates | Covariate and response co-vary within every group | Avoids implying causation |
| Results | Model 2 has the lowest normalized error | States the comparison |

## 3. Panel descriptions

Write one clause per panel, in letter order, separated by semicolons. Each clause
names the variable, the mark, the unit and any transform that changes the reading.

```text
(a) Response distribution by group (n = 60 per group; box = median and IQR,
whiskers = 1.5×IQR; points jittered). (b) Covariate–response relation with
per-group ordinary least-squares fits (n = 60 per group; bands = 95% confidence
intervals). (c) Batch composition (n = 60 per group). (d) Residuals of the pooled
fit (n = 180; dashed lines = ±2 SD).
```

Rules:

- Use the same letters as the figure; never write "left", "top" or "right".
- One clause per panel. If a panel needs two sentences, the panel is carrying two
  messages and should be split.
- State the mark when it changes interpretation: box, violin, hexbin, ECDF,
  smoothed fit, class breaks, contour interval.
- State the transform: log scale, standardisation, anomaly baseline, normalisation,
  smoothing window, resampling.
- State shared scales once: "Panels a–c share one colour scale (0–2500 mm yr⁻¹)."
- Do not repeat the axis labels verbatim; give the reader the variable and the
  comparison, not a transcript of the image.

## 4. Data provenance

| Data mode | Required caption content | Sidecar content |
|---|---|---|
| Synthetic fixture | Generator name and seed, e.g. `gsvi.data.experiment_groups(seed=101)`; the phrase "synthetic data" | `meta.data = {"synthetic": true, "seed": 101, "generator": "experiment_groups"}` |
| Synthetic geography | Generator and seed; explicit "the island is fictional" | Same, plus `crs: geographic` |
| Real tabular data | Source, version/date, licence, row count after exclusions | Source path, version, licence, checksum |
| Real raster/vector | Source, version, CRS/EPSG, resolution, licence | CRS, resolution, source, licence |
| Model output | Model name, version, run/experiment id, forcing or boundary data | Run id and configuration |
| Derived product | Parent dataset plus processing chain | Processing script and parameters |

- Never write "data from the internet", "public data" or "available online" in a
  caption. Name the dataset and the version.
- For bundled examples, the provenance sentence is mandatory even when the figure
  is only a demonstration. It prevents synthetic output from circulating as data.
- For real data, record the CRS in the caption when a map is shown, and in the
  sidecar always.

## 5. Methods, n and uncertainty

Write the minimum a reader needs to reproduce the comparison:

- **Methods:** fit form, weighting, aggregation, classification rule, projection
  and resampling. "Ordinary least squares with a linear trend and annual harmonic"
  is enough; a full equation belongs in the main text.
- **n:** per panel and per group. For a 2×3 plate with three groups and two
  periods, write "n = 60 per group per period" rather than a single total.
- **Exclusions:** state the rule and the count, e.g. "three stations outside the
  island mask were excluded". Never silently drop points.
- **Uncertainty:** name the quantity and the method. SD is spread; SE is precision
  of a mean; a 95% CI is an interval estimate. State the level and whether it is
  normal-theory, bootstrap or ensemble-derived.
- **Ensembles:** state the member count and the summary shown (mean, median,
  range, percentile band).
- **Significance:** name the test, the n and the multiplicity correction. Stars
  without a test are decoration.

| Ambiguous | Required form |
|---|---|
| "Error bars show variability" | "Error bars show ±1 SD (n = 60 per group)" |
| "Shaded region shows uncertainty" | "Shaded band is the 95% confidence interval of the mean (normal-theory)" |
| "Data are significant" | "Groups differ (Welch t-test, p = 0.003, n = 60 per group)" |
| "Model spread is shown" | "Band spans the 10th–90th percentile of 25 ensemble members" |
| "Values are averaged" | "Lines are 30-day running means; the window is centred" |

## 6. Synthetic-data note

Use an explicit sentence, not a footnote. The canonical forms are:

- Statistical fixture: "All values are deterministic synthetic fixtures generated
  by `gsvi.data`; no real participants or observations are represented and no
  network data were used."
- Synthetic geography: "The island, its administrative units and all fields are
  fictional and synthetic; they are used only to demonstrate mapping methods. No
  real boundaries or observations are shown."
- Teaching fixture: "Data are simulated for teaching; they must not be used for
  inference about any real population."

Place the note after provenance and before or after uncertainty, but never omit
it. If the figure mixes real and synthetic layers, say which is which in the
panel description.

## 7. Worked captions

### Single panel (89 mm)

```text
Figure 1 | Treatment B shifts the response distribution upward. Response by group
(n = 60 per group); boxes show the median and interquartile range, whiskers extend
to 1.5×IQR, and points are jittered. Group means were compared with a Welch
t-test (Treatment B vs Control, p = 0.003). Data are deterministic synthetic
fixtures from gsvi.data.experiment_groups(seed=101); no real participants are
represented and no network data were used.
```

### 1×2 comparison (183 mm)

```text
Figure 2 | The covariate relationship is consistent across the two treatment
arms. (a) Control: covariate versus response (n = 60) with an ordinary
least-squares fit. (b) Treatment A: the same relationship (n = 60) on the shared
y axis. Both panels use the same x and y limits; shaded bands are 95% confidence
intervals for the fitted mean. Data are synthetic fixtures from
gsvi.data.experiment_groups(seed=101); no real participants are represented.
```

### 2×2 plate (183 × 160 mm)

```text
Figure 3 | Treatment B raises the adjusted response and changes the residual
structure. (a) Response distribution by group (n = 60 per group; box = median and
IQR, whiskers = 1.5×IQR, points jittered). (b) Covariate–response relation with
per-group ordinary least-squares fits (n = 60 per group; bands = 95% confidence
intervals). (c) Batch composition within each group (n = 60 per group). (d)
Residuals of the pooled fit (n = 180; dashed lines = ±2 SD; the zero line is
solid). Panels a and b share the response unit; panels c and d are descriptive and
carry no inferential interval. Data are deterministic synthetic fixtures from
gsvi.data.experiment_groups(seed=101); no real participants are represented and
no network data were used.
```

### 2×3 plate (183 × 120 mm)

```text
Figure 4 | Three synthetic fields separate the windward and leeward sides of the
island in both periods. (a–c) Period 1 and (d–f) Period 2 show precipitation,
temperature anomaly and wind speed. Each variable has its own colourbar spanning
its column; the two periods share the scale and range within each column.
(a, d) Annual precipitation (mm yr⁻¹; 0–2500, sequential). (b, e) Temperature
anomaly (°C; diverging, centred on zero, −3 to +3). (c, f) Wind speed (m s⁻¹;
0–14, sequential). Every panel uses the same island mask and a PlateCarree
projection (0–10°E, 40–50°N). The island, its boundaries and all fields are
fictional and synthetic; no real data were downloaded. Precipitation and wind
use gsvi.data.synth_precip_field(seed=11) and gsvi.data.wind_field(seed=29) for
Period 1, with seeds 12 and 30 for Period 2; the temperature anomaly uses
gsvi.data.synth_temperature_anomaly(seed=13) and seed 14.
```

### Map + profile + scatter (183 × 160 mm)

```text
Figure 5 | Simulated precipitation peaks on the island's windward ridge and
declines to the lee. (a) Annual precipitation (mm yr⁻¹) over the fictional island
in a PlateCarree projection (0–10°E, 40–50°N); the scale bar is 120 km at the
central latitude. (b) Zonal-mean precipitation along longitude (mm yr⁻¹),
averaged over 40–50°N. (c) Station values versus longitude (n = 40 stations;
a.u.). The map carries one shared colourbar; the profile and scatter use their own
axes and are not map panels. Data are synthetic fixtures from
gsvi.data.synthetic_geography(seed=31) and gsvi.data.synth_precip_field(seed=11).
The island is fictional; all fields are simulated and no observational data were
used.
```

### Chinese–English caption (中文摘要 + English body)

```text
图 3 | 处理 B 提高了协变量调整后的响应。 (a) 各组的响应分布（每组 n = 60；
箱体为中位数与四分位距，须线为 1.5×IQR，散点为抖动后的观测）。 (b) 协变量与
响应的关系及分组普通最小二乘拟合（每组 n = 60；阴影为 95% 置信区间）。数据为
gsvi.data.experiment_groups(seed=101) 生成的确定性合成数据；不代表真实参与者，
未使用网络数据。
```

Keep one language for the data-provenance and synthetic-data sentences even in a
bilingual caption; do not translate generator names or seeds.

## 8. Length and venue style

These are working ranges, not journal rules. Verify the target journal's current
caption guidelines.

| Plate | Target length | Hard ceiling | Note |
|---|---|---|---|
| Single | 40–80 words | 120 words | Methods can move to the main text |
| 1×2 | 60–120 words | 160 words | State the shared scale once |
| 2×2 | 100–180 words | 220 words | One clause per panel |
| 2×3 | 120–220 words | 260 words | Two shared scales at most |
| 3×3 | 150–250 words | 300 words | Group panels by row in the prose |
| Map composite | 120–220 words | 260 words | CRS, extent, scale bar and fictional note |

Style families as visual references:

- **Nature-like:** bold title sentence, then a compact descriptive paragraph;
  lowercase panel letters; short methods.
- **Science-like:** title sentence, then panel descriptions in a single
  paragraph; uppercase letters are acceptable when the plate uses them.
- **AGU/AMS-like:** "Figure 1." followed by a descriptive title and a methods
  paragraph; map projection and data source are explicit.
- **Thesis / Chinese academic:** bilingual title and caption are acceptable;
  keep generator names and units in Latin script.

## 9. Forbidden phrases and fixes

| Phrase | Problem | Fix |
|---|---|---|
| "Figure 1 shows…" | Empty title sentence | State the claim |
| "Data were obtained online" | Unreproducible provenance | Name dataset, version and licence |
| "Error bars show error" | Undefined quantity | State SD, SE or CI level |
| "Significant" without a test | Unsupported inference | Name test, n and p or effect size |
| "Correlation" without a method | Ambiguous association | State Pearson/Spearman and n |
| "Left panel" / "top right" | Breaks letter convention | Use the panel letter |
| "n = 180" for a grouped plate | Hides per-group n | State n per group per panel |
| "The map shows…" without CRS | Projection is unstated | Give projection and extent |
| "Synthetic data" omitted | Simulation can be mistaken for observation | Add the explicit note |
| "Beautiful", "striking", "novel" | Marketing, not evidence | Delete |

## 10. Caption QA checklist

| Gate | Pass condition | Evidence |
|---|---|---|
| Title sentence | Declarative claim, ≤ 20 words, no "Figure shows" | Caption text |
| Panel coverage | Every panel letter appears once, in order | Caption versus figure |
| Provenance | Generator/seed or source/version/licence/CRS present | Caption and `.meta.json` |
| Methods | Fit, transform, aggregation or projection stated | Caption text |
| n | Per panel and per group, exclusions stated | Caption text |
| Uncertainty | Quantity and method named, or "no uncertainty" | Caption text |
| Synthetic note | Explicit sentence, including the fictional island when used | Caption text |
| Units | Every quantitative claim carries a unit | Caption text |
| Length | Within the target range for the plate | Word count |
| Consistency | Letters, colours, units and terms match the figure | Side-by-side read |

The caption is not done when the figure is saved. It is done when a reader who
has not seen the analysis can answer: what is claimed, what each panel shows,
where the data came from, how many observations support it, and what the
uncertainty means.
