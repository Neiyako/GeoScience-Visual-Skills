---
name: typography
description: "Defines the scientific figure typography system shared by statistical charts and geographic maps: font themes A–E and their preset mapping, exact point-size hierarchy with a 6 pt minimum, Comic Sans MS + Xiaolai (小赖字体) as the preferred faces in every preset, Latin+CJK fallback chains (Arial, Times New Roman, Source Han, Noto, Songti, STHeiti, PingFang), STIX/DejaVu math, units and coordinates (25.3 °C, 120 mm, 35°N, 100°E–110°E), true minus, superscripts, glyph coverage, PDF Type 42 embedding, SVG text handling, DPI and physical size. Applies when selecting fonts or sizes, typesetting Chinese–English figures, diagnosing tofu boxes, fake bold, missing minus or substituted fonts, or preparing and auditing journal PDF, SVG and PNG exports. 中文触发词：字体、字号、中文字体、中英文混排、字体缺失、方框乱码、负号、上标、单位格式、地图标注、字体嵌入、导出分辨率。"
---

# Scientific figure typography

Typography is the shared layer of both visualization lines. `statistical-charts`
owns domain-neutral chart grammar; `scientific-cartography` owns CRS, layers and
map furniture. This skill owns faces, sizes, notation and export settings, and
its rules apply to either line without assuming a discipline. Coordinate and
map-label rules apply only when a figure has a spatial axis; a statistical
chart without coordinates uses the same type system but none of that notation.

The executable source of truth is `design-presets/*.yaml`. This skill explains
how to choose a preset, how to verify it on the machine that renders the figure,
and what to check before a figure is declared ready.

**Fixed faces are mandatory.** `DESIGN_CONSTITUTION.md` fixes the primary Latin
face to **Comic Sans MS** and the primary CJK face to **Xiaolai (小赖字体)** for
every preset. An agent may not replace them with Arial, Times, DejaVu or a
system default; another face requires an explicit user request, recorded as a
`DesignException` at STANDARD or a custom token set at CUSTOM. At STRICT a
missing fixed face is a hard error before drawing, never a silent fallback.
The auditor checks the actual resolved font file (`font_manager.findfont`),
not only the declared family string.

## When to use

Use this skill when you need to:

- choose a font theme or preset for a journal figure, thesis, slide, poster,
  teaching handout or report;
- decide serif versus sans, base size, panel-letter size or title hierarchy;
- typeset mixed Latin–Chinese text, math, units, coordinates or superscripts;
- format `25.3 °C`, `120 mm`, `8.5 m s⁻¹`, `35°N`, `100°E–110°E`, `45%` and
  negative values with a true minus;
- diagnose tofu boxes (□), fake bold, missing minus signs, silently substituted
  fonts or oversized CJK glyphs;
- prepare or audit PDF, SVG and raster exports: Type 42 embedding, text-as-text
  SVG, DPI and final physical size.

Do not use it for palette choice (`color-intelligence`), chart selection
(`statistical-charts`), projection and map furniture (`scientific-cartography`)
or multi-panel composition (`scientific-layout`).

## Workflow

1. **Fix the deliverable.** Record venue, final width in mm, reading distance
   and required formats. Width drives every size decision.
2. **Choose a theme and preset** from the decision table below. One theme per
   figure.
3. **Resolve fonts before drawing.** Open a `DesignSession`; `load_tokens`
   hard-errors when a fixed face is unavailable. For a manual diagnostic, run
   the font check, open the preview and record which faces resolved:

   ```bash
   .venv/bin/python -m gsvi font-check --preset chinese-academic --preview out/fonts.png
   ```

4. **Set physical size and point sizes.** Use the preset's figure size and the
   hierarchy below. Never design at a larger size and shrink later.
5. **Typeset the strings.** Apply the notation rules: units, coordinates,
   true minus, en-dash ranges, superscripts and math.
