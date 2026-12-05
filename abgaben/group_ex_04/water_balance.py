"""
Catchment water-balance check: P = Q + ET + ΔS.

Stores counted in ΔS: interception, SWE, soil, fast, groundwater.
"""

from __future__ import annotations

STORE_KEYS = ("interception", "swe", "soil", "fast", "groundwater")


def total_storage(result: dict, index: int = -1) -> float:
    """
    Sum of store depths [mm] at one time index.

    @param result model output with store time series
    @param index  time index (default: last day)
    @return total storage [mm]
    """
    return float(sum(result[key][index] for key in STORE_KEYS))


def summarise(
    precip: list[float],
    result: dict,
    *,
    start_storage: float = 0.0,
    tol: float = 1e-6,
) -> dict[str, float | bool]:
    """
    Period balance using end-of-day stores.

    residual = ΣP − ΣQ − ΣET − (S_end − S_start). Should be ~0.

    @param precip         daily precipitation [mm]
    @param result         model dict with Q, ET and store series
    @param start_storage  storage at the start of the period [mm]
    @param tol            absolute residual tolerance for ok=True
    @return dict with P, Q, ET, dS, residual, ok
    """
    p = float(sum(precip))
    q = float(sum(result["Q"]))
    et = float(sum(result["ET"]))
    d_s = total_storage(result) - start_storage
    residual = p - q - et - d_s
    return {
        "P": p,
        "Q": q,
        "ET": et,
        "dS": d_s,
        "residual": residual,
        "ok": abs(residual) <= tol,
    }


def format_line(summary: dict[str, float | bool]) -> str:
    """
    Human-readable one-liner for the console.

    @param summary output of summarise()
    @return formatted balance line
    """
    return (
        f"P={summary['P']:.3f}  Q={summary['Q']:.3f}  ET={summary['ET']:.3f}  "
        f"dS={summary['dS']:.3f}  residual={summary['residual']:.6f}  "
        f"{'OK' if summary['ok'] else 'FAIL'}"
    )
