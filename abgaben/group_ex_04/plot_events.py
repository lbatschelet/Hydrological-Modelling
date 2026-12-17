"""
Exercise 4 — better / bad event windows: observed vs calibrated cover and bands.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from paths import ensure_import_paths

ensure_import_paths()

from config import FIGURES_DIR, GAUGE, WARM_START  # noqa: E402
from data import load_forcing, load_gauge_names, load_spatial, slice_dates  # noqa: E402
from load import find_data_root  # noqa: E402
from paths import HERE  # noqa: E402
from plot_q_style import add_inverted_precip, merge_legends  # noqa: E402
from plot_style import (  # noqa: E402
    OUTFLOW_COLOR,
    STORAGE_COLOR,
    apply_style,
    figure_note,
    set_title,
)
from run_model import (  # noqa: E402
    BANDS_PARAMS_PATH,
    COVER_PARAMS_PATH,
    discharge_series,
    load_hru_params,
    load_snow_params,
)

BETTER = ("2010-07-09", "2010-08-02", "better")
BAD = ("2020-01-28", "2020-02-12", "bad")
BANDS_COLOR = "#54A24B"


def plot_window(
    period: pd.DataFrame,
    *,
    title: str,
    subtitle: str,
    note: str,
    out: Path,
) -> None:
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.plot(period["date"], period["Q"], color=OUTFLOW_COLOR, lw=1.5, label="Observed Q")
    ax.plot(
        period["date"],
        period["Q_cover"],
        color=STORAGE_COLOR,
        lw=1.8,
        label="Cover HRUs",
    )
    ax.plot(
        period["date"],
        period["Q_bands"],
        color=BANDS_COLOR,
        lw=1.6,
        ls="--",
        label="Cover × bands",
    )
    ax.set_ylabel("Discharge [mm/d]")
    q_max = max(
        float(period["Q"].max()),
        float(period["Q_cover"].max()),
        float(period["Q_bands"].max()),
        1.0,
    )
    ax.set_ylim(0, q_max * 1.15)
    ax.grid(True, axis="y", alpha=0.35)
    ax_p = add_inverted_precip(ax, period["date"], period["P"])
    set_title(ax, title, subtitle=subtitle)
    merge_legends(ax, ax_p, loc="upper right")
    fig.autofmt_xdate(rotation=30, ha="right")
    figure_note(fig, note)
    fig.subplots_adjust(left=0.08, right=0.90, bottom=0.18, top=0.82)
    fig.savefig(out, bbox_inches=None, pad_inches=0.3)
    plt.close(fig)
    print(f"Saved: {out}")


def main() -> None:
    apply_style()
    snow_c = load_snow_params(COVER_PARAMS_PATH)
    snow_b = load_snow_params(BANDS_PARAMS_PATH)
    hru_c = load_hru_params(COVER_PARAMS_PATH)
    hru_b = load_hru_params(BANDS_PARAMS_PATH)

    root = find_data_root(HERE)
    river, gauge_name = load_gauge_names(root, GAUGE)
    weights, bands, z_ref = load_spatial(root, GAUGE)
    camels = load_forcing(root, GAUGE)

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    note = (
        f"CAMELS-CH {GAUGE}, {river}, {gauge_name}. "
        f"Cover: mf={snow_c['mf']:.2f}, TT={snow_c['tt']:.2f} °C, "
        f"k_ros={snow_c['k_ros']:.3f}, et_scale={snow_c['et_scale']:.2f}. "
        f"Bands: mf={snow_b['mf']:.2f}, TT={snow_b['tt']:.2f} °C, "
        f"k_ros={snow_b['k_ros']:.3f}, et_scale={snow_b['et_scale']:.2f}."
    )
    titles = {
        "better": "Better window",
        "bad": "Difficult window — rain-on-snow underestimation",
    }
    subtitles = {
        "better": "2010-07-09 to 2010-08-02. Thur at Jonschwil-Mühlau.",
        "bad": (
            "2020-01-28 to 2020-02-12. Thur at Jonschwil-Mühlau. "
            "Rain-on-snow (MeteoSwiss)."
        ),
    }

    for start, end, tag in (BETTER, BAD):
        full = slice_dates(camels, WARM_START, end)
        full["Q_cover"] = discharge_series(
            full,
            weights=weights,
            mf=snow_c["mf"],
            tt=snow_c["tt"],
            k_ros=snow_c["k_ros"],
            et_scale=snow_c["et_scale"],
            hru_params=hru_c,
        )
        full["Q_bands"] = discharge_series(
            full,
            weights=weights,
            mf=snow_b["mf"],
            tt=snow_b["tt"],
            k_ros=snow_b["k_ros"],
            et_scale=snow_b["et_scale"],
            bands=bands,
            z_ref=z_ref,
            hru_params=hru_b,
        )
        period = slice_dates(full, start, end)
        plot_window(
            period,
            title=titles[tag],
            subtitle=subtitles[tag],
            note=note,
            out=FIGURES_DIR / f"event_{tag}_{start}_{end}.png",
        )


if __name__ == "__main__":
    main()
