# Statistical charts

Cross-disciplinary chart grammar. Nothing here assumes geoscience: the same
scripts apply to biology, medicine, engineering, psychology, economics or any
field that compares groups, fits models or shows uncertainty. Maps and CRS
belong to `../cartography/`.

All data come from deterministic `gsvi.data` generators; no downloads.

| Script | Chart | Question it answers | Generator |
|---|---|---|---|
| `01_gradient_bar.py` | Grouped bars with within-bar value gradients | Which treatment group differs, and by how much? | `experiment_groups(seed=101)` |
| `02_gradient_line.py` | Daily series + 7-day mean + 95% band | What is the trend under noisy observations? | `sensor_series(seed=103)` |
| `03_gradient_scatter.py` | Dose–response scatter with fitted curve and residual locus | Is the response monotonic, and where does the fit fail? | `dose_response(seed=113)` |
| `04_gradient_violin.py` | Violins + box + points | How do distributions differ beyond their means? | `experiment_groups(seed=101)` |
| `05_gradient_correlation.py` | Correlation matrix with diverging scale | Which features co-vary, and how strongly? | `multivariate_sample(seed=107)` |
| `06_uncertainty_forecast.py` | Forecast fan with graded uncertainty | What is the plausible range, not just the point path? | `sensor_series(seed=103)` |
| `07_taylor_diagram.py` | Taylor diagram | Which model best matches observed variability and correlation? | `model_ensemble(seed=109)` |
| `08_hovmoller.py` | Space–time Hovmöller | How does a signal propagate through space and time? | `time_space_field(seed=19)` |
| `09_journal_palette_panel.py` | Four-palette 2×2 panel | How do the four reference palettes behave on real chart types? | `experiment_groups`, `multivariate_sample` |

## Design rules exercised

- Gradients encode a real value or mark identity; they are not decoration.
- Diverging scales are centred on zero; qualitative palettes are never
  interpolated.
- Uncertainty is drawn as a bounded band, not a fuzzy glow.
- Every axis carries units; every colorbar names its quantity.
- Font floor 6.5 pt at final print size.

## Run

```bash
.venv/bin/python examples/statistical/01_gradient_bar.py
bash tests/run_all.sh          # all suites + QA gate
```

Outputs land in `output/` as PNG + PDF with `.meta.json` and `.qa.json`.
