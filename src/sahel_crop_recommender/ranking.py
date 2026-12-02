"""Ranking rule (decision 7): raw predicted share; separate unvalidated 'also well suited' line."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import EASY, MIN_SHARE, RELATIVE_MIN_LIFT, RELATIVE_N, TOP_N


def predict_shares(models: dict, feats: pd.DataFrame, crops, env) -> np.ndarray:
    """feats: rows with the environment columns (NaN allowed). Returns shares, shape (n, n_crops)."""
    X = feats.reindex(columns=list(env))
    return np.column_stack([np.asarray(models[c].predict(X), dtype="float64") for c in crops])


def top_crops(shares: np.ndarray, crops, top_n: int = TOP_N, min_share: float = MIN_SHARE):
    """Return (listed, top_idx). Listed crops are the top_n with share >= min_share, ranked from 1."""
    order = np.argsort(-shares, kind="stable")
    top_idx = [int(j) for j in order[:top_n]]
    listed = [(r, crops[j], float(shares[j])) for r, j in
              enumerate([j for j in top_idx if shares[j] >= min_share], 1)]
    return listed, set(top_idx)


def also_well_suited(shares, mean_share, crops, top_idx, rare=None,
                     min_lift: float = RELATIVE_MIN_LIFT, n: int = RELATIVE_N):
    """Rare crops outside the top list at >= min_lift times their mean share (at most n)."""
    rare = set(rare if rare is not None else [c for c in crops if c not in EASY])
    lift = shares / mean_share
    return [(crops[j], float(lift[j])) for j in np.argsort(-lift, kind="stable")
            if j not in top_idx and crops[j] in rare and lift[j] >= min_lift][:n]
