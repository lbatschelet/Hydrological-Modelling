"""
Hydrological-year hydrographs: observed Q vs final cover-HRU model.
Hydro year = 1 Oct → 30 Sep (labelled e.g. 2019/20).
"""

from __future__ import annotations

import argparse

import matplotlib.pyplot as plt
import pandas as pd

from paths import ensure_import_paths

ensure_import_paths()

from config import FIGURES_DIR, GAUGE, VAL_END, WARM_START  # noqa: E402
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
from run_model import COVER_PARAMS_PATH, discharge_series, load_hru_params, load_snow_params  # noqa: E402

# Default: a few validation hydro years (end year = Sep year).
DEFAULT_HYDRO_ENDS = (2011, 2015, 2018, 2020)


def hydro_window(end_year: int) -> tuple[str, str, str]:
    """Return (start, end, label) for hydro year ending in Sep of end_year."""
    start = f"{end_year - 1}-10-01"
    end = f"{end_year}-09-30"
    label = f"{end_year - 1}/{str(end_year)[2:]}"
    return start, end, label


def plot_hydro_year(
    period: pd.DataFrame,
    *,
    label: str,
    river: str,
    gauge_name: str,
    note: str,
    out,
) -> None:
    fig, ax = plt.subplots(figsize=(11, 5.0))
    ax.plot(period["date"], period["Q"], color=OUTFLOW_COLOR, lw=1.3, label="Observed Q")
    ax.plot(
        period["date"],
        period["Q_mod"],
        color=STORAGE_COLOR,
        lw=1.4,
        label="Cover HRUs (final)",
    )
    ax.set_ylabel("Discharge [mm/d]")
    q_max = max(float(period["Q"].max()), float(period["Q_mod"].max()), 1.0)
    ax.set_ylim(0, q_max * 1.15)
    ax.grid(True, axis="y", alpha=0.35)
    ax_p = add_inverted_precip(ax, period["date"], period["P"])
    set_title(
        ax,
        f"Hydrological year {label}",
        subtitle=f"{river} at {gauge_name}. 1 Oct – 30 Sep.",
    )
    merge_legends(ax, ax_p, loc="upper right")
    fig.autofmt_xdate(rotation=30, ha="right")
    figure_note(fig, note)
    fig.subplots_adjust(left=0.08, right=0.92, bottom=0.18, top=0.80)
    fig.savefig(out, bbox_inches=None, pad_inches=0.3)
    plt.close(fig)
    print(f"Saved: {out}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--hydro-end",
        nargs="*",
        type=int,
        default=list(DEFAULT_HYDRO_ENDS),
        help="Sep-year ending each hydro year (default: 2011 2015 2018 2020).",
    )
    args = parser.parse_args()

    apply_style()
    snow = load_snow_params(COVER_PARAMS_PATH)
    hru = load_hru_params(COVER_PARAMS_PATH)

    root = find_data_root(HERE)
    river, gauge_name = load_gauge_names(root, GAUGE)
    weights, _, _ = load_spatial(root, GAUGE)
    camels = load_forcing(root, GAUGE)

    last_end = max(args.hydro_end)
    sim_end = max(VAL_END, f"{last_end}-09-30")
    full = slice_dates(camels, WARM_START, sim_end)
    full["Q_mod"] = discharge_series(
        full,
        weights=weights,
        mf=snow["mf"],
        tt=snow["tt"],
        k_ros=snow["k_ros"],
        et_scale=snow["et_scale"],
        hru_params=hru,
    )

    out_dir = FIGURES_DIR / "years"
    out_dir.mkdir(parents=True, exist_ok=True)
    note = (
        f"CAMELS-CH {GAUGE}. Final cover-HRU model: "
        f"mf={snow['mf']:.2f}, TT={snow['tt']:.2f} °C, "
        f"k_ros={snow['k_ros']:.3f}, et_scale={snow['et_scale']:.2f}."
    )

    for end_year in args.hydro_end:
        start, end, label = hydro_window(end_year)
        period = slice_dates(full, start, end)
        if period.empty:
            print(f"Skip {label}: no data")
            continue
        safe = label.replace("/", "-")
        plot_hydro_year(
            period,
            label=label,
            river=river,
            gauge_name=gauge_name,
            note=note,
            out=out_dir / f"hydro_year_{safe}.png",
        )


if __name__ == "__main__":
    main()
