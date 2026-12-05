"""
Run the Ex4 cover-HRU model (optional elevation bands) on a forcing frame.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from elevation import DEFAULT_LAPSE, ElevBand
from hru_model import DEFAULT_HRU_PARAMS, HruParams, simulate_cover_elevation, simulate_hrus
from paths import HERE

COVER_PARAMS_PATH = HERE / "calibration" / "best_cover.json"
BANDS_PARAMS_PATH = HERE / "calibration" / "best_bands.json"


def load_hru_params(path: Path | None = None) -> dict[str, HruParams]:
    """
    Load calibrated per-cover soil params, or fall back to defaults.

    @param path JSON from calibrate_all (best_cover.json / best_bands.json)
    """
    path = path or COVER_PARAMS_PATH
    if not path.exists():
        return dict(DEFAULT_HRU_PARAMS)
    raw = json.loads(path.read_text())
    out: dict[str, HruParams] = {}
    for name, vals in raw["hru_params"].items():
        out[name] = HruParams(**vals)
    return out


def load_snow_params(path: Path | None = None) -> dict[str, float]:
    """Snow/ROS/et_scale dict from a calibrate_all JSON."""
    path = path or COVER_PARAMS_PATH
    if not path.exists():
        return dict(mf=1.0, tt=0.5, k_ros=0.1, et_scale=2.0)
    return {k: float(v) for k, v in json.loads(path.read_text())["snow"].items()}


def simulate_hru_cover(
    frame: pd.DataFrame,
    *,
    weights: dict[str, float],
    mf: float,
    tt: float,
    k_ros: float,
    et_scale: float = 1.0,
    hru_params: dict[str, HruParams] | None = None,
) -> dict:
    """
    Simulate 3 cover HRUs on catchment-mean T (no elevation bands).
    """
    return simulate_hrus(
        frame["P"].tolist(),
        frame["T"].tolist(),
        frame["PET"].tolist(),
        weights,
        hru_params or DEFAULT_HRU_PARAMS,
        mf=mf,
        tt=tt,
        k_ros=k_ros,
        et_scale=et_scale,
    )


def simulate_hru_bands(
    frame: pd.DataFrame,
    *,
    weights: dict[str, float],
    bands: list[ElevBand],
    z_ref: float,
    mf: float,
    tt: float,
    k_ros: float,
    et_scale: float = 1.0,
    hru_params: dict[str, HruParams] | None = None,
) -> dict:
    """Simulate cover × elevation for one continuous period."""
    return simulate_cover_elevation(
        frame["P"].tolist(),
        frame["T"].tolist(),
        frame["PET"].tolist(),
        weights,
        hru_params or DEFAULT_HRU_PARAMS,
        bands,
        z_ref,
        lapse=DEFAULT_LAPSE,
        mf=mf,
        tt=tt,
        k_ros=k_ros,
        et_scale=et_scale,
    )


def discharge_series(
    frame: pd.DataFrame,
    *,
    weights: dict[str, float],
    mf: float,
    tt: float,
    k_ros: float,
    et_scale: float = 1.0,
    bands: list[ElevBand] | None = None,
    z_ref: float | None = None,
    hru_params: dict[str, HruParams] | None = None,
) -> pd.Series:
    """
    Modelled discharge aligned to ``frame.index``.

    Without bands/z_ref: cover HRUs only (hand-in default).
    """
    if bands is None or z_ref is None:
        result = simulate_hru_cover(
            frame,
            weights=weights,
            mf=mf,
            tt=tt,
            k_ros=k_ros,
            et_scale=et_scale,
            hru_params=hru_params,
        )
    else:
        result = simulate_hru_bands(
            frame,
            weights=weights,
            bands=bands,
            z_ref=z_ref,
            mf=mf,
            tt=tt,
            k_ros=k_ros,
            et_scale=et_scale,
            hru_params=hru_params,
        )
    return pd.Series(result["Q"], index=frame.index)
