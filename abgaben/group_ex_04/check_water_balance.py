# Exercise 4: water-balance check ΣP = ΣQ + ΣET + ΔS.

from __future__ import annotations

import argparse
import sys
from pathlib import Path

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
from water_balance import format_line, summarise  # noqa: E402

GAUGE = 2303
DEFAULTS = dict(mf=1.0, tt=0.5, k_ros=0.2)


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


def main() -> None:
    parser = argparse.ArgumentParser(description="Ex4 water-balance check")
    parser.add_argument("--start", default="2010-01-01")
    parser.add_argument("--end", default="2020-12-31")
    args = parser.parse_args()

    params = read_params()
    root = find_data_root(HERE)
    camels = load_camels(
        root / "timeseries" / "observation_based" / f"CAMELS_CH_obs_based_{GAUGE}.csv",
        root / "timeseries" / "simulation_based" / f"CAMELS_CH_sim_based_{GAUGE}.csv",
    )
    period = camels.loc[
        (camels["date"] >= args.start) & (camels["date"] <= args.end)
    ].copy()
    precip = period["P"].tolist()

    weights = load_hru_weights(
        root / "static_attributes" / "CAMELS_CH_landcover_attributes.csv",
        GAUGE,
    )
    bands, z_ref = load_bands(
        root / "static_attributes" / "CAMELS_CH_topographic_attributes.csv",
        GAUGE,
    )
    result = simulate_cover_elevation(
        precip,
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
    summary = summarise(precip, result)
    print(
        f"HRU × bands  ({args.start} → {args.end})  "
        f"mf={params['mf']:g} TT={params['tt']:g} k_ros={params['k_ros']:g}"
    )
    print(" ", format_line(summary))
    if not summary["ok"]:
        raise SystemExit("Water balance FAILED")


if __name__ == "__main__":
    main()
