# Tools

All commands run from the project root. The package is installed editable as
`gsvi`; the wrapper scripts are thin, copy-pasteable entry points.

```bash
python -m pip install -e .
gsvi env
gsvi palette-analyze journal-soft
gsvi palette-preview --kind qualitative --out palettes/preview/qualitative.png
gsvi font-check --preset nature --preview palettes/preview/fonts-nature.png
gsvi preset nature --format css --out build/nature.css
gsvi engines --capability gradient --language python
gsvi qa examples/statistical/output/01_gradient_bar.png
gsvi regression capture --source examples/statistical/output --baseline out/baseline-statistical
gsvi regression check --baseline out/baseline-statistical --current examples/statistical/output
```

## Package layout

| Module | Responsibility |
|---|---|
| `gsvi.colorspace` | sRGB/CIELAB, ΔE76, WCAG contrast, Machado CVD simulation |
| `gsvi.palettes` | catalogue loading, qualitative/continuous colormaps, measured verdicts |
| `gsvi.presets` | YAML presets with inheritance; Matplotlib, Plotly, ggplot2, CSS, JSON exports |
| `gsvi.fonts` | font resolution, glyph coverage, CJK fallback, specimen rendering |
| `gsvi.gradients` | gradient fills tied to values: bars, lines, areas, violins, polygons |
| `gsvi.cartography` | scale bars, north arrows, graticule labels, locator insets |
| `gsvi.terrain` | hillshade, slope/aspect, TRI/TPI, hypsometric tint, profiles |
| `gsvi.advanced` | Taylor, target and Hovmöller diagrams |
| `gsvi.data` | deterministic synthetic statistical and geographic data; no network |
| `gsvi.realdata` | optional local-file readers; never imported by examples |
| `gsvi.render` | PNG/PDF/GIF export with metadata and QA sidecars; PyVista screenshots |
| `gsvi.qa` | figure, image and PDF checks; five-state verdicts |
| `gsvi.regression` | dHash + SSIM visual regression |
| `gsvi.engines` | 40-engine registry with honest availability detection |
| `gsvi.cli` | `gsvi` command line |

## Wrapper scripts

- `tools/environment_check/check_env.py`
- `tools/font_check/check_fonts.py`
- `tools/palette_preview/preview_palettes.py`
- `tools/preset_loader/apply_preset.py`
- `tools/rendering_qa/run_qa.py`
- `tools/visual_regression/regress.py`

They are intentionally small; edit the library, not the wrappers.
