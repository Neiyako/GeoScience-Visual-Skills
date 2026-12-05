# Colour Accessibility: Thresholds, Evidence and Remediation

Colour accessibility is a gate, not a preference. This file records the design
targets from `DESIGN_SYSTEM.md` §6, the exact thresholds implemented in
`tools/gsvi/palettes.py`, how to read the evidence, and what to change when a
check fails. Verdicts use the project vocabulary: `PASS`, `CONDITIONAL_PASS`,
`FAIL`, `INSUFFICIENT_EVIDENCE`, `NOT_RUN`.

## 1. Design targets

These are the published targets. A palette that misses a target is not
publication-ready without remediation or a written exception.

| Check | Target | Consequence below target |
|---|---|---|
| Sequential lightness order | ≥ 85% monotonic; ≥ 25 L* range | Uneven or flat ramp; values cannot be ranked |
| Diverging arms | ≥ 80% monotonic per arm; midpoint lighter than both ends | One sign of change is compressed or the centre is not neutral |
| Qualitative pairwise ΔE76 | ≥ 10 (warn below), ≥ 5 (fail below) | Categories become hard or impossible to distinguish |
| CVD pairwise ΔE76 | ≥ 6 (warn below), ≥ 3 (fail below) | Colour-vision-deficient readers lose categories |
| Greyscale pairwise ΔL | ≥ 3 (warn below) | Add texture, markers or direct labels |
| Text/background contrast | ≥ 4.5:1 body text; ≥ 3:1 large text/lines | Text or rules disappear in print |
| Minimum font | 6 pt at final print size | Unreadable reproduction |

A palette can pass CVD and fail greyscale. Okabe–Ito is the canonical example:
it is the reference colour-blind-safe categorical set, yet some pairs sit at
ΔL < 3 in greyscale. That is `CONDITIONAL_PASS`, not a silent pass.

## 2. Implemented thresholds

`gsvi.palettes.analyze()` operationalizes the design targets as follows. The
thresholds are not tunable per figure; changing them requires a design-system
change and approval.

### Sequential and density

| Issue code | Warn | Fail | Meaning |
|---|---|---|---|
| `lightness-order` | < 85% monotonic | < 65% monotonic | The ramp reverses or stalls; order is unreliable |
| `lightness-range` | < 25 L* | < 10 L* | Too little lightness separation for print |
| `flat-steps` | min adjacent ΔE76 < 1.5 | < 0.5 | Two neighbouring samples are visually identical |
| `cvd-steps` | deuteranopia min ΔE76 < 2.0 | < 0.8 | Adjacent values collapse under deuteranopia |
| `grayscale` | min adjacent ΔL < 1.0 | — (warn only) | Neighbouring colours share lightness |

### Diverging

| Issue code | Warn | Fail | Meaning |
|---|---|---|---|
| `diverging-arms` | arm monotonic < 80% | < 50% | One arm is not ordered; distance from the centre is misleading |
| `diverging-midpoint` | midpoint not > max(ends) + 3 L* | — (warn only) | The zero/reference value does not read as the lightest point |
| `diverging-chroma` | midpoint chroma > 25 | — (warn only) | A chromatic midpoint makes zero look like a category |
| `cvd-steps` | deuteranopia min ΔE76 < 1.5 | < 0.8 | Adjacent values collapse under deuteranopia |

### Qualitative

| Issue code | Warn | Fail | Meaning |
|---|---|---|---|
| `too-many-categories` | > 10 categories | — (warn only) | Colour-only discrimination is unreliable; the design rule is ≤ 8 |
| `category-contrast` | pairwise ΔE76 < 10 | < 5 | Two categories are nearly the same colour |
| `cvd-categories` | pairwise ΔE76 < 6 | < 3 | Two categories collapse under deuteranopia |
| `grayscale-categories` | pairwise ΔL < 3 | < 0.5 (identical lightness) | Categories merge in greyscale |

### Cyclic and terrain

| Kind | Issue code | Warn | Meaning |
|---|---|---|---|
| Cyclic | `cyclic-seam` | seam ΔE76 > 4 | The wrap point is visible as a false boundary |
| Cyclic | `cyclic-speed` | step CV > 0.6 | Perceptual speed is uneven; equal angles look unequal |
| Cyclic | `cyclic-lightness` | L* range > 40 | Large lightness swing implies a start/end that does not exist |
| Terrain | `terrain-range` | L* range < 20 | Little relief contrast |
| Terrain | `terrain-flat` | min step ΔE76 < 0.5 | Adjacent elevation tints collapse |

Terrain palettes are exempt from the sequential monotonicity rule, but not from
basic contrast or flat-step checks.

### Provider failure

`provider-unavailable` is returned as a **fail** issue with verdict
`INSUFFICIENT_EVIDENCE` when the maintained package (`cmcrameri`, `cmocean`,
`colorcet` or Matplotlib) cannot supply the palette. Install the package or
choose an available catalog id; do not fabricate the colours.

