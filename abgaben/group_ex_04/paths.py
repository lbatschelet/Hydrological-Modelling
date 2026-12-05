"""
Import-path bootstrap for Exercise 4 scripts.

Puts this package, Ex03 (loaders / interception / snow), and the repo root
(plot_style) on ``sys.path`` once.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EX03 = HERE.parent / "group_ex_03"
REPO = HERE.parents[1]


def ensure_import_paths() -> Path:
    """
    Ensure Ex4, Ex03 and repo root are importable.

    @return absolute path of the Ex4 directory (HERE)
    """
    for path in (HERE, EX03, REPO):
        text = str(path)
        if text not in sys.path:
            sys.path.insert(0, text)
    return HERE
