# GSVI Design Constitution

> **Status: mandatory.** This document is the human-readable mirror of
> `design-presets/constitution.yaml`. The YAML is executable; this document
> explains the intent. If they disagree, the YAML plus
> `python -m gsvi design verify-presets` decides, and the disagreement is a bug.
>
> Supremacy: a figure is compliant only when the Design Compliance Auditor has
> inspected the rendered artifact or the live figure and returned `PASS` for the
> `design` category. A source file that merely imports a preset is not evidence
> of compliance. `NOT_RUN` is never a pass.

## Article I — One source of truth

1. `design-presets/*.yaml` are the only executable design tokens. Presets listed
   in `design-presets/manifest.yaml` are the shipped public contract.
2. `gsvi.design.DesignTokens` is the only object renderers may consume. It loads
   a preset, validates it against this Constitution, resolves fonts, expands
   palettes and exposes the fingerprint written into every sidecar.
3. No renderer may define its own default palette, font stack, background,
   line width, figure size or color cycle. If a value is not in the tokens, the
   renderer must fail rather than invent one.
4. `gsvi.presets.matplotlib_rc()` remains the low-level rc builder for backward
   compatibility. New agent code must use `gsvi.design.DesignSession`, which
   calls the same builder and records that it did.

**Rule IDs:** `design.theme_initialized`, `design.tokens_present`.

## Article II — Typography

### II.1 Fixed faces

| Role | Face | Rule |
|---|---|---|
| Latin | **Comic Sans MS** | Fixed default in every preset. First family in every Latin stack. |
| CJK | **Xiaolai（小赖字体）** | Fixed default in every preset. First CJK family. |
| Math | `stix` or `dejavusans` | Must match the preset's `font.math`. |

A different primary face is allowed only when **the user explicitly asks for
it**. The request is recorded as a `DesignException` (STANDARD) or as a custom
token set (CUSTOM); it is never an agent preference. In STRICT the fixed faces
must be available on the machine. A missing fixed face is a hard error; silent
substitution is forbidden.

Latin fallbacks (`Arial`, `Helvetica`, `Helvetica Neue`, `Times New Roman`,
`DejaVu Sans`, `DejaVu Serif`, `STIX Two Text`) and CJK fallbacks (`Source Han
Sans/Serif SC`, `Noto Sans/Serif CJK SC`, `PingFang SC`, `STHeiti`, `Songti SC`,
`STSong`) exist for glyph coverage and platform portability. They are declared
in the preset chain, recorded in the audit evidence, and never chosen as the
primary face by an agent.

### II.2 Hierarchy

The preset defines six sizes at final print size:

| Element | Token | Rule |
|---|---|---|
| Panel letter | `font.panel_size` | 9–14 pt, bold, one convention (a/b/c or A/B/C) per figure |
| Figure / axes title | `font.title_size` | bold; the six-size set must span at least 1.25× from largest to smallest |
| Axis title / colorbar label | `font.label_size` | normal |
| Tick label | `font.tick_size` | normal |
| Legend | `font.legend_size` | normal |
| Annotation | any size ≥ 6 pt | must stay within the six-size budget |

Hard rules:

- Minimum 6 pt anywhere in the final print; below 4.5 pt is an unconditional
  failure, not a warning.
- At most six distinct sizes in one figure; at most three family groups
  (Latin primary, CJK primary, math).
- Hierarchy is measured as `max(all six sizes) / min(all six sizes) ≥ 1.25`.
  This is the same definition the visual QA and `verify-presets` use; a CJK
  thesis preset may keep title/base at 1.20 when its tick/legend scale still
  provides the required separation.
- Title, axis label, tick and legend text must use their token size (±0.5 pt).
  Annotations may use another size only if it is already one of the six.
- Never fake bold. `title_weight: bold` and `panel_weight: bold` are the only
  bold defaults; body text is normal.
- Mixed Latin–CJK text keeps Latin in Comic Sans MS and CJK in Xiaolai. Units,
  coordinates, true minus and thin spaces follow `skills/typography`.

**Rule IDs:** `design.font_family_declared`, `design.font_actual_file`,
`design.font_availability`, `design.font_sizes`, `design.font_weights`.

## Article III — Colour

### III.1 Semantic roles

Every preset maps six roles; the first three are mandatory.

| Role | Kind allowed | Use |
|---|---|---|
| `categorical` | qualitative | nominal categories, groups |
| `sequential` | sequential or terrain | ordered magnitude |
| `diverging` | diverging | signed deviation with a meaningful midpoint |
| `cyclic` | cyclic | direction, phase, season |
| `terrain` | terrain | elevation, bathymetry |
| `density` | sequential or density | point/field density |

The palette catalog (`palettes/catalog.yaml`) is the approved universe. A
figure may use a catalog palette other than the preset role only when the
deviation is declared through the token override API and recorded in the
sidecar. Invented hex colors are never compliant.

### III.2 Hard rules

- `jet`, `rainbow`, `gist_rainbow`, `hsv` and `turbo` are prohibited for
  continuous scientific fields.
- Qualitative palettes are never interpolated into a gradient. `to_cmap()`
  returns a `ListedColormap` for them; overriding `listed=False` is a violation.
- Maximum eight qualitative categories per figure. Beyond eight, group, facet
  or use direct labels.
- Red–green alone is not a categorical encoding; run the CVD analyser.
- Every visible artist color must be within ΔE76 ≤ 1.5 of a token color.
  Raster artifacts use ΔE76 ≤ 10 to absorb antialiasing; no more than 5% of ink
  pixels may fall outside the approved set.
