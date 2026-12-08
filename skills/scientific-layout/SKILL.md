---
name: scientific-layout
description: "Composes single- and multi-panel scientific plates: 1×2 comparisons, 2×2, 2×3 and 3×3 grids, map+profile+scatter composites and inset maps, with shared axes, shared colorbars, one panel-letter convention, controlled margins, whitespace, visual weight, alignment and consistent fonts. Use when planning a figure grid, assigning panels, sizing a plate at 89/120/183/190 mm, aligning shared scales, placing colorbars, choosing a/b/c versus A/B labels, writing a structured caption, or checking that a multi-panel figure reads as one system. 触发词：多面板、拼图、子图布局、面板编号、共享坐标轴、共享色标、图注、期刊排版、插图版式。"
---

# Scientific Layout

Layout is the shared layer between the statistical and geographic lines.
`statistical-charts` owns chart grammar and makes no latitude, longitude or CRS
assumptions; `scientific-cartography` owns CRS, projections and map furniture.
This skill owns composition only: panel placement, alignment, shared scales,
lettering and captions. One plate uses one preset, one font theme, one
panel-letter convention and one colour registry. All examples use deterministic
synthetic data from `gsvi.data`; the island is fictional and nothing is downloaded.

**One plate is one design session.** A multi-panel plate must be rendered inside
one `DesignSession`, so every panel inherits the same token fingerprint,
palette roles, fonts, background and panel-letter style. Mixing presets,
switching rc mid-plate, or saving each panel with a separate legacy
`save_figure` call breaks cross-figure consistency and is a design failure even
when each panel looks acceptable alone. `DesignSession.panel_labels()` writes
the token letter size/weight/position; the auditor checks the actual text
objects, not only the helper call.

## When to use

Use this skill when the job is:

- planning a single panel, 1×2 comparison, 2×2, 2×3 or 3×3 grid, a
  map+profile+scatter composite, or an inset map;
- assigning panels to cells and choosing the primary panel;
- fixing shared axes, shared colorbars, legends, class breaks, margins, gutters,
  whitespace, visual weight, alignment or a font that changes between panels;
- choosing lowercase `a, b, c` or uppercase `A, B, C` labels;
- sizing at 89, 120, 183 or 190 mm and checking the 6 pt floor;
- writing a caption with title, panel descriptions, provenance, methods, n,
  uncertainty and a synthetic-data note;
- auditing a rendered multi-panel PNG/PDF as a plate, not as separate charts.

Do not use it for chart selection (`statistical-charts`), CRS/map furniture
(`scientific-cartography`), terrain relief (`terrain-relief`), palette semantics
(`color-intelligence`), font export (`typography`) or the final QA verdict
(`rendering-qa`). A single chart with no composition decision does not need it.

## Workflow

1. **Plan the grid.** Count distinct messages, not datasets; apply the grid table.
2. **Assign panels.** Primary result in the largest cell or first reading
   position; group related panels by row or column. Maps keep CRS and furniture;
   chart panels keep Cartesian axes.
3. **Fix shared scales.** Share only the same variable, unit and range; otherwise
   label each scale separately.
4. **Set margins, gutters and type.** Choose the final width, then the preset;
   reserve space for letters, colorbar labels and axis titles.
5. **Add labels.** Use `gsvi.style.panel_labels`; reading order left to right, top
   to bottom; caption order matches.
6. **Write the caption.** Seven-field order; include the synthetic-data note.
7. **Render inside one DesignSession.** Create the plate with
   `session.subplots(...)` and save with `session.save(..., formats=("png", "pdf"))`.
   The session applies the token rc to every panel and audits the plate as one
   artifact set.
8. **Run QA and the design audit.** Open the PNG at final width, run `gsvi qa`
   and `gsvi design audit`, check greyscale and deuteranopia; iterate at most
   three rounds.

