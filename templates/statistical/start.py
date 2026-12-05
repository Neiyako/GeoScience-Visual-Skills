"""Starter: a domain-neutral statistical chart with synthetic data.

Run: .venv/bin/python templates/statistical/start.py
Output: templates/statistical/output/start.{png,pdf} + sidecars
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from gsvi.data import experiment_groups
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure

OUT = Path(__file__).resolve().parent / "output" / "start"


def main() -> None:
    df = experiment_groups(n_per=40)
    groups = list(df["group"].unique())
    means = [df.loc[df["group"] == g, "response"].mean() for g in groups]
    sems = [df.loc[df["group"] == g, "response"].sem() for g in groups]

    with plt.rc_context(matplotlib_rc("nature")):
        fig, ax = plt.subplots()
        ax.bar(groups, means, yerr=np.array(sems) * 1.96, capsize=2.5,
               color=["#E69F00", "#56B4E9", "#009E73"], edgecolor="none")
        ax.set_ylabel("Response (a.u.)")
        ax.set_xlabel("Group")
        ax.set_title("Starter statistical figure")
        save_figure(fig, OUT, preset="nature", formats=("png", "pdf"),
                    meta={"title": "Starter statistical figure",
                          "data": {"generator": "experiment_groups", "synthetic": True}})


if __name__ == "__main__":
    main()