## 3. What the analyser measures

For a catalog palette, `analyze()`:

1. samples 16 evenly spaced colours (all stops for qualitative; the cyclic loop
   is closed);
2. converts sRGB to CIELAB D65 and computes CIE76 ΔE;
3. simulates deuteranopia and protanopia with the Machado et al. (2009) model;
4. computes WCAG relative luminance and contrast against white and black;
5. applies the kind-specific checks above.

Reported metrics include:

- global: `lightness_range`, `lightness_start`, `lightness_end`,
  `step_de76` (min/median/max/cv), `step_de76_cvd` (deuteranopia),
  `step_de76_protan`, `min_grayscale_dl`, `contrast_white_start/end`,
  `contrast_black_start/end`;
- sequential/density: `lightness_monotonic_fraction`;
- diverging: `arm_monotonic_fraction`, `midpoint_lightness`,
  `midpoint_chroma`, `midpoint_lighter_than_ends`;
- qualitative: `pairwise_de76_min`, `pairwise_de76_median`,
  `pairwise_cvd_min`, `pairwise_grayscale_dl_min`, `closest_pair`;
- cyclic: `seam_de76`, `step_cv`, `lightness_range`;
- terrain: `sequential_rules: "exempt"`.

The analyser gates deuteranopia only. Protanopia metrics are reported but do not
raise issues; tritanopia is not simulated. Absence of a warning is therefore not
proof of full CVD safety. For a high-stakes figure, inspect a simulated
protanopia image as well.

## 4. Commands

```bash
.venv/bin/python -m gsvi palette-analyze --id vik --json
.venv/bin/python -m gsvi palette-analyze --json
.venv/bin/python -m gsvi palette-preview --kind sequential --out palettes/preview
.venv/bin/python -m gsvi palette-preview --out palettes/preview
.venv/bin/python -m gsvi qa examples/statistical/output/01_gradient_bar.png --json-out qa-report.json
```

`palette-analyze --json` is the evidence for a palette decision. Keep the JSON
or its key metrics with the figure's sidecar; a verbal claim without a run is
`NOT_RUN`, not `PASS`.

## 5. Reading the verdict

| Verdict | Meaning | Action |
|---|---|---|
| `PASS` | No fail or warn issues in the analysed metrics | Still inspect the rendered figure at print size; the analyser does not see labels, line widths or layout |
| `CONDITIONAL_PASS` | Warnings only | Write the reason and the remediation (labels, texture, marker shape, line style) in the caption or sidecar; do not silently ignore |
| `FAIL` | At least one fail issue | Do not publish with this palette as used; change id, reduce categories, or add a redundant channel |
| `INSUFFICIENT_EVIDENCE` | Provider missing or metrics unavailable | Install the provider or choose another id; do not claim a pass |
| `NOT_RUN` | No analysis performed | Treated as not demonstrated; run the command |

`PASS` is necessary but not sufficient. The analyser cannot see whether a
category is labelled, whether a colorbar is missing, whether a light gradient
disappears in print, or whether a red line sits on a green fill. The manual
protocol below covers those.

## 6. Current measured outcomes

Measured 2026-12-04 against the current catalogue. Re-run before relying on a
row; palettes and thresholds can change.

| id | Kind | Verdict | Issue(s) |
|---|---|---|---|
| `okabe-ito` | qualitative | CONDITIONAL_PASS | `grayscale-categories` warn, ΔL 0.8 |
| `tab10` | qualitative | CONDITIONAL_PASS | `grayscale-categories` warn, ΔL 1.1 |
| `gsvi-earth` | qualitative | FAIL | `grayscale-categories` fail (identical-lightness pair) |
| `gsvi-pastel` | qualitative | FAIL | `grayscale-categories` fail |
| `Set2` | qualitative | FAIL | `grayscale-categories` fail; `cvd-categories` warn |
| `journal-soft` | qualitative | FAIL | `grayscale-categories` fail; `cvd-categories` warn |
| `journal-muted` | qualitative | FAIL | `grayscale-categories` fail; `cvd-categories` fail |
| `journal-earth` | qualitative | FAIL | `grayscale-categories` fail; CVD and too-many warns |
| `journal-pastel` | qualitative | CONDITIONAL_PASS | CVD, grayscale and too-many warns |
| `twilight` | cyclic | CONDITIONAL_PASS | `cyclic-lightness` warn |

All sequential, diverging, terrain and density ids in the catalogue passed at
that measurement. This is evidence about the palette definitions, not a licence
to skip figure-level checks: a passing sequential ramp used for categories is
still wrong, and a passing categorical set with unlabelled greyscale pairs is
still conditional.

## 7. Remediation by issue code

