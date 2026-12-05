"""
Read / write calibrated snow + ROS + ET-scale parameters (best_params.txt).
"""

from __future__ import annotations

from pathlib import Path

from config import BEST_PARAMS_PATH, DEFAULT_PARAMS


def read_params(path: Path | None = None) -> dict[str, float]:
    """
    Load mf, TT, k_ros, et_scale from a key=value file (or defaults).

    @param path parameter file; defaults to BEST_PARAMS_PATH
    @return dict with keys mf, tt, k_ros, et_scale
    """
    path = path or BEST_PARAMS_PATH
    if not path.exists():
        return dict(DEFAULT_PARAMS)
    raw: dict[str, str] = {}
    for line in path.read_text().splitlines():
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        raw[key.strip()] = val.strip()
    return dict(
        mf=float(raw.get("mf", DEFAULT_PARAMS["mf"])),
        tt=float(raw.get("TT", DEFAULT_PARAMS["tt"])),
        k_ros=float(raw.get("k_ros", DEFAULT_PARAMS["k_ros"])),
        et_scale=float(raw.get("et_scale", DEFAULT_PARAMS["et_scale"])),
    )


def write_best_params(
    path: Path,
    *,
    mf: float,
    tt: float,
    k_ros: float,
    et_scale: float,
    cal: dict[str, float],
    val: dict[str, float],
    most_sensitive: str,
) -> None:
    """
    Persist the calibrated pick and cal/val scores.
    """
    path.write_text(
        f"mf={mf}\nTT={tt}\nk_ros={k_ros}\net_scale={et_scale}\n"
        f"model=cover_hrus\n"
        f"cal_nse={cal['nse']:.4f}\ncal_nash_log={cal['nash_log']:.4f}\n"
        f"cal_bias={cal['bias']:.4f}\n"
        f"val_nse={val['nse']:.4f}\nval_nash_log={val['nash_log']:.4f}\n"
        f"val_bias={val['bias']:.4f}\n"
        f"most_sensitive={most_sensitive}\n"
    )


def format_scores(m: dict[str, float]) -> str:
    """One-line NSE / Nash-Log / bias for console output."""
    return f"NSE={m['nse']:.3f}  Nash-Log={m['nash_log']:.3f}  bias={m['bias']:+.3f}"