```python
from gsvi.data import experiment_groups
from gsvi.design import DesignSession

df = experiment_groups(n_per=60, seed=101)
groups = ["Control", "Treatment A", "Treatment B"]

with DesignSession("nature", level="strict", width_mm=183, height_mm=160) as session:
    colors = session.tokens.categorical_colors
    fig, axes = session.subplots(2, 2)
    for ax, group, color in zip(axes.ravel(), groups, colors):
        values = df.loc[df["group"] == group, "response"]
        ax.hist(values, bins=14, color=color, edgecolor="white", linewidth=0.4)
        ax.set_title(group)
        ax.set_xlabel("Response (score points)")
        ax.set_ylabel("Count")
    ax = axes[1, 1]
    for group, color in zip(groups, colors):
        sub = df[df["group"] == group]
        ax.scatter(sub["covariate"], sub["response"], s=8, color=color, label=group)
    ax.set_xlabel("Covariate (years)")
    ax.set_ylabel("Response (score points)")
    ax.legend(frameon=False)
    session.panel_labels(fig, axes.ravel(), labels=list("abcd"))
    result = session.save(
        fig, "out/fig2_2x2", formats=("png", "pdf"),
        meta={"title": "Two-by-two comparison",
              "data": {"synthetic": True, "generator": "experiment_groups",
                       "seed": 101}})
print(result["design_qa"]["verdict"])
```

## Decision rules

### Grid by number of messages

| Messages | Grid | Default size | Rule |
|---|---|---|---|
| 1 | Single | 89×60 (`nature`) or 89×65 (`science`) | No letter unless part of a lettered series |
| 2 equal | 1×2 | 183×70 | Share y when variable, unit and range match |
| 3 | 1×3 or 2×2 with one span | 183×70 or 183×160 | Never leave an empty quarter |
| 4 | 2×2 | 183×160 | Rows and columns each encode a factor, or context above detail |
| 5–6 | 2×3 | 183×120 | Group by row; 56 mm cells need short labels |
| 7–9 | 3×3 | 183×180 | Only comparable small multiples with identical limits |
| Map + profile + scatter | 2×2, map spans top row | 183×160 | a map; b profile; c scatter |
| Map + locator | Map plus inset | 183×120 | Inset 20–30% of parent; context only |

At 89 mm, two columns give 40.5 mm cells and three give 26.3 mm: use one column
unless the content is a compact sparkline row. Full arithmetic is in
`references/layout-patterns.md`.

### Shared axes

- Share only the same variable, unit and range. Different units never share.
- Keep interior ticks, hide only repeated tick labels (`labelleft=False`,
  `labelbottom=False`); put the axis title once, on the outer edge.
- Align zero lines exactly for signed scales; use symmetric limits.
- Do not share an axis when x variables differ. Align the grid, not the data.
- A zoom panel gets independent limits and a caption statement.

### Shared colorbars and legends

- One colorbar per variable per row or column, never one per panel.
- A shared bar requires the same variable, unit and range; different ranges get
  separate bars even with the same palette. Use one `norm` object per shared bar.
- Label every bar with variable and unit; 7 pt ticks, 8–9 pt label.
- One categorical legend per plate; direct labels inside panels are better.
- Reserve 8–12 mm on the right for a vertical bar and its label.
- Pass the panel group to the helper:
  `add_colorbar(fig, mesh, list(axes[:, 1]), "nature", label="Precipitation (mm yr⁻¹)")`.

### Panel labels

- Lowercase `a, b, c` is the default for Nature-like and general journal plates;
  uppercase `A, B, C` is the traditional print alternative. Choose one and use it
  in every panel and the caption. Never mix `a` with `B`.
- Letter every data panel, including a spanning map. Do not letter colorbars,
  insets, legends or decorative strips.
- `gsvi.style.panel_labels` applies the preset's 10–12 pt bold size at
  `(-0.10, 1.02)`. Keep one offset for the whole plate.
- A spanning panel is read at its first cell and counts once. Parenthesised
  `(a), (b)` labels are allowed only when every label and the caption use them.

### Margins, whitespace, visual weight and alignment

| Space | 89 mm | 120 mm | 183 mm | 190 mm |
|---|---|---|---|---|
| Outer margin | 3 mm | 4 mm | 4 mm | 4 mm |
| Gutter inside a group | 2 mm | 2.5 mm | 3 mm | 3.5 mm |
| Gap between groups | 3–4 mm | 4–5 mm | 5–6 mm | 5–6 mm |
| Panel-letter reserve | 3 mm | 3 mm | 4 mm | 4 mm |
| Colorbar reserve | 8 mm | 10 mm | 11 mm | 12 mm |

- Constrained layout is the default; do not hand-tune unless a span or inset
  requires it.
- Whitespace carries grouping: the gap between groups must exceed the gap inside
  a group. Equal gaps make unrelated panels look related.
- Equal cells mean equal importance. A span or row ratio encodes hierarchy; a
  heavier frame or louder fill must not.
