"""
Full calibration of all Ex4 model variants with differential evolution.

Variants:
  - lumped   : one pathways unit (all soil + snow + ROS + et_scale)
  - cover    : 3 cover HRUs (per-cover soil + snow + ROS + et_scale)  [hand-in]
  - bands    : same as cover, with 4 elevation bands

Objective on calibration period: 0.5*NSE + 0.5*Nash-Log - 0.15*|bias|
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import differential_evolution, minimize

from paths import HERE, ensure_import_paths

ensure_import_paths()

from config import (  # noqa: E402
    BEST_PARAMS_PATH,
    CAL_END,
    CAL_START,
    GAUGE,
    VAL_END,
    VAL_START,
    WARM_START,
)
from data import load_forcing, load_spatial, slice_dates  # noqa: E402
from hru_model import HruParams, simulate_cover_elevation, simulate_hrus  # noqa: E402
from elevation import DEFAULT_LAPSE  # noqa: E402
from load import find_data_root  # noqa: E402
from metrics import score  # noqa: E402
from pathways import simulate as simulate_pathways  # noqa: E402

COVER_NAMES = ("forest", "grass", "quick")
OUT_DIR = HERE / "calibration"
BIAS_PENALTY = 0.15


# Bounds: (low, high) for each free parameter.
SNOW_BOUNDS = {
    "mf": (0.3, 3.0),
    "tt": (-1.0, 2.5),
    "k_ros": (0.0, 0.5),
    "et_scale": (0.5, 3.0),
}
SOIL_BOUNDS = {
    "imax": (0.2, 8.0),
    "k": (0.02, 0.8),
    "smax": (10.0, 250.0),
    "k_gw": (0.005, 0.12),
    "f_gw": (0.0, 0.85),
}


def _fitness(obs: pd.Series, sim: pd.Series) -> float:
    sc = score(obs, sim)
    return 0.5 * sc["nse"] + 0.5 * sc["nash_log"] - BIAS_PENALTY * abs(sc["bias"])


def lumped_bounds() -> list[tuple[float, float]]:
    keys = list(SNOW_BOUNDS) + list(SOIL_BOUNDS)
    return [SNOW_BOUNDS[k] if k in SNOW_BOUNDS else SOIL_BOUNDS[k] for k in keys]


def lumped_decode(x: np.ndarray) -> dict[str, float]:
    keys = list(SNOW_BOUNDS) + list(SOIL_BOUNDS)
    return {k: float(v) for k, v in zip(keys, x)}


def cover_bounds() -> list[tuple[float, float]]:
    bounds = [SNOW_BOUNDS[k] for k in SNOW_BOUNDS]
    for _ in COVER_NAMES:
        bounds.extend(SOIL_BOUNDS[k] for k in SOIL_BOUNDS)
    return bounds


def cover_decode(x: np.ndarray) -> tuple[dict[str, float], dict[str, HruParams]]:
    snow = {k: float(v) for k, v in zip(SNOW_BOUNDS, x[:4])}
    params: dict[str, HruParams] = {}
    offset = 4
    for name in COVER_NAMES:
        chunk = x[offset : offset + 5]
        offset += 5
        params[name] = HruParams(
            imax=float(chunk[0]),
            k=float(chunk[1]),
            smax=float(chunk[2]),
            k_fast=1.0,
            k_gw=float(chunk[3]),
            f_gw=float(chunk[4]),
        )
    return snow, params


def run_lumped(frame: pd.DataFrame, p: dict[str, float]) -> pd.Series:
    out = simulate_pathways(
        frame["P"].tolist(),
        frame["T"].tolist(),
        frame["PET"].tolist(),
        imax=p["imax"],
        mf=p["mf"],
        tt=p["tt"],
        k=p["k"],
        smax=p["smax"],
        k_fast=1.0,
        k_gw=p["k_gw"],
        f_gw=p["f_gw"],
        direct_overflow=True,
        k_ros=p["k_ros"],
        et_scale=p["et_scale"],
    )
    return pd.Series(out["Q"], index=frame.index)


def run_cover(
    frame: pd.DataFrame,
    snow: dict[str, float],
    params: dict[str, HruParams],
    weights: dict[str, float],
) -> pd.Series:
    out = simulate_hrus(
        frame["P"].tolist(),
        frame["T"].tolist(),
        frame["PET"].tolist(),
        weights,
        params,
        mf=snow["mf"],
        tt=snow["tt"],
        k_ros=snow["k_ros"],
        et_scale=snow["et_scale"],
    )
    return pd.Series(out["Q"], index=frame.index)


def run_bands(
    frame: pd.DataFrame,
    snow: dict[str, float],
    params: dict[str, HruParams],
    weights: dict[str, float],
    bands: list,
    z_ref: float,
) -> pd.Series:
    out = simulate_cover_elevation(
        frame["P"].tolist(),
        frame["T"].tolist(),
        frame["PET"].tolist(),
        weights,
        params,
        bands,
        z_ref,
        lapse=DEFAULT_LAPSE,
        mf=snow["mf"],
        tt=snow["tt"],
        k_ros=snow["k_ros"],
        et_scale=snow["et_scale"],
    )
    return pd.Series(out["Q"], index=frame.index)


def window_scores(full: pd.DataFrame, q: pd.Series) -> dict[str, dict[str, float]]:
    out = {}
    for label, start, end in (
        ("cal", CAL_START, CAL_END),
        ("val", VAL_START, VAL_END),
    ):
        mask = (full["date"] >= start) & (full["date"] <= end)
        out[label] = score(full.loc[mask, "Q"], q.loc[mask])
    return out


# Fork-inherited context for parallel DE workers (objective must be picklable).
_OPT: dict = {}


def _objective_lumped(x: np.ndarray) -> float:
    p = lumped_decode(np.asarray(x, dtype=float))
    q = run_lumped(_OPT["opt_frame"], p)
    return -_fitness(_OPT["q_obs_cal"], q.loc[_OPT["cal_mask"]])


def _objective_cover(x: np.ndarray) -> float:
    snow, params = cover_decode(np.asarray(x, dtype=float))
    q = run_cover(_OPT["opt_frame"], snow, params, _OPT["weights"])
    return -_fitness(_OPT["q_obs_cal"], q.loc[_OPT["cal_mask"]])


def _objective_bands(x: np.ndarray) -> float:
    snow, params = cover_decode(np.asarray(x, dtype=float))
    q = run_bands(
        _OPT["opt_frame"],
        snow,
        params,
        _OPT["weights"],
        _OPT["bands"],
        _OPT["z_ref"],
    )
    return -_fitness(_OPT["q_obs_cal"], q.loc[_OPT["cal_mask"]])


def optimise(
    name: str,
    bounds: list[tuple[float, float]],
    objective,
    *,
    maxiter: int,
    popsize: int,
    polish: bool = False,
    polish_maxiter: int = 25,
    workers: int | None = None,
) -> tuple[np.ndarray, float]:
    """Parallel DE (fork pool), then optional capped L-BFGS-B. Checkpoints each gen."""
    n_workers = workers if workers is not None else max(1, (os.cpu_count() or 1))
    print(
        f"\n=== {name}: {len(bounds)} params, maxiter={maxiter}, "
        f"popsize={popsize}, workers={n_workers} ==="
    )
    t0 = time.time()
    ck_path = OUT_DIR / f"{name}_checkpoint.json"

    def _checkpoint(xk: np.ndarray, convergence: float) -> bool:
        fit = float(-objective(xk))
        save_json(
            ck_path,
            {
                "fitness_cal": fit,
                "x": np.asarray(xk, dtype=float).tolist(),
                "convergence": float(convergence),
            },
        )
        return False

    de_kwargs = dict(
        bounds=bounds,
        strategy="best1bin",
        maxiter=maxiter,
        popsize=popsize,
        mutation=(0.5, 1.0),
        recombination=0.7,
        seed=42,
        polish=False,
        updating="deferred",
        disp=True,
        callback=_checkpoint,
    )

    if n_workers > 1:
        # fork: children inherit _OPT without re-pickling large frames
        ctx = mp.get_context("fork")
        with ctx.Pool(processes=n_workers) as pool:
            result = differential_evolution(
                objective, workers=pool.map, **de_kwargs
            )
    else:
        result = differential_evolution(objective, workers=1, **de_kwargs)

    x = np.asarray(result.x, dtype=float)
    fit = float(-result.fun)
    print(
        f"{name}: DE done in {(time.time() - t0) / 60:.1f} min, fitness={fit:.4f}"
    )
    save_json(ck_path, {"fitness_cal": fit, "x": x.tolist(), "phase": "de_done"})

    if polish:
        t1 = time.time()
        print(
            f"{name}: polishing L-BFGS-B "
            f"(maxiter={polish_maxiter}, ~{len(bounds) + 1} evals/step)"
        )
        polished = minimize(
            objective,
            x0=x,
            method="L-BFGS-B",
            bounds=bounds,
            options={"maxiter": polish_maxiter, "ftol": 1e-6},
        )
        if polished.success or polished.fun < -fit:
            x = np.asarray(polished.x, dtype=float)
            fit = float(-polished.fun)
        print(
            f"{name}: polish done in {(time.time() - t1) / 60:.1f} min, "
            f"fitness={fit:.4f}"
        )
        save_json(ck_path, {"fitness_cal": fit, "x": x.tolist(), "phase": "polish_done"})

    print(f"{name}: total {(time.time() - t0) / 60:.1f} min, best fitness={fit:.4f}")
    return x, fit


def save_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2))
    print(f"Wrote {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--only",
        choices=("all", "lumped", "cover", "bands"),
        default="all",
        help="Run a single variant (bands skips finished lumped/cover).",
    )
    parser.add_argument(
        "--polish",
        action="store_true",
        help="After DE, run capped L-BFGS-B polish (default: off).",
    )
    parser.add_argument(
        "--polish-maxiter",
        type=int,
        default=25,
        help="L-BFGS-B maxiter cap (default 25; keeps polish short).",
    )
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    root = find_data_root(HERE)
    weights, bands, z_ref = load_spatial(root, GAUGE)
    forcing = load_forcing(root, GAUGE)
    # Full series only for final Cal/Val scores; DE uses warm→cal (shorter).
    full = slice_dates(forcing, WARM_START, VAL_END)
    opt_frame = slice_dates(forcing, WARM_START, CAL_END)
    cal_mask = (opt_frame["date"] >= CAL_START) & (opt_frame["date"] <= CAL_END)
    q_obs_cal = opt_frame.loc[cal_mask, "Q"]

    _OPT.clear()
    _OPT.update(
        {
            "opt_frame": opt_frame,
            "cal_mask": cal_mask,
            "q_obs_cal": q_obs_cal,
            "weights": weights,
            "bands": bands,
            "z_ref": z_ref,
        }
    )
    run = args.only

    scores_l = scores_c = scores_b = None
    fit_l = fit_c = fit_b = None
    snow_c: dict[str, float] | None = None

    if run in ("all", "lumped"):
        x_l, fit_l = optimise(
            "lumped",
            lumped_bounds(),
            _objective_lumped,
            maxiter=30,
            popsize=10,
            polish=args.polish,
            polish_maxiter=args.polish_maxiter,
        )
        p_l = lumped_decode(x_l)
        q_l = run_lumped(full, p_l)
        scores_l = window_scores(full, q_l)
        save_json(
            OUT_DIR / "best_lumped.json",
            {"fitness_cal": fit_l, "params": p_l, "scores": scores_l},
        )

    if run in ("all", "cover"):
        x_c, fit_c = optimise(
            "cover",
            cover_bounds(),
            _objective_cover,
            maxiter=35,
            popsize=10,
            polish=args.polish,
            polish_maxiter=args.polish_maxiter,
        )
        snow_c, params_c = cover_decode(x_c)
        q_c = run_cover(full, snow_c, params_c, weights)
        scores_c = window_scores(full, q_c)
        save_json(
            OUT_DIR / "best_cover.json",
            {
                "fitness_cal": fit_c,
                "snow": snow_c,
                "hru_params": {n: asdict(p) for n, p in params_c.items()},
                "scores": scores_c,
            },
        )

    if run in ("all", "bands"):
        x_b, fit_b = optimise(
            "bands",
            cover_bounds(),
            _objective_bands,
            maxiter=25,
            popsize=8,
            polish=args.polish,
            polish_maxiter=args.polish_maxiter,
        )
        snow_b, params_b = cover_decode(x_b)
        q_b = run_bands(full, snow_b, params_b, weights, bands, z_ref)
        scores_b = window_scores(full, q_b)
        save_json(
            OUT_DIR / "best_bands.json",
            {
                "fitness_cal": fit_b,
                "snow": snow_b,
                "hru_params": {n: asdict(p) for n, p in params_b.items()},
                "scores": scores_b,
            },
        )

    if snow_c is None and (OUT_DIR / "best_cover.json").exists():
        cover_payload = json.loads((OUT_DIR / "best_cover.json").read_text())
        snow_c = cover_payload["snow"]
        scores_c = cover_payload["scores"]
        fit_c = float(cover_payload["fitness_cal"])

    if snow_c is not None and scores_c is not None:
        BEST_PARAMS_PATH.write_text(
            f"mf={snow_c['mf']}\nTT={snow_c['tt']}\nk_ros={snow_c['k_ros']}\n"
            f"et_scale={snow_c['et_scale']}\nmodel=cover_hrus\n"
            f"cal_nse={scores_c['cal']['nse']:.4f}\n"
            f"cal_nash_log={scores_c['cal']['nash_log']:.4f}\n"
            f"cal_bias={scores_c['cal']['bias']:.4f}\n"
            f"val_nse={scores_c['val']['nse']:.4f}\n"
            f"val_nash_log={scores_c['val']['nash_log']:.4f}\n"
            f"val_bias={scores_c['val']['bias']:.4f}\n"
            f"most_sensitive=see_calibration/\n"
            f"hru_params_file=calibration/best_cover.json\n"
        )

    print("\n========== SUMMARY ==========")
    rows: list[tuple[str, dict, float]] = []
    if scores_l is not None and fit_l is not None:
        rows.append(("lumped", scores_l, fit_l))
    elif (OUT_DIR / "best_lumped.json").exists():
        payload = json.loads((OUT_DIR / "best_lumped.json").read_text())
        rows.append(("lumped", payload["scores"], float(payload["fitness_cal"])))
    if scores_c is not None and fit_c is not None:
        rows.append(("cover", scores_c, fit_c))
    if scores_b is not None and fit_b is not None:
        rows.append(("bands", scores_b, fit_b))
    for name, scores, fit in rows:
        print(
            f"{name:7s}  fitness={fit:.3f}  "
            f"cal NSE={scores['cal']['nse']:.3f} NL={scores['cal']['nash_log']:.3f} "
            f"bias={scores['cal']['bias']:+.3f}  |  "
            f"val NSE={scores['val']['nse']:.3f} NL={scores['val']['nash_log']:.3f} "
            f"bias={scores['val']['bias']:+.3f}"
        )
    print(f"\nHand-in params -> {BEST_PARAMS_PATH}")
    print(f"Full JSON -> {OUT_DIR}/")


if __name__ == "__main__":
    main()