| Issue code | Immediate fix | Structural fix |
|---|---|---|
| `lightness-order` | Choose `batlow`, `viridis`, `cividis` or `thermal`; remove duplicate stops | Rebuild the ramp with monotonic L* |
| `lightness-range` | Choose a ramp with a darker high end or lighter low end | Extend the value range or use classed breaks |
| `flat-steps` | Drop near-duplicate stops | Use a perceptually uniform map |
| `cvd-steps` | Switch to a CVD-safe id | Add contour lines or labels at equal intervals |
| `grayscale` (sequential) | Add labels/contours; check print preview | Increase ΔL between adjacent stops |
| `diverging-arms` | Choose `vik` or `gsvi-temperature` | Rebalance the arms; never recentre at the mean |
| `diverging-midpoint` | Choose a palette with a light neutral centre | Rebuild the midpoint; keep zero visibly neutral |
| `diverging-chroma` | Reduce midpoint saturation | Use a cream/white centre |
| `category-contrast` | Choose a different palette or subset | Reduce categories; direct-label the marks |
| `cvd-categories` | Use `okabe-ito` with labels | Add shape, line style or texture |
| `grayscale-categories` | Label categories directly; add hatching or markers | Choose pairs with ΔL ≥ 3; reduce categories |
| `too-many-categories` | Subset to ≤ 8 | Group rare classes, facet, or switch to position encoding |
| `cyclic-seam` | Choose `twilight`/`phase`; close the custom loop | Make first and last colour identical |
| `cyclic-speed` | Use a perceptually uniform cyclic map | Re-space stops by perceptual distance |
| `cyclic-lightness` | Choose a map with a smaller L* swing | Reduce lightness variation; rely on hue for phase |
| `terrain-range` | Increase relief contrast; check the ramp | Use hypsometric tints with a clearer low/high distinction |
| `terrain-flat` | Remove duplicate stops | Re-space elevation classes |
| `provider-unavailable` | Install `cmcrameri`/`cmocean` or choose an available id | Pin a vendored palette only through the catalogue process |

Never solve a failing qualitative palette by adding more hues. That trades one
failure for another.

## 8. Manual protocol

The analyser reads numbers; a human must read the figure.

1. **Open the PNG, not only the code.** View at 100% at the intended print width
   (89 mm single column, 183 mm double column, or the preset's declared size).
2. **Greyscale check.** Convert a copy and inspect it:

   ```python
   from PIL import Image
   Image.open("out/figure.png").convert("L").save("out/figure_grey.png")
   ```

   If two classes merge, add direct labels, hatching, marker shapes or line
   styles. Do not rely on hue alone.
3. **CVD check.** Run the analyser for the id. For a high-stakes figure, also
   render a deuteranopia and protanopia preview with
   `gsvi.colorspace.cvd_simulate()`; the analyser gates deuteranopia, so a
   protanopia review is additional evidence.
4. **Contrast check.** Measure text and thin rules against the actual facecolor,
   not against an assumed white. Body text ≥ 4.5:1; large text and lines ≥ 3:1.
   Use `gsvi.colorspace.contrast_ratio()` or `best_text_color()`.
5. **White/black check.** View the palette on white, black and the real figure
   background. A light low end disappears on white; a dark low end disappears on
   black.
6. **Colour-only test.** Temporarily desaturate or hide colour. If the figure
   loses its meaning, the encoding is colour-only; add labels, position, shape
   or texture.
7. **Print-size test.** At final size, check the 6 pt minimum and that colorbar
   ticks, legend keys and annotation text remain legible.
8. **Cross-figure test.** Verify that the same variable uses the same palette
   id, norm and class breaks in every panel and supplement.

## 9. Publication checklist

- [ ] Every palette id exists in `palettes/catalog.yaml` and resolves.
- [ ] `palette-analyze --id <id> --json` was run; verdict is not `FAIL`.
- [ ] Any `CONDITIONAL_PASS` has a written reason and a visible remediation.
- [ ] CVD was checked; red–green-only coding is absent.
- [ ] Greyscale was checked on the rendered PNG, not inferred from the palette.
- [ ] Text and line contrast meet 4.5:1 / 3:1 against the actual background.
- [ ] Qualitative categories are ≤ 8; a 9–10 exception needs direct labels on
      every mark and a written reason.
- [ ] Diverging midpoints are zero or a stated reference, with symmetric limits
      and a stated baseline.
- [ ] Data-driven gradients have labelled colorbars with units.
- [ ] The sidecar records palette ids, norm, centre, class breaks and reference
      period.
- [ ] Minimum 6 pt at final print size.
- [ ] The figure reads without colour alone.

## 10. Related files

- `references/palette-catalog.md` — palette ids, semantics and preset defaults.
- `references/gradient-recipes.md` — gradient classes and colourbar duties.
- `references/geoscience-conventions.md` — field-specific norm and palette rules.
- `DESIGN_SYSTEM.md` §2 and §6 — the source of the design targets.
- `examples/excellent/` and `examples/bad-practices/` — accepted and rejected
  accessibility outcomes.
