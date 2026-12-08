# Font themes and preset mapping

> The five themes describe intent; `design-presets/*.yaml` is the executable
> truth. This reference expands the theme table in `SKILL.md` and records the
> exact per-preset typography consumed by `gsvi.presets.matplotlib_rc`.

## 1. Themes A–E

| Theme | Latin (preferred → fallback) | CJK (preferred → fallback) | Math | Fallback / venue profile |
|---|---|---|---|---|
| A Academic Classic | Comic Sans MS → Comic Sans → Times New Roman → STIX Two Text → DejaVu Serif | Xiaolai → Source Han Serif / Songti → STHeiti | STIX | serif-tail profile for Times-set pages; print-first |
| B Comic Creative | Comic Sans MS → Comic Sans → DejaVu Sans | Xiaolai → Source Han Sans / STHeiti | DejaVu Sans | minimal-tail profile; informal gallery and outreach |
| C Modern Scientific | Comic Sans MS → Comic Sans → Arial / Helvetica → DejaVu Sans | Xiaolai → Source Han Sans / PingFang → STHeiti | STIX | sans-tail profile; journals, slides and 3D |
| D Chinese Academic | Comic Sans MS → Comic Sans → Times New Roman → STIX Two Text → DejaVu Serif | Xiaolai → Source Han Serif / Songti → STHeiti | STIX | bilingual profile with generous leading |
| E Editorial | Comic Sans MS → Comic Sans → Helvetica Neue / Arial → DejaVu Sans | Xiaolai → Source Han Sans / PingFang | STIX | editorial sans-tail profile |

The preferred faces are identical in all five themes (user preference,
2026-12-05): **Comic Sans MS** for Latin and **Xiaolai (小赖字体)** for CJK. The
theme letter now selects the fallback/venue profile used when a preferred face
is missing. Theme names are stable identifiers used in this skill and in
`DESIGN_SYSTEM.md`; the preset names are the executable identifiers. A figure
records its preset id, not its theme letter, in the sidecar.

## 2. Theme-selection matrix

| Condition | Theme | First preset | Reason |
|---|---|---|---|
| Traditional journal, serif body text | A | `science` | serif fallback tail matches a Times-set page and boxed axes |
| Regional/global atlas, terrain plate | A | `cartography`, `terrain` | Times fallback titles read as cartographic furniture |
| English journal, multi-panel, compact labels | C | `nature` | Comic Sans leads; Arial fallback stays legible at 7 pt and survives reduction |
| AGU/AMS-style double-column earth science | C | `agu` | 190 mm canvas, visible grid, heavier colorbar |
| Slides, reports, 3D scene labels | C | `minimal`, `3d` | screen-first hierarchy and whitespace |
| Outreach, data journalism, cover graphic | C | `gradient` | larger title, stronger display hierarchy; the preferred face already fits the audience |
| Chinese thesis, funding proposal, bilingual report | D | `chinese-academic` | 10 pt base and 1.35 leading fit CJK density; Times fallback |
| Teaching, workshop, children's science | B | `comic` | informal minimal-tail profile; Comic Sans is preferred in every preset |
| Feature, annual report, museum panel | E | `editorial` | 12 pt title over 8.5 pt body carries narrative; Helvetica Neue fallback |

## 3. Preset typography table

All sizes are points at the saved physical size, copied from the preset YAML.
The size column order is base / title / label / tick / legend / panel.

| Preset | Theme | Width (mm) | base / title / label / tick / legend / panel | Primary venue |
|---|---|---|---|---|
| `nature` | C | 89 | 7 / 9 / 8 / 7 / 7 / 10 | journal multi-panel |
| `science` | A | 89 | 8 / 10 / 9 / 8 / 8 / 11 | print-first serif journal |
| `agu` | C | 190 | 8 / 10 / 9 / 8 / 8 / 11 | AGU/AMS-style earth science |
| `minimal` | C | 120 | 8 / 11 / 9 / 8 / 8 / 12 | slides, reports, editorial |
| `gradient` | C | 140 | 8 / 12 / 9 / 8 / 8 / 12 | outreach, data journalism |
| `cartography` | A | 183 | 8 / 11 / 9 / 7.5 / 8 / 12 | atlas and regional maps |
| `terrain` | A | 183 | 8 / 11 / 9 / 7.5 / 8 / 12 | relief, hillshade, profiles |
| `3d` | C | 160 | 8 / 11 / 9 / 8 / 8 / 12 | surfaces, volumes, point clouds |
| `comic` | B | 160 | 11 / 16 / 12 / 10 / 10 / 14 | teaching and explainers |
| `chinese-academic` | D | 140 | 10 / 12 / 11 / 9 / 9 / 13 | Chinese thesis and funding |
| `editorial` | E | 170 | 8.5 / 12 / 9 / 8 / 8 / 12 | features and annual reports |

