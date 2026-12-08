"""Non-compliant figure: STRICT rejects the delivered artifact set.

The line uses Matplotlib's default blue, which is not a token colour. The live
design audit fails, auto-correction refuses to change a data colour, and the
session raises before writing any output.
"""
from __future__ import annotations

from pathlib import Path

from gsvi.data import sensor_series
from gsvi.design import DesignComplianceError, DesignSession

OUT = Path(__file__).resolve().parent / "output"


def main() -> None:
    frame = sensor_series()
    stem = OUT / "02_noncompliant"
    try:
        with DesignSession("nature", level="strict") as session:
            fig, ax = session.subplots()
            group = frame[frame["sensor"] == "Sensor 1"]
            ax.plot(group["time"], group["value"], linewidth=0.9,
                    color="#1f77b4")  # unauthorized Matplotlib default
            ax.set_xlabel("Date")
            ax.set_ylabel("Temperature (°C)")
            ax.set_title("Rejected default colour")
            session.save(fig, stem, formats=("png", "pdf", "svg"))
    except DesignComplianceError as exc:
        print("rejected as expected:", exc)
        leftovers = sorted(p.name for p in stem.parent.glob(stem.name + ".*"))
        print("delivered files:", leftovers or "none")
        if leftovers:
            raise SystemExit("STRICT rejection left delivered files")
    else:
        raise SystemExit("expected the STRICT gate to reject the default colour")


if __name__ == "__main__":
    main()
