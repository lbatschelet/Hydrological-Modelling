"""
Bar chart of Cal/Val skill for lumped, cover, and cover×bands.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from paths import ensure_import_paths

ensure_import_paths()

from config import FIGURES_DIR  # noqa: E402
from paths import HERE  # noqa: E402
from plot_style import apply_style, figure_note, set_title, style_axes  # noqa: E402

CAL_DIR = HERE / "calibration"
VARIANTS = ("lumped", "cover", "bands")
LABELS = {
    "lumped": "Lumped",
    "cover": "Cover HRUs",
    "bands": "Cover × bands",
}
METRICS = ("nse", "nash_log", "bias")
METRIC_TITLES = {
    "nse": "NSE",
    "nash_log": r"NSE$_{\log}$",
    "bias": "Bias [-]",
}


def _load_scores() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for name in VARIANTS:
        payload = json.loads((CAL_DIR / f"best_{name}.json").read_text())
        out[name] = payload["scores"]
    return out


def main() -> None:
    apply_style()
    scores = _load_scores()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    x = np.arange(len(VARIANTS))
    width = 0.36
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.2), sharey=False)

    for ax, metric in zip(axes, METRICS):
        cal = [scores[v]["cal"][metric] for v in VARIANTS]
        val = [scores[v]["val"][metric] for v in VARIANTS]
        ax.bar(x - width / 2, cal, width, label="Calibration", color="#4C78A8")
        ax.bar(x + width / 2, val, width, label="Validation", color="#F58518")
        ax.set_xticks(x)
        ax.set_xticklabels([LABELS[v] for v in VARIANTS], rotation=15, ha="right")
        ax.set_ylabel(METRIC_TITLES[metric])
        set_title(ax, METRIC_TITLES[metric], subtitle="Split-sample skill")
        style_axes(ax)
        if metric != "bias":
            ax.set_ylim(0.55, 0.85)
        ax.axhline(0.0, color="0.5", lw=0.6) if metric == "bias" else None

    axes[0].legend(frameon=False, loc="lower right")
    figure_note(
        fig,
        "CAMELS-CH 2303. Objective on cal: 0.5 NSE + 0.5 NSE_log − 0.15 |bias|. "
        "DE + capped L-BFGS-B.",
    )
    fig.subplots_adjust(left=0.07, right=0.98, bottom=0.22, top=0.82, wspace=0.35)
    out = FIGURES_DIR / "structure_skill.png"
    fig.savefig(out, bbox_inches=None, pad_inches=0.3)
    plt.close(fig)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