Reading the table:

- `nature` is the tightest journal stack: 7 pt base with a 9 pt title. It is
  designed for 89 mm and will look small on a 160 mm canvas.
- `agu` widens the canvas to 190 mm but keeps 8 pt text; the extra space goes
  to panels and colorbars, not to larger type.
- `cartography` and `terrain` share the Theme A serif-fallback profile (Comic
  Sans MS preferred, Times fallback); `terrain` inherits every font key from
  `cartography` and changes only figure size and palettes.
- `comic` and `chinese-academic` intentionally exceed the 9–12 pt title range
  used for journal figures. Their sizes belong to their physical canvas and
  reading distance; copying them into an 89 mm figure would violate the
  hierarchy ratios.
- `editorial` has the strongest title-to-base ratio: 12 / 8.5 = 1.41.

Font stacks by preset group:

| Preset group | Latin stack | CJK stack | Math |
|---|---|---|---|
| `nature`, `agu`, `minimal`, `gradient`, `3d` | Comic Sans MS → Comic Sans → Arial → Helvetica → DejaVu Sans | Xiaolai → Source Han Sans SC → Noto Sans CJK SC → PingFang SC → STHeiti → Songti SC | STIX |
| `science`, `cartography`, `terrain` | Comic Sans MS → Comic Sans → Times New Roman → STIX Two Text → DejaVu Serif | Xiaolai → Source Han Serif SC → Noto Serif CJK SC → Songti SC → STSong → STHeiti | STIX |
| `comic` | Comic Sans MS → Comic Sans → DejaVu Sans | Xiaolai → Source Han Sans SC → Noto Sans CJK SC → PingFang SC → STHeiti → Songti SC | DejaVu Sans |
| `chinese-academic` | Comic Sans MS → Comic Sans → Times New Roman → STIX Two Text → DejaVu Serif | Xiaolai → Source Han Serif SC → Noto Serif CJK SC → Songti SC → STSong → STHeiti | STIX |
| `editorial` | Comic Sans MS → Comic Sans → Helvetica Neue → Helvetica → Arial → DejaVu Sans | Xiaolai → Source Han Sans SC → Noto Sans CJK SC → PingFang SC → STHeiti → Songti SC | STIX |

Every row starts with **Comic Sans MS** and **Xiaolai**: those are the fixed
primary faces, and the later entries are glyph/platform fallbacks, not
alternatives. A venue that explicitly forbids informal faces requires an
explicit user request for another primary face, recorded as a STANDARD
`DesignException` or CUSTOM tokens; changing the preset alone does not change
the fixed primary faces.

## 4. Selection examples

| Situation | Preset | Rationale |
|---|---|---|
| 2×2 comparison panels for an English journal | `nature` | 89 mm, 7 pt ticks, partial frame, CVD-safe palettes |
| Single-column spectrum or profile | `science` | serif fallback matches Times body text |
| Double-column atmospheric map with graticule | `agu` | 190 mm, boxed axes, visible grid, colorbar outline |
| Regional atlas plate with inset locator | `cartography` | Times-fallback titles, restrained boundaries, furniture layer |
| DEM with hillshade and elevation profile | `terrain` | hypsometric tints, subdued boundaries, Times-fallback titles |
| 3D isosurface on a white studio background | `3d` | no 2D frame, scalar bar at 7 pt, sans fallback labels |
| Chinese thesis figure with 中英文混排 | `chinese-academic` | 10 pt base, 1.35 leading, Xiaolai-first CJK chain |
| Workshop handout for a public audience | `comic` | 11 pt base, cream paper, informal minimal-tail profile |
| Annual-report feature with a large title | `editorial` | Comic Sans preferred, Helvetica Neue fallback, 12 pt title hierarchy |
| Data-journalism summary with gradient marks | `gradient` | 12 pt title over 140 mm canvas |

