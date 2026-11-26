# Find ROS-like windows, sweep k_ros, fit on those events, plot Feb 2020 sensitivity.

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
EX03 = HERE.parent / "group_ex_03"
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EX03))
sys.path.insert(0, str(REPO))

from elevation import DEFAULT_LAPSE, load_bands  # noqa: E402
from hru_model import (  # noqa: E402
    DEFAULT_HRU_PARAMS,
    DEFAULT_MF,
    DEFAULT_TT,
    simulate_cover_elevation,
)
from landcover import load_hru_weights  # noqa: E402
from load import find_data_root, load_camels  # noqa: E402
from metrics import nash_sutcliffe, nse_high, peak_ratio, summarise  # noqa: E402
from plot_style import OUTFLOW_COLOR, apply_style, figure_note, line_style, set_title, style_axes  # noqa: E402
from snow_ros import DEFAULT_K_ROS, snow_step  # noqa: E402

FIGURES = HERE / "figures"
GAUGE = 2303
WARM_START = "1981-01-01"
FEB2020 = ("2020-01-28", "2020-02-12")
K_GRID = (0.0, 0.0125, 0.05, 0.1, 0.2, 0.35, 0.5)


def snow_series(precip: list[float], temperature: list[float], *, mf: float, tt: float) -> pd.DataFrame:
    """Catchment-mean pack with k_ros=0 — for ROS-day diagnosis only."""
    swe = 0.0
    rows = []
    for p, t in zip(precip, temperature):
        swe_before = swe
        rain = 0.0 if t <= tt else p
        swe, _, melt = snow_step(swe, p, t, mf, tt, k_ros=0.0)
        rows.append(
            {
                "swe_before": swe_before,
                "swe": swe,
                "rain": rain,
                "melt": melt,
                "ros_day": swe_before > 1.0 and rain > 2.0 and t > tt,
            }
        )
    return pd.DataFrame(rows)


