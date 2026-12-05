"""
Shared constants for Exercise 4 (periods, defaults, calibration grid).

Callers pass gauge ids and paths into loaders — nothing here opens files.
"""

from __future__ import annotations

from paths import HERE

# Default catchment (Thur at Jonschwil-Mühlau).
GAUGE = 2303

WARM_START = "1981-01-01"
WARM_END = "1982-12-31"
CAL_START = "1983-01-01"
CAL_END = "2009-12-31"
VAL_START = "2010-01-01"
VAL_END = "2020-12-31"

# Snow + ROS + soil-ET defaults when best_params.txt is missing.
DEFAULT_PARAMS = dict(mf=1.0, tt=0.5, k_ros=0.2, et_scale=1.0)

# Cover soil params stay on DEFAULT_HRU_PARAMS; calibrate these.
MF_VALUES = [1.0, 1.5, 2.0]
TT_VALUES = [0.0, 0.5, 1.0]
K_ROS_VALUES = [0.0, 0.1, 0.2, 0.35]
ET_SCALE_VALUES = [1.0, 1.5, 2.0]

BEST_PARAMS_PATH = HERE / "best_params.txt"
FIGURES_DIR = HERE / "figures"
