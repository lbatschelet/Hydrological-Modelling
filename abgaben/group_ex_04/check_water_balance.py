"""
Exercise 4 — water-balance check: ΣP = ΣQ + ΣET + ΔS.
"""

from __future__ import annotations

import argparse

from paths import HERE, ensure_import_paths

ensure_import_paths()

from config import GAUGE, VAL_END, VAL_START  # noqa: E402
from data import load_forcing, load_spatial, slice_dates  # noqa: E402
from load import find_data_root  # noqa: E402
from run_model import (  # noqa: E402
    BANDS_PARAMS_PATH,
    COVER_PARAMS_PATH,
    load_hru_params,
    load_snow_params,
    simulate_hru_bands,
    simulate_hru_cover,
)
from water_balance import format_line, summarise  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Ex4 water-balance check")
    parser.add_argument("--start", default=VAL_START)
    parser.add_argument("--end", default=VAL_END)
    parser.add_argument("--gauge", type=int, default=GAUGE)
    args = parser.parse_args()

    root = find_data_root(HERE)
    weights, bands, z_ref = load_spatial(root, args.gauge)
    period = slice_dates(load_forcing(root, args.gauge), args.start, args.end)
    failed = False

    for label, path, use_bands in (
        ("Cover HRUs", COVER_PARAMS_PATH, False),
        ("Cover × bands", BANDS_PARAMS_PATH, True),
    ):
        if not path.exists():
            print(f"Skip {label}: missing {path.name}")
            continue
        snow = load_snow_params(path)
        hru = load_hru_params(path)
        if use_bands:
            result = simulate_hru_bands(
                period,
                weights=weights,
                bands=bands,
                z_ref=z_ref,
                mf=snow["mf"],
                tt=snow["tt"],
                k_ros=snow["k_ros"],
                et_scale=snow["et_scale"],
                hru_params=hru,
            )
        else:
            result = simulate_hru_cover(
                period,
                weights=weights,
                mf=snow["mf"],
                tt=snow["tt"],
                k_ros=snow["k_ros"],
                et_scale=snow["et_scale"],
                hru_params=hru,
            )
        summary = summarise(period["P"].tolist(), result)
        print(
            f"{label}  ({args.start} → {args.end})  "
            f"mf={snow['mf']:.3g} TT={snow['tt']:.3g} "
            f"k_ros={snow['k_ros']:.3g} et_scale={snow['et_scale']:.3g}"
        )
        print(" ", format_line(summary))
        if not summary["ok"]:
            failed = True

    if failed:
        raise SystemExit("Water balance FAILED")


if __name__ == "__main__":
    main()
