"""Compliant figure: DesignSession renders, audits and delivers a PASS.

The figure uses only token palette roles, the preset's fixed fonts, and the
session's physical size. The design report is separate from scientific/visual QA.
"""
from __future__ import annotations

from pathlib import Path

from gsvi.data import sensor_series
from gsvi.design import DesignSession

OUT = Path(__file__).resolve().parent / "output"


def main() -> None:
    frame = sensor_series()
    with DesignSession("nature", level="strict") as session:
        fig, ax = session.subplots()
        for index, (name, group) in enumerate(frame.groupby("sensor")):
            ax.plot(group["time"], group["value"], linewidth=0.9,
                    color=session.tokens.categorical_colors[index], label=name)
        ax.set_xlabel("Date")
        ax.set_ylabel("Temperature (°C)")
        ax.set_title("Synthetic sensor series")
        ax.legend(frameon=False)
        result = session.save(
            fig, OUT / "01_compliant", formats=("png", "pdf", "svg"),
            meta={"title": "Synthetic sensor series",
                  "data": {"synthetic": True, "generator": "sensor_series",
                           "seed": 103}})
    print("design verdict:", result["design_qa"]["verdict"])
    print("design accepted:", result["design_enforcement"]["accepted"])
    print("files:", ", ".join(result["files"]))


if __name__ == "__main__":
    main()
