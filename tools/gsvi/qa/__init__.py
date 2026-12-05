"""Rendering QA package.

The package now exposes two independent systems: scientific QA (data,
statistics and geoscience) and visual QA (render structure, hierarchy,
contrast, layout and journal fit). ``aggregate_split`` keeps them separate
while preserving the historical combined report.
"""
from .figure import inspect_figure
from .image import inspect_image
from .pdf import inspect_pdf
from .report import (
    Check,
    aggregate,
    aggregate_split,
    check,
    filter_category,
    merge,
    to_markdown,
    write_report,
)
from .scientific import (
    audit_statistics,
    inspect_alignment,
    inspect_array,
    inspect_dataframe,
    inspect_geo,
    inspect_grid_alignment,
    inspect_raster,
)
from .visual import (
    inspect_figure_visual,
    inspect_image_visual,
    inspect_journal_conformance,
    inspect_visual,
)

__all__ = [
    "Check",
    "aggregate",
    "aggregate_split",
    "audit_statistics",
    "check",
    "filter_category",
    "inspect_alignment",
    "inspect_array",
    "inspect_dataframe",
    "inspect_figure",
    "inspect_figure_visual",
    "inspect_geo",
    "inspect_grid_alignment",
    "inspect_image",
    "inspect_image_visual",
    "inspect_journal_conformance",
    "inspect_pdf",
    "inspect_raster",
    "inspect_visual",
    "merge",
    "to_markdown",
    "write_report",
]