def ros_event_windows(
    frame: pd.DataFrame,
    *,
    pad: int = 3,
    min_peak_q: float = 15.0,
    max_events: int = 12,
) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Windows around observed peaks that overlap ROS days."""
    ros = frame["ros_day"].to_numpy()
    q = frame["Q"].to_numpy()
    dates = frame["date"]
    peaks = []
    for i in range(1, len(frame) - 1):
        if q[i] >= min_peak_q and q[i] >= q[i - 1] and q[i] >= q[i + 1]:
            lo = max(0, i - pad)
            hi = min(len(frame) - 1, i + pad)
            if ros[lo : hi + 1].any():
                peaks.append((i, float(q[i])))
    peaks.sort(key=lambda x: x[1], reverse=True)
    windows: list[tuple[pd.Timestamp, pd.Timestamp]] = []
    used: set[int] = set()
    for i, _ in peaks:
        if any(abs(i - j) <= pad for j in used):
            continue
        used.add(i)
        lo = max(0, i - pad)
        hi = min(len(frame) - 1, i + pad)
        windows.append((dates.iloc[lo], dates.iloc[hi]))
        if len(windows) >= max_events:
            break
    return windows


def run_hru_bands(
    period: pd.DataFrame,
    data_root: Path,
    gauge: int,
    *,
    k_ros: float,
) -> list[float]:
    weights = load_hru_weights(
        data_root / "static_attributes" / "CAMELS_CH_landcover_attributes.csv",
        gauge,
    )
    bands, z_ref = load_bands(
        data_root / "static_attributes" / "CAMELS_CH_topographic_attributes.csv",
        gauge,
    )
    result = simulate_cover_elevation(
        period["P"].tolist(),
        period["T"].tolist(),
        period["PET"].tolist(),
        weights,
        DEFAULT_HRU_PARAMS,
        bands,
        z_ref,
        lapse=DEFAULT_LAPSE,
        mf=DEFAULT_MF,
        tt=DEFAULT_TT,
        k_ros=k_ros,
    )
    return result["Q"]


def score_windows(
    full: pd.DataFrame,
    windows: list[tuple[pd.Timestamp, pd.Timestamp]],
    q_mod: list[float],
) -> dict[str, float]:
    full = full.copy()
    full["Q_mod"] = q_mod
    obs_parts = []
    mod_parts = []
    peak_errors = []
    for start, end in windows:
        part = full.loc[(full["date"] >= start) & (full["date"] <= end)]
        if part.empty:
            continue
        obs_parts.append(part["Q"])
        mod_parts.append(part["Q_mod"])
        peak_errors.append(float(part["Q_mod"].max() / max(part["Q"].max(), 1e-6)))
    if not obs_parts:
        return {"nse": float("nan"), "nse_high": float("nan"), "peak_ratio": float("nan"), "fitness": float("nan")}
    obs = pd.concat(obs_parts, ignore_index=True)
    mod = pd.concat(mod_parts, ignore_index=True)
    nse = nash_sutcliffe(obs, mod)
    nse_hi = nse_high(obs, mod, quantile=0.8)
    pr = float(np.mean(peak_errors))
    # Prefer peak magnitude on ROS events; keep some NSE so we don't go wild.
    fitness = 0.4 * nse + 0.6 * min(pr, 1.5)
    return {"nse": nse, "nse_high": nse_hi, "peak_ratio": pr, "fitness": fitness}


def plot_feb_sweep(period: pd.DataFrame, series: dict[float, list[float]], out: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.plot(period["date"], period["Q"], color=OUTFLOW_COLOR, lw=2.0, label="Observed Q", zorder=5)
    for i, (k_ros, q) in enumerate(series.items()):
        style = line_style(i)
        label = f"k_ros={k_ros:g}" if k_ros > 0 else "k_ros=0 (off)"
        ax.plot(period["date"], q, lw=1.4, label=label, **style)
    ax.set_ylabel("Discharge [mm/d]")
    ax.set_ylim(bottom=0)
    set_title(
        ax,
        "Feb 2020 ROS window — k_ros sweep (HRU × bands)",
        subtitle="2020-01-28 to 2020-02-12. Stronger k_ros = faster pack melt when rain hits snow.",
    )
    style_axes(ax)
    fig.autofmt_xdate(rotation=30, ha="right")
    figure_note(
        fig,
        "future_ideas: cover × elevation + ROS. CAMELS-CH 2303. "
        f"Default physics k_ros≈{DEFAULT_K_ROS:g}.",
    )
    fig.subplots_adjust(left=0.08, right=0.98, bottom=0.18, top=0.82)
    fig.savefig(out, bbox_inches=None, pad_inches=0.3)
    plt.close(fig)
    print(f"Saved: {out}")


def plot_event(
    period: pd.DataFrame,
    q_off: list[float],
    q_best: list[float],
    *,
    k_best: float,
    title: str,
    out: Path,
) -> None:
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.plot(period["date"], period["Q"], color=OUTFLOW_COLOR, lw=1.8, label="Observed Q")
    ax.plot(period["date"], q_off, color=line_style(0)["color"], lw=1.5, label="k_ros=0")
    ax.plot(
        period["date"],
        q_best,
        color=line_style(1)["color"],
        lw=1.8,
        label=f"k_ros={k_best:g}",
    )
    ax.set_ylabel("Discharge [mm/d]")
    ax.set_ylim(bottom=0)
    start = period["date"].iloc[0].date()
    end = period["date"].iloc[-1].date()
    set_title(ax, title, subtitle=f"{start} to {end}. Thur / CAMELS-CH 2303.")
    style_axes(ax)
    fig.autofmt_xdate(rotation=30, ha="right")
    figure_note(fig, "HRU cover × elev bands. k_ros fit on ROS peak windows (see ros_fit.txt).")
    fig.subplots_adjust(left=0.08, right=0.98, bottom=0.18, top=0.82)
    fig.savefig(out, bbox_inches=None, pad_inches=0.3)
    plt.close(fig)
    print(f"Saved: {out}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Calibrate k_ros on ROS-like peak windows")
    parser.add_argument("--gauge", type=int, default=GAUGE)
    parser.add_argument("--max-events", type=int, default=12)
    args = parser.parse_args()

    apply_style()
    FIGURES.mkdir(parents=True, exist_ok=True)
    root = find_data_root(HERE)
    camels = load_camels(
        root / "timeseries" / "observation_based" / f"CAMELS_CH_obs_based_{args.gauge}.csv",
        root / "timeseries" / "simulation_based" / f"CAMELS_CH_sim_based_{args.gauge}.csv",
    )
    full = camels.loc[camels["date"] >= WARM_START].copy().reset_index(drop=True)

    snow = snow_series(
        full["P"].tolist(),
        full["T"].tolist(),
        mf=DEFAULT_MF,
        tt=DEFAULT_TT,
    )
    full = pd.concat([full, snow], axis=1)
    n_ros = int(full["ros_day"].sum())
    print(f"ROS candidate days (model SWE>1 mm, rain>2 mm, T>TT): {n_ros}")

    windows = ros_event_windows(full, max_events=args.max_events)
    print(f"ROS peak windows used for fit ({len(windows)}):")
    for start, end in windows:
        part = full.loc[(full["date"] >= start) & (full["date"] <= end)]
        print(
            f"  {start.date()} → {end.date()}  "
            f"Qmax={part['Q'].max():.1f}  ROS-days={int(part['ros_day'].sum())}"
        )

    # End spin-up at last window end so one forward run covers all events + Feb 2020.
    end_all = max(end for _, end in windows + [tuple(map(pd.Timestamp, FEB2020))])
    run = full.loc[full["date"] <= end_all].copy()

    rows = []
    feb_series: dict[float, list[float]] = {}
    q_by_k: dict[float, list[float]] = {}
    for k_ros in K_GRID:
        q = run_hru_bands(run, root, args.gauge, k_ros=k_ros)
        q_by_k[k_ros] = q
        scores = score_windows(run, windows, q)
        rows.append({"k_ros": k_ros, **scores})
        feb = run.loc[(run["date"] >= FEB2020[0]) & (run["date"] <= FEB2020[1])]
        feb_series[k_ros] = list(pd.Series(q, index=run.index).loc[feb.index])
        print(
            f"k_ros={k_ros:<6g}  fitness={scores['fitness']:.3f}  "
            f"NSE={scores['nse']:.3f}  peak_ratio={scores['peak_ratio']:.2f}"
        )

    table = pd.DataFrame(rows).sort_values("fitness", ascending=False)
    best = float(table.iloc[0]["k_ros"])
    print(f"\nBest k_ros on ROS windows: {best:g}")

    out_txt = HERE / "ros_fit.txt"
    lines = [
        f"best_k_ros={best:g}",
        f"default_physics_k_ros={DEFAULT_K_ROS:g}",
        f"n_ros_days={n_ros}",
        f"n_windows={len(windows)}",
        "fitness = 0.4*NSE + 0.6*min(peak_ratio, 1.5) on ROS peak windows",
        "",
        "k_ros,fitness,nse,nse_high,peak_ratio",
    ]
    for _, row in table.sort_values("k_ros").iterrows():
        lines.append(
            f"{row['k_ros']:g},{row['fitness']:.4f},{row['nse']:.4f},"
            f"{row['nse_high']:.4f},{row['peak_ratio']:.4f}"
        )
    lines.append("")
    lines.append("windows:")
    for start, end in windows:
        lines.append(f"  {start.date()} {end.date()}")
    out_txt.write_text("\n".join(lines) + "\n")
    print(f"Wrote: {out_txt}")

    feb = run.loc[(run["date"] >= FEB2020[0]) & (run["date"] <= FEB2020[1])].copy()
    plot_feb_sweep(feb, feb_series, FIGURES / "ros_k_sweep_2020-01-28_2020-02-12.png")

    # Two example ROS windows: best vs off (skip Feb if already plotted as sweep).
    shown = 0
    for start, end in windows:
        if str(start.date()) >= "2020-01-01" and str(end.date()) <= "2020-02-28":
            continue
        part = run.loc[(run["date"] >= start) & (run["date"] <= end)].copy()
        idx = part.index
        plot_event(
            part,
            list(pd.Series(q_by_k[0.0], index=run.index).loc[idx]),
            list(pd.Series(q_by_k[best], index=run.index).loc[idx]),
            k_best=best,
            title="ROS event — k_ros off vs fit",
            out=FIGURES / f"ros_event_{start.date()}_{end.date()}.png",
        )
        shown += 1
        if shown >= 2:
            break

    # Feb metrics at best vs default vs off
    for label, k in [("off", 0.0), ("physics", DEFAULT_K_ROS), ("fit", best)]:
        q = feb_series[k] if k in feb_series else list(
            pd.Series(run_hru_bands(run, root, args.gauge, k_ros=k), index=run.index).loc[feb.index]
        )
        m = summarise(feb["Q"], q)
        print(
            f"Feb2020 {label:8s} k_ros={k:<6g}  NSE={m['nse']:.3f}  "
            f"peak_ratio={m['peak_ratio']:.2f}  Qmax_mod={max(q):.1f} / obs={feb['Q'].max():.1f}"
        )


if __name__ == "__main__":
    main()