- Keep one primary panel at or below half the plate area unless it is a map that
  carries the argument.
- Use one frame style, one line-weight range and one marker-size range. A 2 pt
  frame beside a 0.6 pt frame reads as a claim about certainty.
- Align panel edges, zero lines and colorbar ends to the grid. Put axis titles on
  outer edges; never repeat the same title in every panel.
- Per-panel titles or one plate title, not both.

### Fonts and sizes

- One preset and one font theme (A–E) per figure. Every preset requests Comic
  Sans MS Latin and Xiaolai (小赖字体) CJK; Arial, Times New Roman, Source Han
  Sans/Serif, Noto CJK, Songti, STHeiti and PingFang are glyph/platform
  fallbacks. Math uses STIX (DejaVu Sans for `comic`). A venue that explicitly
  forbids informal faces requires an explicit user request for another primary
  face, recorded as a STANDARD exception or CUSTOM tokens; switching the preset
  alone does not change the fixed primary faces.
- Set type through the `DesignSession` token rc (`expected_rc`); never assign a
  different `fontfamily` inside one panel.
- Final print sizes come from the preset; panel letters must stay in the
  Constitution's 9–14 pt range and use the token weight/position. The absolute
  floor is 6 pt, and below 4.5 pt is a failure.
- Design at final width. Shrinking a 183 mm plate to 89 mm breaks the size floor
  and the line weights.

### Sizing by venue width

| Width | Preset | Typical plate | Use |
|---|---|---|---|
| 89 mm | `nature` (89×60), `science` (89×65) | Single or compact 1×2 | Single-column journal |
| 120 mm | `minimal` (120×75) | Single or 1×2 | Report, slide, editorial |
| 183 mm | `nature`, `cartography` (183×120) | 1×2 183×70; 2×2 183×160; 2×3 183×120; 3×3 183×180 | Double-column or atlas |
| 190 mm | `agu` (190×120) | 2×3 190×115; 2×2 190×150 | Wide earth-science plate |

Journal presets are **visual references, not official rules**. Check the target
journal's current guidelines for width, font, dpi, colour policy, format,
panel-letter case and caption style. `references/journal-reference.md` lists the
preset values and preflight checklist.

### Insets and composites

- A locator inset is context, not a second data map: 20–30% of the parent, over
  empty water or outside the frame, no labels or graticule, study-area box with
  `study_area_box`.
- Bundled synthetic examples build the inset from
  `gsvi.data.synthetic_geography` geometry. `gsvi.cartography.add_locator_inset`
  reads Natural Earth from the network or cache only when `land_geometry` is
  omitted; passing a synthetic `land_geometry` is download-free and is the
  supported example path. A default call without geometry is for real-data
  projects with a documented cache.
- An inset chart is 25–35% of the parent and may drop 1 pt but not below 6 pt.
  The caption states what the inset adds.
- In a map+profile+scatter composite the map owns projection, extent, layers and
  furniture; profile and scatter are Cartesian panels with their own units. One
  preset, one font theme, one shared colorbar for the map variable only. The
  runnable recipe is in `references/layout-patterns.md`.

### Caption structure

Write in this order; details and worked examples are in
`references/captions.md`.

1. **Title sentence** — one declarative claim, 12–20 words, no "Figure shows".
2. **Panel description** — one clause per panel in letter order; mark, unit,
   transform.
3. **Data provenance** — generator/seed for synthetic data; source, version,
   licence and CRS for real data.
4. **Methods** — processing, fit, aggregation, classification or projection.
5. **n** — per panel and per group; exclusions stated.
6. **Uncertainty** — SD, SE, CI level and method, IQR, ensemble size or none.
7. **Synthetic-data note** — explicit; the island is fictional when used.

Target 100–180 words for a 2×2 and 120–220 for a 2×3; working ranges, not journal
rules.

## Engine and tooling

Matplotlib is the reference engine for plates; Cartopy enters only through the
map panel. Other engines may render panels, but the same grid, label and caption
decisions apply.

