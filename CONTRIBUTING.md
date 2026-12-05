# Contributing to GeoScience Visual Intelligence

## 1. Project layout

```
skills/<name>/SKILL.md          Claude Code skill (frontmatter + workflow)
skills/<name>/references/*.md   progressive-disclosure detail
design-presets/*.yaml           executable design tokens
palettes/catalog.yaml           palette registry + provenance
tools/gsvi/                     Python library + CLI
tools/<tool>/                   thin CLI wrappers
examples/<category>/            runnable examples + outputs + QA sidecars
tests/                          unit, format and smoke tests
data/                            synthetic data policy; no downloads
```

## 2. Skill format (Claude Code Skills)

Each skill is a directory containing `SKILL.md` with YAML frontmatter:

```yaml
---
name: statistical-charts
description: One or two sentences: what it does and when to use it. Include concrete trigger terms (chart, distribution, uncertainty, 跨学科). Max 1024 characters.
---
```

Rules:

- `name` matches the directory, lowercase letters/numbers/hyphens, ≤ 64 chars.
- `description` is specific and trigger-rich; no marketing prose.
- `SKILL.md` should stay under ~500 lines. Move detail to `references/`.
- References are one level deep (`references/foo.md`), never nested further.
- No `TODO`, `TBD`, placeholder sections, or invented APIs.
- Every command quoted in a skill must exist in this repository; verify it.
- Prefer decision tables and thresholds over vague advice.

Required body sections:

1. **When to use** — triggers and non-triggers.
2. **Workflow** — ordered, executable steps.
3. **Decision rules** — tables/conditions, with the reason.
4. **Engine and tooling** — which library for which job.
5. **Quality gates** — what must be checked, with commands.
6. **References** — links to the files in `references/`.

## 3. Statistical vs geographic separation

- `statistical-charts` is **domain-neutral**. Its rules must apply to biology,
  medicine, engineering, social science and geoscience equally. It must not
  assume latitude, longitude, CRS or map layers.
- `scientific-cartography`, `terrain-relief` and the geographic parts of
  `multidimensional-visualization` own CRS, projections, boundaries, scale bars
  and map furniture.
- Cross-cutting skills (`color-intelligence`, `typography`,
  `scientific-layout`, `rendering-qa`) are shared by both lines.
- `visual-director` decides which line a request belongs to and can combine
  them for a composite figure (map + statistics).

## 4. Data policy

- All bundled examples use deterministic synthetic data from `gsvi.data`.
- No example may download data or call a network API.
- The synthetic island is fictional; every map must carry that note.
- Real project data goes under `data/real/` and is loaded with
  `gsvi.realdata`; record source, version, licence and CRS in the sidecar.

## 5. Adding a palette

1. Add an entry to `palettes/catalog.yaml` with `id`, `kind`, `source` and
   either `colors` or `provider`.
2. Run `.venv/bin/python -m gsvi palette-analyze --id <id> --json`.
3. Fix real issues; do not tune thresholds to make a palette pass.
4. Regenerate previews: `.venv/bin/python -m gsvi palette-preview --out palettes/preview`.
5. Reference the palette by id in a preset or skill; never paste hex lists into
   prose when the catalog already owns them.

## 6. Adding a preset

1. Copy an existing YAML and set a unique `id` matching the filename.
2. Use `extends: nature` for small deviations; override only what changes.
3. Every palette id must exist in the catalog.
4. Run `.venv/bin/python -m gsvi preset --name <id> --format rc --out /tmp/<id>.json`
   and render at least one example with it.
5. Document use/avoid cases in `DESIGN_SYSTEM.md`.

## 7. Adding an example

- Place under `examples/<category>/`, with a module docstring stating title,
  engine, preset, data, output and run command.
- Use `gsvi.data` synthetic generators; no network.
- Save with `gsvi.render.save_figure(...)`, which writes `.meta.json` and
  `.qa.json` sidecars.
- Aim for `PASS`; `CONDITIONAL_PASS` must have a written reason. `FAIL` blocks
  the example.
- Add a row to the category `README.md` with the design rationale and caveats.

## 8. Testing

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m gsvi env
.venv/bin/python -m gsvi palette-analyze --all --json
.venv/bin/python -m gsvi qa path/to/figure.png --json
bash tests/run_all.sh
```

`tests/run_all.sh` runs the format gate, unit tests and the example smoke test.
A skill is not "done" until its commands run and its examples render.

## 9. Visual review protocol

- Open the PNG, not just the code.
- Check at final print size (zoom to 100% at the intended mm width).
- Check greyscale and deuteranopia.
- Check panel labels, units, colorbar labels and truncated axes.
- Compare against a baseline with `gsvi regression` when changing a template.
- Never report a figure as publication-ready from code inspection alone.

## 10. Copyright

- Do not copy figures from journals or galleries into the repository.
- Link to the original source and, if useful, create an **original
  re-implementation** labelled "re-implementation, not the original".
- Palette licences are recorded in the catalogue; external palettes are loaded
  from their maintained packages where possible.
