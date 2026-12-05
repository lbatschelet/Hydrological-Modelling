"""
Load CAMELS forcing and spatial attributes for Exercise 4.

All paths are built from a data-root and gauge id passed by the caller (DIP).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from elevation import ElevBand, load_bands
from landcover import load_hru_weights
from load import load_camels, load_gauge


def _obs_sim_paths(data_root: Path, gauge_id: int) -> tuple[Path, Path]:
    obs = (
        data_root
        / "timeseries"
        / "observation_based"
        / f"CAMELS_CH_obs_based_{gauge_id}.csv"
    )
    sim = (
        data_root
        / "timeseries"
        / "simulation_based"
        / f"CAMELS_CH_sim_based_{gauge_id}.csv"
    )
    return obs, sim


def load_forcing(data_root: Path, gauge_id: int) -> pd.DataFrame:
    """
    Load catchment-mean P, T, Q, PET for one gauge.

    @param data_root CAMELS-CH root (contains timeseries/)
    @param gauge_id  CAMELS gauge id
    @return DataFrame with columns date, P, T, Q, PET
    """
    obs, sim = _obs_sim_paths(data_root, gauge_id)
    return load_camels(obs, sim)


def load_camels_benchmark(data_root: Path, gauge_id: int) -> pd.DataFrame:
    """
    CAMELS simulation-based fluxes for comparison (not used as forcing).

    Columns: date, Q_sim, PET, ET_sim [mm/d].
    """
    _, sim_path = _obs_sim_paths(data_root, gauge_id)
    raw = pd.read_csv(sim_path, parse_dates=["date"])
    return raw.rename(
        columns={
            "discharge_spec_sim(mm/d)": "Q_sim",
            "pet_sim(mm/d)": "PET",
            "et_sim(mm/d)": "ET_sim",
        }
    )[["date", "Q_sim", "PET", "ET_sim"]]


def load_spatial(
    data_root: Path, gauge_id: int
) -> tuple[dict[str, float], list[ElevBand], float]:
    """
    Load cover HRU weights and elevation bands for one gauge.

    @param data_root CAMELS-CH root (contains static_attributes/)
    @param gauge_id  CAMELS gauge id
    @return (cover_weights, elev_bands, z_ref_m)
    """
    weights = load_hru_weights(
        data_root / "static_attributes" / "CAMELS_CH_landcover_attributes.csv",
        gauge_id,
    )
    bands, z_ref = load_bands(
        data_root / "static_attributes" / "CAMELS_CH_topographic_attributes.csv",
        gauge_id,
    )
    return weights, bands, z_ref


def load_gauge_names(data_root: Path, gauge_id: int) -> tuple[str, str]:
    """
    River and gauge name for plot titles.

    @param data_root CAMELS-CH root
    @param gauge_id  CAMELS gauge id
    @return (water_body_name, gauge_name)
    """
    return load_gauge(
        data_root / "static_attributes" / "CAMELS_CH_topographic_attributes.csv",
        gauge_id,
    )


def slice_dates(frame: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    """
    Inclusive date window on a frame with a ``date`` column.

    @param frame forcing / result table
    @param start ISO date string
    @param end   ISO date string
    @return filtered copy
    """
    return frame.loc[(frame["date"] >= start) & (frame["date"] <= end)].copy()