| Job | API |
|---|---|
| Plate with the preset's physical size | `gsvi.design.DesignSession(width_mm=..., height_mm=...)` |
| Preset rcParams | `gsvi.design.DesignTokens.expected_rc`, `DesignSession.subplots` |
| Panel letters | `gsvi.design.DesignSession.panel_labels` |
| Preset-styled colorbar | `gsvi.design.DesignSession.colorbar` |
| Partial frame | `gsvi.style.despine` |
| Cartopy map panel | `gsvi.style.style_geoaxes` |
| Study-area box | `gsvi.cartography.study_area_box` |
| Real-data locator inset (cached only) | `gsvi.cartography.add_locator_inset` |
| Spanning cells and row ratios | `matplotlib.gridspec.GridSpec` |
| Save with sidecars | `gsvi.design.DesignSession.save` |
| Design compliance report | `gsvi.design.audit_artifacts`, `gsvi design audit` |
| QA checks and verdicts | `gsvi.qa`, `gsvi.qa.report` |
| Palettes by role | `gsvi.palettes.get_palette`, `to_cmap`, `subset_palette` |

```bash
.venv/bin/python -m gsvi preset --name nature --format rc
.venv/bin/python -m gsvi font-check --preset nature --preview out/fonts.png
.venv/bin/python -m gsvi palette-analyze --id vik --json
.venv/bin/python -m gsvi qa out/fig2_2x2.png --json-out out/fig2_2x2.qa.json
```

## Quality gates

`DesignSession.save` writes the `.qa.json`, `.visual-qa.json`,
`.scientific-qa.json` (when supplied) and `.design-qa.json` sidecars. The
verdict vocabulary is `PASS`, `CONDITIONAL_PASS`, `FAIL`,
`INSUFFICIENT_EVIDENCE`, `NOT_RUN`; the design verdict is separate and a
check-level `not_run` is never a pass. `FAIL` blocks release;
`CONDITIONAL_PASS` ships only with the written reason.

| Gate | Pass condition | Evidence |
|---|---|---|
| Grid complete | No unintended empty cell; every panel has a message | `visual.empty_axes` plus the plan |
| Shared scales | Same variable/unit/range share; different ones do not | Limits, colorbar labels, caption |
| Colorbar | One per variable per group; units on every bar | `scientific.colorbar_label` |
| Axis labels | Every numeric axis has a label with units | `scientific.axis_labels` |
| Panel labels | One convention; every data panel lettered; caption matches | `design.panel_labels` plus figure/caption |
| Fonts | One preset/family; no manual switch | `design.font_actual_file`, `font-check` |
| Font floor | No text below 4.5 pt; no warning below 6 pt | `visual.min_font_size`, `visual.small_font_warning` |
| Text safety | No severe overlap; all text inside canvas | `visual.text_overlap`, `figure.text_inside_canvas` |
| Output | 300 dpi minimum; PDF fonts embedded; page and raster size match | `output.dpi_expected`, `output.pdf_fonts_embedded`, `output.pdf_page_size`, `output.dimensions` |
| Caption | Seven fields present, including n and synthetic note | Caption versus `references/captions.md` |

```bash
.venv/bin/python -m gsvi qa out/fig2_2x2.png --json-out out/fig2_2x2.qa.json
.venv/bin/python -m gsvi qa out/fig2_2x2.pdf --json-out out/fig2_2x2.pdf.qa.json
.venv/bin/python -m gsvi palette-analyze --id vik --json
.venv/bin/python -m gsvi font-check --preset nature --preview out/fonts.png
```

Open the PNG at final width, then in greyscale and under deuteranopia. Code
inspection is not visual evidence. Stop after three iterations and report the
residual defects rather than moving a threshold.

## References

- [Layout patterns](references/layout-patterns.md) — patterns, sizing
  arithmetic, shared axes and colorbars, labels, insets, the composite recipe,
  anti-patterns and layout QA.
- [Captions](references/captions.md) — seven-field structure, provenance, n and
  uncertainty wording, worked captions, forbidden phrases and a QA checklist.
- [Journal and venue reference](references/journal-reference.md) — 89/120/183/190
  mm classes, preset values, label conventions, output arithmetic and preflight;
  presets are visual references, not official rules.
- Repository examples: [2×2 map plate](../../examples/cartography/07_multi_region.py),
  [inset map](../../examples/cartography/08_inset_locator.py) and the
  [2×3 panel plate](../../examples/excellent/02_panel_2x3.py), a 183×120 mm
  six-panel grid. All use synthetic data; do not copy them into this skill.
- Related skills: `statistical-charts`, `scientific-cartography`,
  `terrain-relief`, `color-intelligence`, `typography`, `rendering-qa`,
  `visual-director`; paths in [SKILL_INDEX.md](../../SKILL_INDEX.md).
