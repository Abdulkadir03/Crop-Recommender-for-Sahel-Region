"""Feature overrides. Rainfall totals move together; other correlated features stay fixed (what-ifs)."""
from __future__ import annotations

import pandas as pd

from .config import RAIN_TOTALS


def apply_overrides(features: dict, overrides: dict | None, env=None) -> dict:
    out = dict(features)
    ov = dict(overrides or {})
    if env is not None:
        unknown = sorted(set(ov) - set(env))
        if unknown:
            raise ValueError(f"unknown override feature(s): {unknown}")
    hit = [k for k in RAIN_TOTALS if k in ov]
    if hit:
        base = features.get(hit[0])
        if base is not None and not pd.isna(base) and base > 0:
            ratio = ov[hit[0]] / base
            for r in RAIN_TOTALS:
                if r not in ov and features.get(r) is not None:
                    out[r] = features[r] * ratio
    out.update(ov)
    return out