6. **Render inside a DesignSession.** `session.subplots()` enters the token rc,
   and `session.save()` writes PNG/PDF/SVG, audits the live figure and the
   artifacts, and refuses a failed STRICT delivery. For SVG, the session uses
   `svg.fonttype="none"` so text stays live. Do not combine a manual
   `matplotlib_rc` context with `save_figure` and call that design-compliant.
7. **Run rendering QA and the design audit.** Read both verdicts and the
   individual checks:

   ```bash
   .venv/bin/python -m gsvi qa out/figure1.pdf
   .venv/bin/python -m gsvi design audit out/figure1.png out/figure1.pdf out/figure1.svg --preset nature
   ```

8. **Inspect at 100% of final size.** Check tofu, weight, baseline alignment,
   unit spacing and CJK/Latin balance. Iterate at most three rounds; record any
   accepted deviation in the `.meta.json` sidecar.

## Decision rules

### Theme and preset mapping

| Theme | Presets | Latin / CJK (preferred → fallback) | Choose for | Avoid when |
|---|---|---|---|---|
| A Academic Classic | `science`, `cartography`, `terrain` | Comic Sans MS → Times New Roman; Xiaolai → Source Han Serif / Songti | print-first pages whose fallback must match Times body text; atlas and terrain titles | dense sans multi-panels where the serif fallback becomes noisy |
| B Comic Creative | `comic` | Comic Sans MS → DejaVu Sans; Xiaolai → Source Han Sans / STHeiti | informal gallery, teaching, outreach and children's science; the profile with no Arial or Times fallback | a venue requires an Arial- or Times-compatible fallback |
| C Modern Scientific | `nature`, `agu`, `minimal`, `gradient`, `3d` | Comic Sans MS → Arial / Helvetica; Xiaolai → Source Han Sans / PingFang | most journals, multi-panel figures, slides, 3D scenes; the sans fallback survives reduction | contexts that mandate a serif face and reject sans |
| D Chinese Academic | `chinese-academic` | Comic Sans MS → Times New Roman; Xiaolai → Source Han Serif / Songti | Chinese theses, journal figures, funding proposals, bilingual reports | English-only submission where CJK fallback inflates the file |
| E Editorial | `editorial` | Comic Sans MS → Helvetica Neue / Arial; Xiaolai → Source Han Sans | features, annual reports, museum and web narratives | dense journal multi-panels reproduced at small size |

- **Comic Sans MS + Xiaolai are fixed primary faces in every preset** (user
  decision, 2026-12-08); the theme letter selects the fallback/venue profile.
  Neither face is reserved for informal or teaching work.
- **A venue that forbids informal faces requires an explicit user request for
  another primary face**, recorded as a STANDARD `DesignException` or CUSTOM
  tokens. Selecting a preset with a Times/Arial fallback does not change the
  primary face and is not a substitution licence.
- A composite map-plus-statistics figure keeps **one theme** across all panels;
  `cartography` typography with a statistical inset is acceptable, a second
  theme is not.
- If no preset matches the venue, choose the closest theme and record the
  deviation; do not fork rcParams inside the figure script.

### Size hierarchy at final print size

| Element | Size | Weight | Check |
|---|---|---|---|
| Panel letter | 10–12 pt | bold | within 2 pt of title size |
| Figure title | 9–12 pt | bold | 1.2–1.5× base |
| Axis title, colorbar label | 8–9 pt | normal | 1.05–1.15× base |
| Tick labels | 7–8 pt | normal | 0.9–1.0× base |
| Legend | 7–8 pt | normal | same as ticks unless entries wrap |
| Annotation | 7–8 pt | normal | shorten or move text; never shrink below 6 pt |
| Absolute minimum | 6 pt | — | QA fails below 4.5 pt, warns below 6 pt |

