# Print P = Q + ET + ΔS for pathways and HRU × bands.

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EX03 = HERE.parent / "group_ex_03"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EX03))

from elevation import DEFAULT_LAPSE, load_bands  # noqa: E402
from hru_model import (  # noqa: E402
    DEFAULT_HRU_PARAMS,
    DEFAULT_MF,
    DEFAULT_TT,
    LUMPED_PEAK_PARAMS,
    simulate_cover_elevation,
)
from landcover import load_hru_weights  # noqa: E402
from load import find_data_root, load_camels  # noqa: E402
from pathways import simulate  # noqa: E402
from snow_ros import DEFAULT_K_ROS  # noqa: E402
from water_balance import format_line, summarise  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Water-balance check")
    parser.add_argument("--gauge", type=int, default=2303)
    parser.add_argument("--start", default="2010-01-01")
    parser.add_argument("--end", default="2020-12-31")
    parser.add_argument("--k-ros", type=float, default=DEFAULT_K_ROS)
    args = parser.parse_args()

    root = find_data_root(HERE)
    camels = load_camels(
        root / "timeseries" / "observation_based" / f"CAMELS_CH_obs_based_{args.gauge}.csv",
        root / "timeseries" / "simulation_based" / f"CAMELS_CH_sim_based_{args.gauge}.csv",
    )
    period = camels.loc[
        (camels["date"] >= args.start) & (camels["date"] <= args.end)
    ].copy()
    precip = period["P"].tolist()
    temperature = period["T"].tolist()
    pet = period["PET"].tolist()

    p = LUMPED_PEAK_PARAMS
    pathways = simulate(
        precip,
        temperature,
        pet,
        imax=2.0,
        mf=p["mf"],
        tt=p["tt"],
        k=p["k"],
        smax=p["smax"],
        k_fast=1.0,
        k_gw=p["k_gw"],
        f_gw=p["f_gw"],
        direct_overflow=True,
        k_ros=args.k_ros,
    )
    print(f"pathways  ({args.start} → {args.end})")
    print(" ", format_line(summarise(precip, pathways)))

    weights = load_hru_weights(
        root / "static_attributes" / "CAMELS_CH_landcover_attributes.csv",
        args.gauge,
    )
    bands, z_ref = load_bands(
        root / "static_attributes" / "CAMELS_CH_topographic_attributes.csv",
        args.gauge,
    )
    hru = simulate_cover_elevation(
        precip,
        temperature,
        pet,
        weights,
        DEFAULT_HRU_PARAMS,
        bands,
        z_ref,
        lapse=DEFAULT_LAPSE,
        mf=DEFAULT_MF,
        tt=DEFAULT_TT,
        k_ros=args.k_ros,
    )
    print(f"hru_bands ({args.start} → {args.end})")
    print(" ", format_line(summarise(precip, hru)))


if __name__ == "__main__":
    main()