- Pure white is allowed as paper/background. Pure black is allowed only when a
  preset token names it; otherwise use the preset ink token.
- The background of the figure and each axes must equal the token value. A
  transparent export is non-compliant for journal delivery.

**Rule IDs:** `design.colors_approved`, `design.palette_roles`,
`design.background`, `design.png_background`, `design.png_palette`,
`design.svg_colors`.

## Article IV — Gradients

1. A gradient must be one of three kinds: **data-driven** (position encodes a
   real variable), **within-mark** (lighter-to-darker version of the mark's own
   value) or **decorative** (backgrounds, headers, separators only).
2. A decorative gradient never touches data marks or unordered categories.
3. Data-driven gradients come from the preset's `sequential`, `diverging`,
   `terrain` or `density` role, or from a declared catalog override. Stops must
   be members of that palette's sampled path.
4. Qualitative palettes cannot be interpolated. A `LinearSegmentedColormap`
   built from a qualitative palette is a violation even if the colors are
   individually approved.
5. When a figure declares gradient encoding (`require_gradient=True`), at least
   one approved gradient must be present in the live figure or SVG. Omitting it
   is a failure; the auditor cannot invent the missing encoding.
6. The preset's `gradient.strategy`, `lighten` and `alpha_range` govern
   within-mark shading. Ad-hoc lightening factors are unauthorized.

**Rule IDs:** `design.gradient_required`, `design.gradient_approved`,
`design.gradient_interpolation`, `design.svg_gradients`.

## Article V — Layout, background, axes, legends, annotations

| Element | Rule |
|---|---|
| Figure background | equals `figure.facecolor`; opaque |
| Axes background | equals `axes.facecolor` |
| Spines | exactly the preset's `axes.spines` list; color and width from tokens |
| Ticks | direction, length and width from `axes.*` |
| Grid | on only when `axes.grid: true`; color/width/alpha from tokens |
| Legend | frame on/off from `legend.frame`; edge color, font size and spacing from tokens |
| Colorbar | outline, label size, tick size, fraction, pad and aspect from `colorbar.*` |
| Panel letters | position `[-0.10, 1.02]`, bold, 9–14 pt, one case convention |
| Margins | minimum 1.0 mm clear ink margin; axes area 25–95% of canvas |
| Annotation | uses token ink, token size budget and the fixed font chain |

**Rule IDs:** `design.axes_frame`, `design.legend`, `design.colorbar`,
`design.layout`, `design.panel_labels`, `design.png_background`.

## Article VI — Consistency across figures

A batch delivered as one set (a paper, report, slide deck or atlas) must share:

- the same preset id (or the same custom token fingerprint);
- the same resolved Latin/CJK/math font files;
- the same palette ids for every semantic role;
- the same six typography tokens;
- the same background and axes colors;
- the same line-width family.

A deliberate difference requires a batch-scoped `DesignException` naming the
figure and the reason. `audit_batch()` compares sidecars and fails on any
undeclared divergence.

**Rule IDs:** `design.batch_preset`, `design.batch_fonts`,
`design.batch_palettes`, `design.batch_typography`, `design.batch_background`.

## Article VII — Enforcement

| Level | Use | Behaviour |
|---|---|---|
| **STRICT** (default for agent-generated figures) | scientific delivery | No exceptions. Any design `fail`, `warn` or required `not_run` rejects the output. Missing fixed fonts abort before rendering. Safe auto-correction runs, then the figure is re-audited; remaining violations raise. |
| **STANDARD** | human-directed work with a documented deviation | A `fail`, `warn` or required `not_run` is accepted only with a matching `DesignException(check_id, reason, approved_by)`. The exception is written into the report and sidecar. |
| **CUSTOM** | user-supplied theme | Custom tokens are validated against this Constitution. Internal consistency is still enforced across the batch. Exceptions follow STANDARD rules. |

Delivery gate: a STRICT session writes artifacts, audits them, and moves the
whole output set to `.gsvi-rejected/` if the design verdict is not `PASS`. The
caller gets `DesignComplianceError` with the failing check ids. Nothing that
failed is left at the delivery path.

**Rule IDs:** `design.enforcement_level`, `design.delivery_gate`.

## Article VIII — Agent workflow (mandatory)

Every agent that generates a scientific figure MUST execute these seven steps
in order. The `DesignSession` API makes steps 1–4 inseparable and steps 5–7
automatic; bypassing it is itself a violation.

1. Read this Constitution.
2. Load the official `DesignTokens` for the chosen preset.
3. Initialize the rendering adapter (`MatplotlibAdapter`, `SeabornAdapter`,
   `PlotlyAdapter`, `AltairAdapter`, `SVGAdapter` or `ThreeJSAdapter`).
4. Render using token values only.
5. Run the Design Compliance Auditor on the live figure and every artifact.
6. Correct violations and regenerate. Data-encoding violations are never
   silently "fixed"; they raise.
7. Deliver only artifacts whose design verdict is `PASS` (or a documented
   STANDARD/CUSTOM acceptance).

Agents MUST NOT substitute preferred fonts, invent palettes, ignore gradient
requirements, replace approved styling with generic defaults, or claim
compliance without running validation.

## Article IX — Amendment

A change to this Constitution, its YAML mirror, a shipped preset or an approved
font/palette list is an amendment. Amendments require:

1. a single change editing `DESIGN_CONSTITUTION.md` and
   `design-presets/constitution.yaml` together;
2. `python -m gsvi design verify-presets` returning `PASS`;
3. the full test suite, including the adversarial design tests, returning
   `PASS`;
4. a note in `CHANGELOG.md` naming the rule and the reason.

An agent cannot amend the Constitution to make its own output pass.
