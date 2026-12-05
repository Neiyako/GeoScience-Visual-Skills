# Installing the skills

The repository is both a runnable toolkit and a skill pack. The nine skill
directories under `skills/` are self-contained: each has `SKILL.md` plus a
one-level `references/` directory. Nothing is downloaded.

## Option A — symlink into a personal skills directory

```bash
cd GeoScience-Visual-Skills
.venv/bin/python -m gsvi.cli install-skills --target ~/.claude/skills
```

This creates one symlink per skill. Edits in the repository are immediately
visible to Claude Code. Use `--copy` for a frozen copy, and `--force` to replace
an existing skill of the same name.

## Option B — project-local skills

```bash
.venv/bin/python -m gsvi.cli install-skills --target .claude/skills
```

Project-local skills travel with the repository but are loaded only when the
project is the working directory.

## Option C — manual copy

Copy the whole directory, not only `SKILL.md`; the references are part of the
skill:

```bash
cp -R skills/statistical-charts ~/.claude/skills/
```

## Verify

```bash
ls ~/.claude/skills | grep -E 'visual-director|statistical-charts|scientific-cartography'
```

In Claude Code, ask for a figure plan. The Visual Director should appear and
route to `statistical-charts` or `scientific-cartography`. If the skill does not
appear, check that the directory name matches the `name:` field in
`SKILL.md` and restart the session.

## What the nine skills cover

| Skill | Owns |
|---|---|
| `visual-director` | classification, 2D/2.5D/3D/4D choice, figure plan and handoff |
| `color-intelligence` | semantic palettes, accessibility, CVD and greyscale checks |
| `typography` | font stacks, sizes, CJK fallback, math and glyph coverage |
| `statistical-charts` | domain-neutral chart grammar, uncertainty, gradients |
| `scientific-cartography` | CRS, projections, layers, scale bars, locators |
| `terrain-relief` | DEM, hillshade, slope/aspect, hypsometric tint, profiles |
| `multidimensional-visualization` | 2.5D, 3D surfaces, isosurfaces, volumes, animation |
| `scientific-layout` | panel grids, shared scales, labels, journal widths |
| `rendering-qa` | structural QA, five-state verdicts, visual regression |

The split is deliberate: `statistical-charts` never assumes latitude or a CRS;
`scientific-cartography` never owns chart grammar. A composite plate uses both,
with `visual-director` and `scientific-layout` coordinating.