Journal presets use 7–8 pt at widths up to 190 mm (`editorial` uses 8.5 pt at
170 mm). Teaching and Chinese presets sit higher (`comic` 11 pt,
`chinese-academic` 10 pt) because canvas and reading distance differ; their
panel letters scale with the title (14 pt and 13 pt), and neither set should be
copied into an 89 mm journal figure. The full per-preset size table is in
`references/font-themes.md`.

### Font fallback chains

| Role | Resolution order (first available wins) |
|---|---|
| Latin preferred (every preset) | Comic Sans MS → Comic Sans → DejaVu Sans |
| Latin serif fallback (A/D) | Times New Roman → STIX Two Text → DejaVu Serif |
| Latin sans fallback (C) | Arial → Helvetica → DejaVu Sans |
| Latin editorial fallback (E) | Helvetica Neue → Helvetica → Arial → DejaVu Sans |
| CJK preferred (every preset) | Xiaolai → Source Han (Sans or Serif) → Noto CJK → PingFang / Songti → STHeiti |
| CJK serif fallback (A/D) | Source Han Serif SC → Noto Serif CJK SC → Songti SC → STSong → STHeiti |
| CJK sans fallback (B/C/E) | Source Han Sans SC → Noto Sans CJK SC → PingFang SC → STHeiti → Songti SC |
| Math | STIX (`stix`) for Themes A/C/D/E; DejaVu Sans (`dejavusans`) for Theme B |

Every preset requests the Latin and CJK preferred rows; the theme-specific rows
are fallback tails, so a host without Comic Sans MS or Xiaolai still resolves to
the venue's intended family. A chain is a resolution order, not a guarantee. The
rc builder drops faces that do not exist on the rendering machine and keeps the
remaining order; the first available entry renders. Run `font-check` on the
rendering machine to see what was dropped. Full pairing and spacing rules are in
`references/mixed-script.md`.

### Notation rules

| Item | Write | Avoid | Why |
|---|---|---|---|
| Temperature | `25.3 °C` | `25.3°C`, `25.3 C` | °C is a unit; keep the space |
| Precipitation | `120 mm` | `120mm` | number–unit separation |
| Wind speed | `8.5 m s⁻¹` | `8.5 m/s`, `8.5 ms-1` | SI compound unit and superscript |
| Latitude | `35°N` | `35° N`, `35N` | coordinate style has no space before the hemisphere |
| Longitude | `100°E` | `100 E` | same convention |
| Longitude range | `100°E–110°E` | `100°E-110°E` | en dash, not hyphen |
| Percentage | `45%` | `45 %` | no space before `%` |
| Negative anomaly | `−5.2 °C` | `-5.2 °C` | U+2212 true minus, not hyphen |
| Year range | `1980–2020` | `1980-2020` | en dash for ranges |
| Panel letters | lowercase `a, b, c` or uppercase `A, B, C` | mixing cases | one convention per figure |

- Units take a thin space (U+2009) where the engine supports it; a normal space
  is an acceptable fallback. `°` inside coordinates and `%` take no space.
- Use `gsvi.cartography.fmt_lon` / `fmt_lat` for hemisphere suffixes rather
  than assembling coordinate strings by hand.
- Superscripts: Unicode for simple units (`m s⁻¹`, `m²`, `m³`) only after glyph
  coverage passes; mathtext for general powers, subscripts and chemistry.
- Math variables are italic; units and operators inside math are upright:
  `$T_{\mathrm{2m}} = \overline{T} + A\sin(2\pi t/P)$`.

## Engine and tooling

Matplotlib is the reference engine. The preset drives every typographic
rcParam through the design adapter:

```python
from gsvi.design import DesignSession

with DesignSession("nature", level="strict") as session:
    fig, ax = session.subplots()
    ax.set_title("Temperature anomaly")
    ...
```

`DesignSession` enters the token rc from `expected_rc()`, which sets
`font.family`, `font.serif`, `font.sans-serif`,
`font.size`, all element sizes, `mathtext.fontset`, `axes.unicode_minus`,
`pdf.fonttype: 42` and `svg.fonttype: "none"`. Do not re-specify those keys by
hand.

