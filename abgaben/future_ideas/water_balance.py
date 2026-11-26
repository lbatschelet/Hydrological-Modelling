"""Catchment water-balance check: P = Q + ET + ΔS."""

from __future__ import annotations

STORE_KEYS = ("interception", "swe", "soil", "fast", "groundwater")


def total_storage(result: dict, index: int = -1) -> float:
    """Sum of store depths [mm] at one time index (default: last day)."""
    return float(sum(result[key][index] for key in STORE_KEYS))


def summarise(
    precip: list[float],
    result: dict,
    *,
    start_storage: float = 0.0,
    tol: float = 1e-6,
) -> dict[str, float | bool]:
    """
    Period balance using end-of-day stores from ``pathways.simulate``.

    residual = ΣP − ΣQ − ΣET − (S_end − S_start). Should be ~0.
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
    return (
        f"P={summary['P']:.3f}  Q={summary['Q']:.3f}  ET={summary['ET']:.3f}  "
        f"dS={summary['dS']:.3f}  residual={summary['residual']:.6f}  "
        f"{'OK' if summary['ok'] else 'FAIL'}"
    )
