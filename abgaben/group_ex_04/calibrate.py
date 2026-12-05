"""
Exercise 4 — calibrate cover HRUs (no bands): mf, TT, k_ros, et_scale.
"""

from __future__ import annotations

import pandas as pd

from paths import HERE, ensure_import_paths

ensure_import_paths()

from config import (  # noqa: E402
    BEST_PARAMS_PATH,
    CAL_END,
    CAL_START,
    ET_SCALE_VALUES,
    GAUGE,
    K_ROS_VALUES,
    MF_VALUES,
    TT_VALUES,
    VAL_END,
    VAL_START,
    WARM_END,
    WARM_START,
)
from data import load_forcing, load_spatial, slice_dates  # noqa: E402
from load import find_data_root  # noqa: E402
from metrics import score  # noqa: E402
from params_io import format_scores, write_best_params  # noqa: E402
from run_model import discharge_series  # noqa: E402


def window_score(
    full: pd.DataFrame, q: pd.Series, start: str, end: str
) -> dict[str, float]:
    """NSE / Nash-Log / bias on an inclusive date window."""
    mask = (full["date"] >= start) & (full["date"] <= end)
    return score(full.loc[mask, "Q"], q.loc[mask])


def fitness(cal: dict[str, float]) -> float:
    """Calibration objective: 1/2 NSE + 1/2 Nash-Log."""
    return 0.5 * cal["nse"] + 0.5 * cal["nash_log"]


def main() -> None:
    root = find_data_root(HERE)
    weights, _, _ = load_spatial(root, GAUGE)
    full = slice_dates(load_forcing(root, GAUGE), WARM_START, VAL_END)

    print("Exercise 4 — cover HRUs (no elev bands) + ROS + et_scale")
    print(f"Warmup {WARM_START}–{WARM_END}  |  Cal {CAL_START}–{CAL_END}  |  Val {VAL_START}–{VAL_END}")
    print("Calibrate mf, TT, k_ros, et_scale. Cover soil params fixed.")
    print(f"Weights: { {k: round(v, 3) for k, v in weights.items()} }")
    print("Objective on cal: maximize ½ NSE + ½ Nash-Log.\n")

    best = None
    ranked = []
    for mf in MF_VALUES:
        for tt in TT_VALUES:
            for k_ros in K_ROS_VALUES:
                for et_scale in ET_SCALE_VALUES:
                    q = discharge_series(
                        full,
                        weights=weights,
                        mf=mf,
                        tt=tt,
                        k_ros=k_ros,
                        et_scale=et_scale,
                    )
                    cal = window_score(full, q, CAL_START, CAL_END)
                    params = dict(mf=mf, tt=tt, k_ros=k_ros, et_scale=et_scale)
                    fit = fitness(cal)
                    ranked.append((fit, params, cal))
                    if best is None or fit > best[0]:
                        best = (fit, params, cal, q)

    ranked.sort(key=lambda row: row[0], reverse=True)
    _, params, cal, q = best
    val = window_score(full, q, VAL_START, VAL_END)

    print("Best parameter set:")
    print(
        f"  mf={params['mf']}, TT={params['tt']}, "
        f"k_ros={params['k_ros']}, et_scale={params['et_scale']}"
    )
    print(f"  Cal: {format_scores(cal)}")
    print(f"  Val: {format_scores(val)}")
    print("\nNear-best on cal:")
    for fit, p, c in ranked[:5]:
        print(
            f"  fit={fit:.3f}  mf={p['mf']} TT={p['tt']} "
            f"k_ros={p['k_ros']} et_scale={p['et_scale']}  "
            f"NSE={c['nse']:.3f} Nash-Log={c['nash_log']:.3f}"
        )

    print("\nSensitivity (vary one parameter, others at optimum):")
    grids = {
        "mf": MF_VALUES,
        "tt": TT_VALUES,
        "k_ros": K_ROS_VALUES,
        "et_scale": ET_SCALE_VALUES,
    }
    spreads: dict[str, float] = {}
    for name, values in grids.items():
        fits = []
        for v in values:
            trial = dict(params)
            trial[name] = v
            q_t = discharge_series(full, weights=weights, **trial)
            fits.append(fitness(window_score(full, q_t, CAL_START, CAL_END)))
        spread = max(fits) - min(fits)
        spreads[name] = spread
        print(f"  {name}: fitness range {min(fits):.3f} … {max(fits):.3f}  (Δ={spread:.3f})")

    top = max(spreads, key=spreads.get)
    print(f"\nLargest influence on this grid: {top} (Δ fitness = {spreads[top]:.3f})")

    write_best_params(
        BEST_PARAMS_PATH,
        mf=params["mf"],
        tt=params["tt"],
        k_ros=params["k_ros"],
        et_scale=params["et_scale"],
        cal=cal,
        val=val,
        most_sensitive=top,
    )
    print(f"\nWrote {BEST_PARAMS_PATH}")


if __name__ == "__main__":
    main()