| Job | API |
|---|---|
| Audit one preset's stack | `gsvi.fonts.theme_font_report(preset)` |
| Render a specimen page | `gsvi.fonts.render_font_preview(path, preset)` |
| Check glyphs in one file | `gsvi.fonts.glyph_coverage(font_path, text)` |
| Check a list of faces | `gsvi.fonts.check_fonts(names)` |
| Mandatory agent render path | `gsvi.design.DesignSession(preset, level="strict")` |
| Audit delivered fonts | `gsvi design audit <artifacts>` (`.design-qa.json`) |
| PDF font embedding | `gsvi.qa.inspect_pdf(path)` |

The CLI mirrors these checks: `font-check` → `theme_font_report` plus
`render_font_preview`; `qa` → `inspect_image` / `inspect_pdf`; `preset
--format rc` → `matplotlib_rc`. `qa` prints the verdict and every non-pass row;
add `--json-out <path>` for the full check list. If the CLI is unavailable, the
Python calls above are equivalent evidence.

Other engines reuse the tokens: `to_plotly_template("nature")` for Plotly,
`to_ggplot_theme("nature")` for ggplot2, `to_css` / `to_tokens` for web and
editorial layouts. Fonts must exist on the rendering host; an R or Kaleido
export that runs in CI without the font will substitute silently. QGIS, GMT and
Illustrator use their own text engines, so carry over the same size and
fallback decisions and verify the exported PDF rather than trusting the canvas.

## Quality gates

Run these in order; a later gate cannot rescue a failed earlier one.

| Gate | Evidence | Command | Pass condition |
|---|---|---|---|
| 1 Font resolution | `resolved_latin`, `resolved_cjk`, `cjk_glyph_coverage.ok` | `font-check --preset ... --preview ...` | a CJK face resolves and the coverage probe has no missing glyphs; any missing face is accepted in writing |
| 2 Minimum size | `visual.min_font_size`, `visual.small_font_warning` | save-time QA in `<stem>.qa.json` | no warning below 6 pt; any text below 4.5 pt is a hard fail |
| 3 Notation | rendered strings at 100% | open the PNG/PDF | units, coordinates, minus, dashes and superscripts match the tables |
| 4 PDF embedding | `output.pdf_fonts_embedded` | `qa <figure>.pdf` | every discovered font is embedded; treat a warning as blocking for submission |
| 5 Physical size | `output.pdf_physical_width`, `output.physical_width` when `expected_mm` is supplied; otherwise sidecar `figure_mm` versus reported page size | `qa <figure>` plus the sidecar | page or raster width within 8% of the preset width |
| 6 Verdict | both reports | `qa <figure>` and save-time QA | `PASS`, or `CONDITIONAL_PASS` with a written reason; `FAIL` blocks |

Use the project verdict vocabulary: `PASS`, `CONDITIONAL_PASS`, `FAIL`,
`INSUFFICIENT_EVIDENCE`, `NOT_RUN`. `NOT_RUN` is not a pass; a missing check
must be resolved or reported as insufficient evidence.

## References

- `references/font-themes.md` — themes A–E in full, the 11-preset table with
  exact sizes and widths, theme-selection matrix, rc mapping and platform
  expectations.
- `references/mixed-script.md` — Latin+CJK pairing and spacing, math fontsets,
  units, true minus, superscripts, glyph-coverage probes and the five failure
  modes with detection and fixes.
- `references/export.md` — PDF Type 42, SVG text modes, DPI and physical-size
  arithmetic, `save_figure` recipe, QA check ids and a preflight checklist.

Worked figures live in the repository gallery:
[examples/statistical/](../../examples/statistical/) for domain-neutral charts
and [examples/cartography/](../../examples/cartography/) for maps. This skill
adds no `examples/` directory of its own; link to those outputs rather than
duplicating them.