## 5. How a preset becomes rcParams

`gsvi.presets.matplotlib_rc(preset)` translates the YAML as follows. The
mapping is the contract; changing a key in the YAML changes the rendered figure
without touching the script.

| YAML key | rcParams | Behaviour |
|---|---|---|
| `font.family: serif` | `font.family = available Latin + "DejaVu Serif" + available CJK` | concrete family list enables per-glyph fallback |
| `font.family: sans-serif` | `font.family = available Latin + "DejaVu Sans" + available CJK` | concrete family list enables per-glyph fallback |
| `font.latin` + `font.cjk` | also appended to `font.serif` and `font.sans-serif`, tail `DejaVu Serif` / `DejaVu Sans` | availability is resolved at rc-build time |
| `font.base_size` | `font.size` | body size for unstyled text |
| `font.title_size` | `axes.titlesize`, `figure.titlesize` | panel and figure titles |
| `font.label_size` | `axes.labelsize` | axis titles and colorbar labels |
| `font.tick_size` | `xtick.labelsize`, `ytick.labelsize` | tick labels |
| `font.legend_size` | `legend.fontsize` | the preset's own `legend.fontsize` key wins when both exist |
| `font.panel_size` | no direct rcParam | panel letters are sized explicitly by layout code |
| `font.title_weight` | `axes.titleweight` | default `bold` in every preset |
| `font.label_weight` | `axes.labelweight` | default `normal` |
| `font.math` | `mathtext.fontset` | `stix` or `dejavusans` |
| `font.unicode_minus` (unset) | `axes.unicode_minus = True` | true minus U+2212 in tick labels |
| — | `pdf.fonttype: 42`, `ps.fonttype: 42` | TrueType embedding |
| — | `svg.fonttype: "none"`, `svg.hashsalt: "gsvi"` | editable text, deterministic ids |

Unavailable faces are filtered out when the rc is built: `font.family` keeps
the preset order but contains only faces that resolve on the rendering host,
followed by the DejaVu default. The runtime stack can therefore be shorter than
the YAML chain; `theme_font_report` reports what was dropped.

```python
from gsvi.presets import load_preset, matplotlib_rc, to_tokens

preset = load_preset("chinese-academic")
print(preset.get("font.latin"))      # ['Comic Sans MS', 'Comic Sans', 'Times New Roman', 'STIX Two Text', 'DejaVu Serif']
print(preset.get("font.base_size"))  # 10
rc = matplotlib_rc(preset)           # ready for plt.rc_context

tokens = to_tokens("chinese-academic")  # design tokens for other engines
```

## 6. Theme rules and edge cases

1. **One theme per figure.** A map with a statistical inset uses the map
   preset's typography in both panels; mixing Theme A's serif fallback with
   Theme C's sans fallback reads as two unrelated figures when a preferred face
   is missing.
2. **Comic Sans MS + Xiaolai first in every preset.** This is the 2026-12-05
   user preference: journal, thesis, map, 3D and editorial figures all share the
   same preferred pair. It is a deliberate default, not a draft setting or a
   choice reserved for informal or teaching work.
3. **Theme letters select fallback profiles.** A/D fall to Times + Source Han
   Serif, C/E to Arial/Helvetica + Source Han Sans, B to DejaVu. Use the profile
   whose fallback matches the venue, so a host missing Comic Sans still renders
   the intended family; `font-check` must record any fallback that resolved.
4. **A venue that explicitly forbids informal faces is the only reason to
   switch back.** Change the preset/theme through the contribution process,
   record the reason in the sidecar, and never argue the preference per string.
   `comic` remains the profile with no Arial or Times fallback, so it is a poor
   match for venues that expect a neutral fallback even though its preferred
   face is now universal.
5. **Do not cherry-pick keys across themes.** Taking `nature` sizes with
   `science` faces, or vice versa, breaks the preset contract. Choose a preset
   or add a new one through the preset contribution process.
6. **Panel letters follow the figure convention, not the theme.** Lowercase
   `a, b, c` for Nature-like figures; uppercase `A, B, C` for traditional
   journals. One convention per figure, at 10–12 pt bold for journal widths.
