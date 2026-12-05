"""Shared pytest fixtures and import path for the gsvi package."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture()
def rgb_image(tmp_path):
    import numpy as np
    from PIL import Image

    rng = np.random.default_rng(7)
    array = rng.integers(40, 220, size=(800, 1200, 3), dtype=np.uint8)
    path = tmp_path / "image.png"
    Image.fromarray(array).save(path, dpi=(300, 300))
    return path


@pytest.fixture()
def white_image(tmp_path):
    from PIL import Image

    path = tmp_path / "white.png"
    Image.new("RGB", (1200, 800), "white").save(path, dpi=(300, 300))
    return path


@pytest.fixture()
def sample_pdf(tmp_path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    path = tmp_path / "sample.pdf"
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    ax.plot([0, 1, 2], [0, 2, 1])
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Signal (a.u.)")
    with PdfPages(path) as pdf:
        pdf.savefig(fig)
    plt.close(fig)
    return path
