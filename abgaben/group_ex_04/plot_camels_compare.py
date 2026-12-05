"""
Compare our calibrated cover / bands fluxes to CAMELS-CH sim products (ET, Q).
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from paths import ensure_import_paths

ensure_import_paths()

from config import FIGURES_DIR, GAUGE, VAL_END, VAL_START, WARM_START  # noqa: E402
from data import (  # noqa: E402
    load_camels_benchmark,
    load_forcing,
    load_gauge_names,
    load_spatial,
    slice_dates,
)
from load import find_data_root  # noqa: E402
from paths import HERE  # noqa: E402
from plot_style import (  # noqa: E402
    OUTFLOW_COLOR,
    STORAGE_COLOR,
    apply_style,
    figure_note,
    set_title,
    style_axes,
)
from run_model import (  # noqa: E402
    BANDS_PARAMS_PATH,
    COVER_PARAMS_PATH,
    load_hru_params,
    load_snow_params,
    simulate_hru_bands,
    simulate_hru_cover,
)

BANDS_COLOR = "#54A24B"
CAMELS_COLOR = "#B279A2"
MONTHS = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]


def _run_models(full: pd.DataFrame, weights, bands, z_ref) -> pd.DataFrame:
    snow_c = load_snow_params(COVER_PARAMS_PATH)
    snow_b = load_snow_params(BANDS_PARAMS_PATH)
    hru_c = load_hru_params(COVER_PARAMS_PATH)
    hru_b = load_hru_params(BANDS_PARAMS_PATH)

    cover = simulate_hru_cover(
        full,
        weights=weights,
        mf=snow_c["mf"],
        tt=snow_c["tt"],
        k_ros=snow_c["k_ros"],
        et_scale=snow_c["et_scale"],
        hru_params=hru_c,
    )
    banded = simulate_hru_bands(
        full,
        weights=weights,
        bands=bands,
        z_ref=z_ref,
        mf=snow_b["mf"],
        tt=snow_b["tt"],
        k_ros=snow_b["k_ros"],
        et_scale=snow_b["et_scale"],
        hru_params=hru_b,
    )
    out = full[["date", "Q", "P", "PET"]].copy()
    out["Q_cover"] = cover["Q"]
    out["ET_cover"] = cover["ET"]
    out["Q_bands"] = banded["Q"]
    out["ET_bands"] = banded["ET"]
    return out


def _monthly_means(frame: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    tmp = frame.copy()
    tmp["month"] = tmp["date"].dt.month
    return tmp.groupby("month", as_index=True)[cols].mean()


def _annual_sums(frame: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    tmp = frame.copy()
    tmp["year"] = tmp["date"].dt.year
    return tmp.groupby("year", as_index=True)[cols].sum()


def plot_monthly_et(val: pd.DataFrame, note: str, out) -> None:
    cols = ["ET_cover", "ET_bands", "ET_sim", "PET"]
    monthly = _monthly_means(val, cols)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.plot(monthly.index, monthly["ET_sim"], color=CAMELS_COLOR, lw=2.0, label="CAMELS et_sim")
    ax.plot(monthly.index, monthly["ET_cover"], color=STORAGE_COLOR, lw=1.8, label="Cover HRUs")
    ax.plot(
        monthly.index,
        monthly["ET_bands"],
        color=BANDS_COLOR,
        lw=1.6,
        ls="--",
        label="Cover × bands",
    )
    ax.plot(monthly.index, monthly["PET"], color="0.55", lw=1.0, ls=":", label="CAMELS PET")
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(MONTHS)
    ax.set_ylabel("Mean ET / PET [mm/d]")
    ax.set_ylim(bottom=0)
    set_title(ax, "Monthly ET vs CAMELS", subtitle="Validation 2010–2020")
    style_axes(ax)
    figure_note(fig, note)
    fig.subplots_adjust(left=0.09, right=0.98, bottom=0.18, top=0.80)
    fig.savefig(out, bbox_inches=None, pad_inches=0.3)
    plt.close(fig)
    print(f"Saved: {out}")


def plot_annual_et(val: pd.DataFrame, note: str, out) -> None:
    cols = ["ET_cover", "ET_bands", "ET_sim"]
    annual = _annual_sums(val, cols)
    x = np.arange(len(annual))
    width = 0.27
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.bar(x - width, annual["ET_sim"], width, color=CAMELS_COLOR, label="CAMELS et_sim")
    ax.bar(x, annual["ET_cover"], width, color=STORAGE_COLOR, label="Cover HRUs")
    ax.bar(x + width, annual["ET_bands"], width, color=BANDS_COLOR, label="Cover × bands")
    ax.set_xticks(x)
    ax.set_xticklabels([str(y) for y in annual.index], rotation=45, ha="right")
    ax.set_ylabel("Annual ET [mm]")
    ax.set_ylim(bottom=0)
    set_title(ax, "Annual ET totals vs CAMELS", subtitle="Validation years")
    style_axes(ax)
    figure_note(fig, note)
    fig.subplots_adjust(left=0.09, right=0.98, bottom=0.22, top=0.80)
    fig.savefig(out, bbox_inches=None, pad_inches=0.3)
    plt.close(fig)
    print(f"Saved: {out}")


def plot_monthly_q(val: pd.DataFrame, note: str, out) -> None:
    cols = ["Q", "Q_cover", "Q_bands", "Q_sim"]
    monthly = _monthly_means(val, cols)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.plot(monthly.index, monthly["Q"], color=OUTFLOW_COLOR, lw=2.0, label="Observed Q")
    ax.plot(monthly.index, monthly["Q_sim"], color=CAMELS_COLOR, lw=1.6, label="CAMELS Q_sim")
    ax.plot(monthly.index, monthly["Q_cover"], color=STORAGE_COLOR, lw=1.8, label="Cover HRUs")
    ax.plot(
        monthly.index,
        monthly["Q_bands"],
        color=BANDS_COLOR,
        lw=1.6,
        ls="--",
        label="Cover × bands",
    )
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(MONTHS)
    ax.set_ylabel("Mean Q [mm/d]")
    ax.set_ylim(bottom=0)
    set_title(ax, "Monthly runoff regime vs CAMELS", subtitle="Validation 2010–2020")
    style_axes(ax)
    figure_note(fig, note)
    fig.subplots_adjust(left=0.09, right=0.98, bottom=0.18, top=0.80)
    fig.savefig(out, bbox_inches=None, pad_inches=0.3)
    plt.close(fig)
    print(f"Saved: {out}")


def plot_et_scatter(val: pd.DataFrame, note: str, out) -> None:
    monthly = _monthly_means(val, ["ET_cover", "ET_bands", "ET_sim"])
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.5), sharex=True, sharey=True)
    lim = float(
        max(
            monthly[["ET_cover", "ET_bands", "ET_sim"]].max().max() * 1.05,
            0.1,
        )
    )
    for ax, col, color, label in (
        (axes[0], "ET_cover", STORAGE_COLOR, "Cover HRUs"),
        (axes[1], "ET_bands", BANDS_COLOR, "Cover × bands"),
    ):
        ax.scatter(monthly["ET_sim"], monthly[col], color=color, s=55, zorder=3)
        ax.plot([0, lim], [0, lim], color="0.5", lw=0.8, ls="--")
        ratio = monthly[col].sum() / monthly["ET_sim"].sum()
        ax.set_xlabel("CAMELS et_sim [mm/d]")
        ax.set_ylabel(f"{label} ET [mm/d]")
        set_title(ax, label, subtitle=f"Monthly means · ΣET/Σet_sim = {ratio:.0%}")
        style_axes(ax)
        ax.set_xlim(0, lim)
        ax.set_ylim(0, lim)
        ax.set_aspect("equal", adjustable="box")
    figure_note(fig, note)
    fig.subplots_adjust(left=0.08, right=0.98, bottom=0.18, top=0.80, wspace=0.28)
    fig.savefig(out, bbox_inches=None, pad_inches=0.3)
    plt.close(fig)
    print(f"Saved: {out}")


def _print_ratios(val: pd.DataFrame) -> None:
    et_sim = val["ET_sim"].sum()
    q_obs = val["Q"].sum()
    print("Validation totals [mm] and ratios vs CAMELS:")
    for name, et_col, q_col in (
        ("Cover", "ET_cover", "Q_cover"),
        ("Bands", "ET_bands", "Q_bands"),
        ("CAMELS", "ET_sim", "Q_sim"),
    ):
        et = val[et_col].sum()
        q = val[q_col].sum()
        print(
            f"  {name:7s}  ET={et:.0f} ({et / et_sim:.0%} of et_sim)  "
            f"Q={q:.0f} ({q / q_obs:.0%} of Q_obs)"
        )


def main() -> None:
    apply_style()
    root = find_data_root(HERE)
    river, gauge_name = load_gauge_names(root, GAUGE)
    weights, bands, z_ref = load_spatial(root, GAUGE)
    forcing = load_forcing(root, GAUGE)
    bench = load_camels_benchmark(root, GAUGE)

    full = slice_dates(forcing, WARM_START, VAL_END)
    modelled = _run_models(full, weights, bands, z_ref)
    merged = modelled.merge(bench[["date", "Q_sim", "ET_sim"]], on="date", how="inner")
    val = slice_dates(merged, VAL_START, VAL_END)

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    note = (
        f"CAMELS-CH {GAUGE}, {river}, {gauge_name}. "
        "Our ET from calibrated cover / bands; CAMELS et_sim & Q_sim from sim_based."
    )
    plot_monthly_et(val, note, FIGURES_DIR / "et_compare_monthly_val.png")
    plot_annual_et(val, note, FIGURES_DIR / "et_compare_annual_val.png")
    plot_monthly_q(val, note, FIGURES_DIR / "q_compare_monthly_val.png")
    plot_et_scatter(val, note, FIGURES_DIR / "et_compare_scatter_monthly.png")
    _print_ratios(val)


if __name__ == "__main__":
    main()