7. **Poster scaling is proportional.** If a teaching poster is enlarged, scale
   every type element by the same factor (typically 1.5–2.5×) and re-check the
   6 pt floor at final size. Do not enlarge only the title.

## 7. Platform expectations

Fonts are environment state, not repository state. The table is an expectation
to verify, not a guarantee.

| Platform | Likely Latin resolution | Likely CJK resolution | Action |
|---|---|---|---|
| macOS (this repository's reference) | Comic Sans MS, Helvetica Neue, Times New Roman, Arial and Helvetica usually present; Xiaolai is a user font under `~/Library/Fonts` | Xiaolai (user font), PingFang SC, Songti SC, STHeiti, STSong usually present; Source Han/Noto may be absent | `font-check` per preset; install Xiaolai and Source Han/Noto for cross-platform parity |
| Windows | Comic Sans MS, Times New Roman and Arial usually present; Xiaolai absent unless the user installs it | Xiaolai must be installed; Source Han/Noto only if installed; Songti SC/STHeiti/PingFang absent | install Xiaolai (user font) and Source Han or Noto CJK before Chinese figures |
| Linux / CI | Comic Sans MS and Xiaolai often absent; the chain falls to the theme fallback (Arial/Times/STIX/DejaVu) | Xiaolai and Source Han/Noto must be installed | pin the exact fonts in the CI image and record resolved names |

STIX and DejaVu ship with Matplotlib, so math and the final Latin fallback
survive on a bare Python environment. CJK does not: `DejaVu Sans` has no CJK
glyphs, so a Linux job without Xiaolai/Source Han/Noto will render tofu boxes
even though `font-check` reports a resolved Latin face. Xiaolai supplies both
CJK and U+207B; Comic Sans MS supplies neither of those, so resolve and verify
the preferred pair together rather than one script at a time.

## 8. Verification recipe

Use the font audit before the first render and again whenever the environment
changes (new machine, container image, R/Kaleido export host).

```python
from gsvi.fonts import render_font_preview, theme_font_report

report = theme_font_report("chinese-academic")
for key in ("resolved_latin", "missing_latin", "resolved_cjk", "missing_cjk"):
    print(key, report[key])
print("coverage", report["cjk_glyph_coverage"])

render_font_preview("out/fonts_chinese-academic.png", preset="chinese-academic")
```

The same evidence from the CLI:

```bash
.venv/bin/python -m gsvi font-check --preset chinese-academic --preview out/fonts.png
```

Interpretation:

| Field | Meaning | Action |
|---|---|---|
| `resolved_latin` | first available Latin face in the preset chain | `None` means no requested face exists; the rc falls back to DejaVu |
| `missing_latin` | faces skipped before the resolved one | record the substitution; compare text width and weight against the preview |
| `resolved_cjk` | first available CJK face | `None` blocks Chinese text; install or change the environment |
| `missing_cjk` | CJK faces skipped | if the resolved face is `STHeiti` for a serif preset, expect a serif/sans mismatch |
| `cjk_glyph_coverage` | `{"ok": bool, "missing": [...]}` for the probe `地理科学可视化` | `ok: false` blocks the figure; add a face with broader coverage |
| preview rows | Latin, Units, Math, CJK, Mixed, Caption | inspect all six, not only the CJK row |

The preview is a rendered specimen, not a report: open the image. A font can
resolve and still produce a visually wrong mix (for example, a serif Latin face
with a sans CJK face).

## 9. Adapting a theme or preset

When an existing preset is close but not exact:

1. Prefer a different existing preset over a local override. The eleven
   presets cover journal, thesis, map, 3D, teaching, editorial and outreach
   cases.
2. If the venue mandates a face that no preset carries, follow
   `CONTRIBUTING.md` §6: copy a YAML, set a unique id equal to the filename,
   use `extends`, override only the font keys that change, and validate with
   `.venv/bin/python -m gsvi preset --name <id> --format rc`.
3. Render at least one example with the new preset and record the reason in
   the `.meta.json` sidecar. A font change without a rendered specimen is
   unverified.
4. Never patch individual strings with `fontfamily=...` inside a figure
   script. A one-off family is invisible to the QA sidecar and breaks theme
   consistency across panels.

The text of a journal's current author guidelines always outranks a preset
name. `nature`, `science`, `agu` and the other journal-named presets are visual
references, not official submission specifications.

