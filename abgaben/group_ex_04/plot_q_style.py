"""Shared hydrograph helpers: discharge lines + inverted precipitation on top."""

from __future__ import annotations

import pandas as pd
from matplotlib.axes import Axes


P_COLOR = "#08519C"


def add_inverted_precip(ax_q: Axes, dates: pd.Series, precip: pd.Series) -> Axes:
    """
    Classic hydrograph: precip bars hanging from the top (inverted twin axis).
    """
    ax_p = ax_q.twinx()
    ax_p.bar(
        dates,
        precip,
        width=1.0,
        color=P_COLOR,
        alpha=0.55,
        align="center",
        label="P",
        zorder=1,
    )
    ax_p.set_ylabel("P [mm/d]")
    p_max = max(float(precip.max()), 1.0)
    # Invert: large P at top; leave headroom so bars don't dominate the Q scale visually.
    ax_p.set_ylim(p_max * 2.4, 0.0)
    ax_q.set_zorder(ax_p.get_zorder() + 1)
    ax_q.patch.set_visible(False)
    return ax_p


def merge_legends(ax_q: Axes, ax_p: Axes, *, loc: str = "upper left") -> None:
    h1, l1 = ax_q.get_legend_handles_labels()
    h2, l2 = ax_p.get_legend_handles_labels()
    ax_q.legend(h1 + h2, l1 + l2, loc=loc, frameon=True, facecolor="white", framealpha=1)
