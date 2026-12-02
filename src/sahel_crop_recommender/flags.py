"""EcoCrop feasibility flags (decision 3): warnings shown apart from the ranking, never a score."""
from __future__ import annotations

import pandas as pd

from .config import FEATURE_OF, LABEL, UNIT


def ecocrop_flags(feats: dict, crop: str, flags: dict, water_access: bool = False) -> list:
    """Warnings for one crop (empty list = no flag).

    `flags` is the parsed ecocrop_flags.json. Rice drops its rainfall limit when water access is
    declared; without it, rice below 1,000 mm gets an irrigation warning. The yams note is added
    only after its rainfall flag fires.
    """
    f = flags["crops"][crop]
    out: list = []
    for var, lim in f["terms"].items():
        if var == "rainfall" and crop == "rice" and water_access:
            continue
        x = feats.get(FEATURE_OF[var])
        if x is None or pd.isna(x):
            continue
        if x < lim["abs_min"]:
            out.append(f"{LABEL[var]} ({x:.1f}{UNIT[var]}) is below the EcoCrop minimum "
                       f"({lim['abs_min']:.1f}{UNIT[var]})")
        elif x > lim["abs_max"]:
            out.append(f"{LABEL[var]} ({x:.1f}{UNIT[var]}) is above the EcoCrop maximum "
                       f"({lim['abs_max']:.1f}{UNIT[var]})")
    if crop == "rice" and not water_access and "rainfall" in f["terms"]:
        x = feats.get("chirps_annual_mean")
        if x is not None and not pd.isna(x) and x < 1000 and not any("rainfall" in w for w in out):
            out.append("rice normally needs irrigation or floodplain water where rainfall is below 1,000 mm")
    if crop == "yams" and f.get("note") and any("rainfall" in w for w in out):
        out.append(f["note"])
    return out
