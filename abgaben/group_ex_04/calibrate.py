# Exercise 4: calibrate HRU × elevation (+ ROS). Warmup / cal / val + sensitivity.

from __future__ import annotations

import sys
from pathlib import Path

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
from load import find_data_root, load_camels  # noqa: E402
from metrics import score  # noqa: E402

GAUGE = 2303

WARM_START, WARM_END = "1981-01-01", "1982-12-31"
CAL_START, CAL_END = "1983-01-01", "2009-12-31"
VAL_START, VAL_END = "2010-01-01", "2020-12-31"

# Cover / soil params stay on DEFAULT_HRU_PARAMS; calibrate snow + ROS.
MF_VALUES = [0.6, 1.0, 1.5]
TT_VALUES = [0.5, 1.0, 2.0]
K_ROS_VALUES = [0.0, 0.05, 0.1, 0.2, 0.35]


def run_q(
    frame: pd.DataFrame,
    *,
    weights: dict[str, float],
    bands: list,
    z_ref: float,
    mf: float,
    tt: float,
    k_ros: float,
) -> pd.Series:
    out = simulate_cover_elevation(
        frame["P"].tolist(),
        frame["T"].tolist(),
        frame["PET"].tolist(),
        weights,
        DEFAULT_HRU_PARAMS,
        bands,
        z_ref,
        lapse=DEFAULT_LAPSE,
        mf=mf,
        tt=tt,
        k_ros=k_ros,
    )
    return pd.Series(out["Q"], index=frame.index)


def window_score(full: pd.DataFrame, q: pd.Series, start: str, end: str) -> dict[str, float]:
    mask = (full["date"] >= start) & (full["date"] <= end)
    return score(full.loc[mask, "Q"], q.loc[mask])


def fmt(m: dict[str, float]) -> str:
    return f"NSE={m['nse']:.3f}  Nash-Log={m['nash_log']:.3f}  bias={m['bias']:+.3f}"


def main() -> None:
    root = find_data_root(HERE)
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
    full = camels.loc[(camels["date"] >= WARM_START) & (camels["date"] <= VAL_END)].copy()

    print("Exercise 4 — HRU cover × elevation bands + ROS")
    print(f"Warmup {WARM_START}–{WARM_END}  |  Cal {CAL_START}–{CAL_END}  |  Val {VAL_START}–{VAL_END}")
    print("Cover params fixed (forest/grass/quick). Calibrate mf, TT, k_ros.")
    print(f"Weights: { {k: round(v, 3) for k, v in weights.items()} }")
    print(f"Bands: {', '.join(f'{b.name}@{b.z_m:.0f}m' for b in bands)}")
    print("Objective on cal: maximize ½ NSE + ½ Nash-Log.\n")

    best = None
    ranked = []
    for mf in MF_VALUES:
        for tt in TT_VALUES:
            for k_ros in K_ROS_VALUES:
                q = run_q(
                    full, weights=weights, bands=bands, z_ref=z_ref,
                    mf=mf, tt=tt, k_ros=k_ros,
                )
                cal = window_score(full, q, CAL_START, CAL_END)
                fitness = 0.5 * cal["nse"] + 0.5 * cal["nash_log"]
                params = dict(mf=mf, tt=tt, k_ros=k_ros)
                ranked.append((fitness, params, cal))
                if best is None or fitness > best[0]:
                    best = (fitness, params, cal, q)

    ranked.sort(key=lambda row: row[0], reverse=True)
    fitness, params, cal, q = best
    val = window_score(full, q, VAL_START, VAL_END)

    print("Best parameter set:")
    print(f"  mf={params['mf']}, TT={params['tt']}, k_ros={params['k_ros']}")
    print(f"  Cal: {fmt(cal)}")
    print(f"  Val: {fmt(val)}")
    print("\nNear-best on cal (equifinality):")
    for fit, p, c in ranked[:5]:
        print(
            f"  fit={fit:.3f}  mf={p['mf']} TT={p['tt']} k_ros={p['k_ros']}  "
            f"NSE={c['nse']:.3f} Nash-Log={c['nash_log']:.3f}"
        )

    print("\nSensitivity (vary one parameter, others at optimum):")
    base = params
    grids = {"mf": MF_VALUES, "tt": TT_VALUES, "k_ros": K_ROS_VALUES}
    spreads = {}
    for name, values in grids.items():
        fits = []
        for v in values:
            trial = dict(base)
            trial[name] = v
            q_t = run_q(
                full, weights=weights, bands=bands, z_ref=z_ref, **trial,
            )
            cal_t = window_score(full, q_t, CAL_START, CAL_END)
            fits.append(0.5 * cal_t["nse"] + 0.5 * cal_t["nash_log"])
        spread = max(fits) - min(fits)
        spreads[name] = spread
        print(f"  {name}: fitness range {min(fits):.3f} … {max(fits):.3f}  (Δ={spread:.3f})")

    top = max(spreads, key=spreads.get)
    print(f"\nLargest influence on this grid: {top} (Δ fitness = {spreads[top]:.3f})")

    pick = HERE / "best_params.txt"
    pick.write_text(
        f"mf={params['mf']}\nTT={params['tt']}\nk_ros={params['k_ros']}\n"
        f"model=hru_bands\n"
        f"cal_nse={cal['nse']:.4f}\ncal_nash_log={cal['nash_log']:.4f}\ncal_bias={cal['bias']:.4f}\n"
        f"val_nse={val['nse']:.4f}\nval_nash_log={val['nash_log']:.4f}\nval_bias={val['bias']:.4f}\n"
        f"most_sensitive={top}\n"
    )
    print(f"\nWrote {pick}")


if __name__ == "__main__":
    main()
