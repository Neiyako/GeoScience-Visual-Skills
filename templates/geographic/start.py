"""Starter: a projected map of the fictional island (no downloads).

Run: .venv/bin/python templates/geographic/start.py
Output: templates/geographic/output/start.{png,pdf} + sidecars
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import cartopy.crs as ccrs

from gsvi.cartography import north_arrow, scale_bar
from gsvi.data import synthetic_geography
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

OUT = Path(__file__).resolve().parent / "output" / "start"


def main() -> None:
    geo = synthetic_geography()
    preset = load_preset("cartography")
    colors = preset.raw.get("map", {})
    projection = ccrs.AlbersEqualArea(central_longitude=5, central_latitude=45,
                                      standard_parallels=(40, 50))

    with plt.rc_context(matplotlib_rc("cartography")):
        fig, ax = plt.subplots(subplot_kw={"projection": projection})
        ax.set_facecolor(colors.get("water", "#dce8ee"))
        ax.set_extent([-0.8, 10.8, 39.2, 50.8], crs=ccrs.PlateCarree())
        ax.add_geometries([geo["land"]], crs=ccrs.PlateCarree(),
                          facecolor=colors.get("land", "#f2efe9"),
                          edgecolor=colors.get("boundary", "#8c8c8c"), linewidth=0.5)
        ax.gridlines(draw_labels=True, linewidth=0.3, color="#bdbdbd",
                     xlocs=range(0, 11), ylocs=range(40, 51))
        scale_bar(ax, preset="cartography")
        north_arrow(ax, preset="cartography")
        ax.set_title("Starter map")
        save_figure(fig, OUT, preset="cartography", formats=("png", "pdf"),
                    meta={"title": "Starter map", "projection": "Albers Equal Area",
                          "data": {"generator": "synthetic_geography", "synthetic": True}})


if __name__ == "__main__":
    main()
