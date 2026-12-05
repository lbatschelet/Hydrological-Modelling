"""
Exercise 4 performance metrics: NSE, Nash-Log, Bias.
"""

from __future__ import annotations

import numpy as np

_LOG_FLOOR = 0.01


def nse(obs: np.ndarray, sim: np.ndarray) -> float:
    """
    Nash–Sutcliffe efficiency.

    @param obs observed series
    @param sim modelled series
    @return NSE (−∞ … 1)
    """
    return 1.0 - float(np.sum((obs - sim) ** 2) / np.sum((obs - obs.mean()) ** 2))


def nash_log(obs: np.ndarray, sim: np.ndarray) -> float:
    """
    NSE on log-transformed flows (low-flow emphasis).

    @param obs observed series
    @param sim modelled series
    @return Nash-Log
    """
    zo = np.log(np.maximum(obs, _LOG_FLOOR))
    zs = np.log(np.maximum(sim, _LOG_FLOOR))
    return 1.0 - float(np.sum((zo - zs) ** 2) / np.sum((zo - zo.mean()) ** 2))


def bias(obs: np.ndarray, sim: np.ndarray) -> float:
    """
    Relative bias (Σobs − Σsim) / Σobs.

    @param obs observed series
    @param sim modelled series
    @return bias; positive means the model is too dry
    """
    return float((obs - sim).sum() / obs.sum())


def score(obs, sim) -> dict[str, float]:
    """
    Bundle NSE, Nash-Log and bias.

    @param obs observed series (array-like)
    @param sim modelled series (array-like)
    @return dict with nse, nash_log, bias
    """
    o = np.asarray(obs, dtype=float)
    s = np.asarray(sim, dtype=float)
    return {"nse": nse(o, s), "nash_log": nash_log(o, s), "bias": bias(o, s)}
