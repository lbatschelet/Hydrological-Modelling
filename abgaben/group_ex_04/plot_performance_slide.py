"""
One presentation-ready Performance panel: Cover skill table + structure compare.
"""

from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.table import Table

from paths import ensure_import_paths

ensure_import_paths()

from config import FIGURES_DIR  # noqa: E402
from paths import HERE  # noqa: E402
from plot_style import apply_style  # noqa: E402

CAL_DIR = HERE / "calibration"
VARIANTS = ("lumped", "cover", "bands")
LABELS = {"lumped": "Lumped", "cover": "Cover HRUs", "bands": "Cover × bands"}


def _scores() -> dict[str, dict]:
    out = {}
    for name in VARIANTS:
        out[name] = json.loads((CAL_DIR / f"best_{name}.json").read_text())["scores"]
    return out


def main() -> None:
    apply_style()
    scores = _scores()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    # 16:9 slide panel
    fig, (ax_tab, ax_bar) = plt.subplots(
        1, 2, figsize=(12.8, 5.4), gridspec_kw={"width_ratios": [1.05, 1.35]}
    )

    # --- left: Cover HRUs Cal / Val ---
    ax_tab.set_axis_off()
    ax_tab.set_title("Cover HRUs (preferred model)", loc="left", fontweight="bold", pad=8)
    cover = scores["cover"]
    cell = [
        ["", "NSE", "Nash-Log", "Bias"],
        [
            "Calibration",
            f"{cover['cal']['nse']:.3f}",
            f"{cover['cal']['nash_log']:.3f}",
            f"{cover['cal']['bias']:+.1%}",
        ],
        [
            "Validation",
            f"{cover['val']['nse']:.3f}",
            f"{cover['val']['nash_log']:.3f}",
            f"{cover['val']['bias']:+.1%}",
        ],
    ]
    table = ax_tab.table(
        cellText=cell,
        cellLoc="center",
        colWidths=[0.28, 0.2, 0.26, 0.22],
        bbox=[0.02, 0.35, 0.96, 0.45],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(12)
    for (r, c), cell_obj in table.get_celld().items():
        cell_obj.set_edgecolor("0.75")
        cell_obj.set_linewidth(0.8)
        if r == 0:
            cell_obj.set_facecolor("#E8EEF4")
            cell_obj.get_text().set_fontweight("bold")
        elif r == 2:
            cell_obj.set_facecolor("#F7F7F7")
        else:
            cell_obj.set_facecolor("white")
        if c == 0 and r > 0:
            cell_obj.get_text().set_ha("left")
            cell_obj.PAD = 0.04

    ax_tab.text(
        0.02,
        0.22,
        "Cal ~ Val: stable split-sample fit\n"
        "Warm-up 1981–82 · Cal 1983–2009 · Val 2010–2020\n"
        "Objective: 0.5 NSE + 0.5 Nash-Log − 0.15 |bias|",
        transform=ax_tab.transAxes,
        ha="left",
        va="top",
        fontsize=10,
        color="0.25",
        linespacing=1.45,
    )

    # --- right: structure comparison on validation ---
    x = np.arange(len(VARIANTS))
    width = 0.36
    nse = [scores[v]["val"]["nse"] for v in VARIANTS]
    nlog = [scores[v]["val"]["nash_log"] for v in VARIANTS]
    ax_bar.bar(x - width / 2, nse, width, label="NSE", color="#4C78A8")
    ax_bar.bar(x + width / 2, nlog, width, label="Nash-Log", color="#F58518")
    ax_bar.set_xticks(x)
    ax_bar.set_xticklabels([LABELS[v] for v in VARIANTS])
    ax_bar.set_ylabel("Validation skill [-]")
    ax_bar.set_ylim(0.55, 0.85)
    ax_bar.set_title("Structure comparison (validation)", loc="left", fontweight="bold", pad=8)
    ax_bar.legend(frameon=False, loc="upper left")
    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    for i, v in enumerate(VARIANTS):
        ax_bar.text(i - width / 2, nse[i] + 0.008, f"{nse[i]:.2f}", ha="center", va="bottom", fontsize=9)
        ax_bar.text(i + width / 2, nlog[i] + 0.008, f"{nlog[i]:.2f}", ha="center", va="bottom", fontsize=9)

    fig.text(
        0.04,
        0.04,
        "ET on validation ≈ 95% of CAMELS et_sim · water balance residual ≈ 0. "
        "Cover beats lumped; bands ≈ NSE, best low flows.",
        fontsize=10,
        color="0.3",
    )
    fig.subplots_adjust(left=0.04, right=0.98, bottom=0.14, top=0.88, wspace=0.28)

    out = FIGURES_DIR / "performance_slide.png"
    fig.savefig(out, dpi=200, bbox_inches="tight", pad_inches=0.25, facecolor="white")
    plt.close(fig)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
