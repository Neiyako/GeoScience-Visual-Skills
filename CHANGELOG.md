# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-05

First public release of the cute-style scientific visualization skills toolkit.
The default look is warm and playful, but the numbers, colour checks and
export gates stay strict; every figure in the README is generated from the code
in this repository.

### Added

- Cute-by-default visual language: Comic Sans MS + Xiaolai in every preset,
  plus the `comic` preset (cream paper `#fffaf0`, 2 pt strokes, dotted grid and
  the `gsvi-pastel` palette) for teaching, outreach and informal reports.
- Nine Claude Code skills: `visual-director`, `color-intelligence`,
  `typography`, `statistical-charts`, `scientific-cartography`,
  `terrain-relief`, `multidimensional-visualization`, `scientific-layout`
  and `rendering-qa`. Each has a `SKILL.md` and a one-level `references/`
  directory.
- Twelve executable design presets (`nature`, `science`, `agu`, `minimal`,
  `gradient`, `cartography`, `terrain`, `3d`, `comic`, `chinese-academic`,
  `editorial`, `journal-reference`) with `extends` deep merging and export
  adapters for Matplotlib rcParams, Plotly templates, ggplot2 themes, CSS
  variables and JSON tokens.
- Thirty-three semantic palettes with provenance in `palettes/catalog.yaml`,
  classified as sequential, diverging, qualitative, cyclic, terrain or
  density; previews under `palettes/preview/`.
- A 40-engine descriptive registry with capability, licence and installation
  metadata. `gsvi engines` probes availability at runtime and reports missing
  engines honestly.
- Twenty-eight deterministic synthetic examples across statistical,
  cartographic, terrain, multidimensional, excellent-panel and
  bad-practice suites, plus five starter templates (`statistical`,
  `geographic`, `terrain`, `2.5d`, `3d`) with committed outputs and QA
  sidecars.
- Nine real-data examples under `examples/real/`: East China temperature map,
  four-panel climate structure, GISTEMP global anomalies, Mauna Loa CO₂,
  2.5D terrain, hillshade/slope/aspect, PyVista 3D surface, and East China /
  global gradient-statistics panels. The cache is produced by
  `scripts/fetch_real_data.py`; provenance and licences live in
  `data/real/SOURCES.json`.
- Structural QA with five verdicts: `PASS`, `CONDITIONAL_PASS`, `FAIL`,
  `INSUFFICIENT_EVIDENCE` and `NOT_RUN`, covering text overflow, minimum font
  size, DPI, font embedding, export dimensions and image structure.
- PyVista offscreen rendering for 3D DEM, isosurface, volume and animation
  outputs. `save_pyvista` checks declared text sizes (< 4.5 pt fails, < 6 pt
  warns) and raster ink margins (0.5 / 1.5 mm).
- Full local gate `tests/run_all.sh`: pytest, every synthetic example, all five
  templates, QA sidecars, physical export-size checks and dHash + SSIM
  regression against `baselines/`.
- GitHub Actions CI: pytest runs on Ubuntu and macOS with Python 3.12; the
  Linux job installs Noto CJK fonts. The full local gate, including dHash +
  SSIM regression, stays local because its baselines depend on locally
  installed fonts.
- README real-data gallery with nine web-sized figures in `docs/images/`,
  generated from committed example outputs.
- MIT licence.

### Changed

- Metadata sidecars now store repository-relative script paths instead of
  machine-specific absolute paths.
- `README.md` and `SKILLS_INSTALL.md` use clone-and-cd instructions rather than
  a local absolute path.

### Fixed

- Visual-review fixes across the example suite: label placement, inset and
  info-box overlap, whitespace, palette monotonicity and 3D axis ticks.
- PyVista exports record `figure_mm` and `files_mm` in `.meta.json`, so 3D PNGs
  participate in the export-size gate like Matplotlib output.

### Removed

- Internal research artefacts (LaTeX build products, unpublished plates and a
  venue-specific preset) are not part of the public repository.

### Verification

- `pytest`: 138 passed.
- Full gate: 35 QA sidecars (34 `PASS`, 1 `CONDITIONAL_PASS`), 62 exported
  files within 1 mm of their declared canvas, 29 example and 5 template
  regression images `PASS`.

[0.1.0]: https://github.com/Neiyako/GeoScience-Visual-Skills/releases/tag/v0.1.0
