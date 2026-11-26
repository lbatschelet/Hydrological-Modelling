# Exercise 4: better/bad windows for calibrated HRU × bands (+ ROS).

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).resolve().parent
EX03 = HERE.parent / "group_ex_03"
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EX03))
sys.path.insert(0, str(REPO))

from elevation import DEFAULT_LAPSE, load_bands  # noqa: E402
from hru_model import DEFAULT_HRU_PARAMS, simulate_cover_elevation  # noqa: E402
from landcover import load_hru_weights  # noqa: E402
from load import find_data_root, load_camels, load_gauge  # noqa: E402
from plot_style import (  # noqa: E402
    OUTFLOW_COLOR,
    STORAGE_COLOR,
    apply_style,
    figure_note,
    set_title,
    style_axes,
)

FIGURES = HERE / "figures"
GAUGE = 2303
WARM_START = "1981-01-01"
DEFAULTS = dict(mf=1.0, tt=0.5, k_ros=0.2)

BETTER = ("2010-07-09", "2010-08-02", "better")
BAD = ("2020-01-28", "2020-02-12", "bad")


def read_params() -> dict:
    path = HERE / "best_params.txt"
    if not path.exists():
        return dict(DEFAULTS)
    raw = {}
    for line in path.read_text().splitlines():
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        raw[key.strip()] = val.strip()
    return dict(
        mf=float(raw.get("mf", DEFAULTS["mf"])),
        tt=float(raw.get("TT", DEFAULTS["tt"])),
        k_ros=float(raw.get("k_ros", DEFAULTS["k_ros"])),
    )


def run_hru_bands(
    period: pd.DataFrame,
    *,
    weights: dict[str, float],
    bands: list,
    z_ref: float,
    params: dict,
) -> list[float]:
    result = simulate_cover_elevation(
        period["P"].tolist(),
        period["T"].tolist(),
        period["PET"].tolist(),
        weights,
        DEFAULT_HRU_PARAMS,
        bands,
        z_ref,
        lapse=DEFAULT_LAPSE,
        mf=params["mf"],
        tt=params["tt"],
        k_ros=params["k_ros"],
    )
    return result["Q"]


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
        period["Q_mod"],
        color=STORAGE_COLOR,
        lw=1.8,
        label="HRU × bands",
    )
    ax.set_ylabel("Discharge [mm/d]")
    ax.set_ylim(bottom=0)
    set_title(ax, title, subtitle=subtitle)
    style_axes(ax)
    fig.autofmt_xdate(rotation=30, ha="right")
    figure_note(fig, note)
    fig.subplots_adjust(left=0.08, right=0.98, bottom=0.18, top=0.82)
    fig.savefig(out, bbox_inches=None, pad_inches=0.3)
    plt.close(fig)
    print(f"Saved: {out}")


def main() -> None:
    apply_style()
    params = read_params()
    root = find_data_root(HERE)
    river, gauge_name = load_gauge(
        root / "static_attributes" / "CAMELS_CH_topographic_attributes.csv",
        GAUGE,
    )
    weights = load_hru_weights(
        root / "static_attributes" / "CAMELS_CH_landcover_attributes.csv",
        GAUGE,
    )
    bands, z_ref = load_bands(
        root / "static_attributes" / "CAMELS_CH_topographic_attributes.csv",
        GAUGE,
    )
    camels = load_camels(
        root / "timeseries" / "observation_based" / f"CAMELS_CH_obs_based_{GAUGE}.csv",
        root / "timeseries" / "simulation_based" / f"CAMELS_CH_sim_based_{GAUGE}.csv",
    )

    FIGURES.mkdir(parents=True, exist_ok=True)
    param_line = (
        f"mf={params['mf']:g}, TT={params['tt']:g} °C, k_ros={params['k_ros']:g}"
    )
    note = (
        f"CAMELS-CH {GAUGE}, {river}, {gauge_name}. "
        "3 cover HRUs × 4 elev bands + ROS. "
        f"{param_line}."
    )
    titles = {
        "better": "Better window — timing ok, peaks still low",
        "bad": "Bad window — rain-on-snow, peak strongly underestimated",
    }
    subtitles = {
        "better": "2010-07-09 to 2010-08-02. Thur at Jonschwil-Mühlau.",
        "bad": (
            "2020-01-28 to 2020-02-12. Thur at Jonschwil-Mühlau. "
            "Rain-on-snow (MeteoSwiss)."
        ),
    }

    for start, end, tag in (BETTER, BAD):
        full = camels.loc[(camels["date"] >= WARM_START) & (camels["date"] <= end)].copy()
        full["Q_mod"] = run_hru_bands(
            full, weights=weights, bands=bands, z_ref=z_ref, params=params,
        )
        period = full.loc[(full["date"] >= start) & (full["date"] <= end)].copy()
        plot_window(
            period,
            title=titles[tag],
            subtitle=subtitles[tag],
            note=note,
            out=FIGURES / f"event_{tag}_{start}_{end}.png",
        )


if __name__ == "__main__":
    main()
