"""Soil flowerpot: holds water, evaporates, drains and overflows."""

from __future__ import annotations


def et_from_storage(
    storage: float,
    smax: float,
    pet: float,
    *,
    et_scale: float = 1.0,
) -> float:
    """
    Demand-limited soil ET: et_scale * PET * sqrt(S/Smax).

    @param storage  soil water [mm]
    @param smax     capacity [mm]
    @param pet      remaining PET after interception [mm/d]
    @param et_scale multiplier (>1 raises ET toward CAMELS et_sim)
    @return potential soil ET before availability cap [mm/d]
    """
    if storage <= 0 or smax <= 0 or pet <= 0 or et_scale <= 0:
        return 0.0
    return et_scale * pet * (storage / smax) ** 0.5


def soil_step(
    storage: float,
    inflow: float,
    k: float,
    smax: float,
    pet: float,
    *,
    et_scale: float = 1.0,
) -> tuple[float, float, float, float]:
    """
    One soil step: drain, evaporate, then overflow above Smax.

    @return soil, ET, overflow, drainage
    """
    drainage = k * storage
    updated = storage + inflow - drainage
    et = min(et_from_storage(storage, smax, pet, et_scale=et_scale), max(updated, 0.0))
    updated -= et
    overflow = max(updated - smax, 0.0)
    updated = min(max(updated, 0.0), smax)
    return updated, et, overflow, drainage
