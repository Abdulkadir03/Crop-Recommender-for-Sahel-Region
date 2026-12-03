"""Recommender: assembles ranking, flags, SHAP reasons and nutrition for a location."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import (IN_GRID_CAVEAT, IN_GRID_KM, RAIN_TOTALS, RANKING_RULE, TOP_N, ModelConfig, crop_name)
from .explain import local_explanation
from .glossary import GLOSSARY
from .flags import ecocrop_flags
from .nutrition import nutrition_card
from .overrides import apply_overrides
from .ranking import also_well_suited, predict_shares, top_crops
from .shap_reasons import shap_reasons


class Recommender:
    """All heavy objects are passed in, so tests can use small fixtures and fake models.

    models: {crop: object with .predict(DataFrame)} (lightgbm Booster in production)
    lookup: one row per grid cell: lon, lat, adm0, has_label and the environment features
    flags / reference: parsed ecocrop_flags.json and reference.json (mean_share, shap)
    """

    def __init__(self, lookup: pd.DataFrame, models: dict, flags: dict, reference: dict,
                 config: ModelConfig, db_path=None):
        self.config, self.crops, self.env = config, list(config.crops), list(config.env)
        self.flags, self.reference, self.db_path, self.models = flags, reference, db_path, models
        problems = []
        if set(self.crops) - set(models):
            problems.append(f"models missing for {sorted(set(self.crops) - set(models))}")
        need = set(self.env) | {"lon", "lat", "adm0", "has_label"}
        if need - set(lookup.columns):
            problems.append(f"lookup missing columns {sorted(need - set(lookup.columns))}")
        if set(RAIN_TOTALS) - set(self.env):
            problems.append(f"rainfall totals not in the feature list: {sorted(set(RAIN_TOTALS) - set(self.env))}")
        if set(self.crops) - set(reference["mean_share"]):
            problems.append("reference mean_share does not cover all crops")
        if set(self.crops) - set(reference["shap"]["family_share"]) or \
                set(self.crops) - set(reference["shap"]["top_features"]):
            problems.append("reference shap tables do not cover all crops")
        if set(self.crops) - set(flags["crops"]):
            problems.append("ecocrop flags do not cover all crops")
        if problems:
            raise ValueError("; ".join(problems))
        self._lookup = lookup.reset_index(drop=True)
        self._lon = self._lookup["lon"].to_numpy("float64")
        self._lat = self._lookup["lat"].to_numpy("float64")
        self._mean_share = np.maximum(
            np.array([reference["mean_share"][c] for c in self.crops], dtype="float64"), 1e-6)

    def nearest_cell(self, lon: float, lat: float):
        d = ((self._lon - lon) * np.cos(np.radians(lat))) ** 2 + (self._lat - lat) ** 2
        i = int(np.argmin(d))
        return i, float(np.sqrt(d[i]) * 111)

    def _local(self, crop: str, feats: dict):
        """Per-location explanation from LightGBM's exact SHAP contributions (None if unsupported)."""
        X = pd.DataFrame([feats]).reindex(columns=self.env)
        try:
            contrib = np.asarray(self.models[crop].predict(X, pred_contrib=True))[0]
        except (TypeError, ValueError):
            return None
        return local_explanation(crop_name(crop), feats, contrib, self.env, self.config.families)

    def recommend(self, location=None, features=None, overrides=None, water_access=False,
                  top_n=TOP_N, min_share=None, explain=True) -> dict:
        if features is None and location is None:
            raise ValueError("give a location (lon, lat) or a features dict")
        in_grid = False
        if features is None:
            lon, lat = location
            i, km = self.nearest_cell(lon, lat)
            row = self._lookup.iloc[i]
            has_label = bool(row["has_label"])
            place = {"nearest_cell_km": round(km, 1), "country": row["adm0"],
                     "features_used": "mean of the grid cells in the surrounding ~9 km SPAM pixel"
                     if has_label else "the nearest grid cell (no SPAM pixel)"}
            if km > IN_GRID_KM:
                place["warning"] = ("the nearest grid cell is more than 10 km away; this point may be "
                                    "outside the covered dryland cropland")
            features = {k: float(row[k]) for k in self.env}
            in_grid = km <= IN_GRID_KM and has_label and not overrides
        else:
            place = {"country": None, "features_used": "user-supplied"}

        feats = apply_overrides(features, overrides, self.env)
        shares = predict_shares(self.models, pd.DataFrame([feats]), self.crops, self.env)[0]
        kw = {} if min_share is None else {"min_share": min_share}
        listed, top_idx = top_crops(shares, self.crops, top_n, **kw)

        ranking = [{"rank": r, "crop": c, "crop_name": crop_name(c), "predicted_share": round(s, 3),
                    "flags": ecocrop_flags(feats, c, self.flags, water_access),
                    "local_explanation": self._local(c, feats) if explain else None,
                    "reasons": shap_reasons(c, self.reference["shap"]),
                    "nutrition": nutrition_card(c, self.db_path)} for r, c, s in listed]
        also = [{"crop": c, "crop_name": crop_name(c), "times_typical_share": round(l, 1),
                 "flags": ecocrop_flags(feats, c, self.flags, water_access)}
                for c, l in also_well_suited(shares, self._mean_share, self.crops, top_idx,
                                             rare=self.config.rare)]
        caveats = ["Model output, not local agronomic advice.",
                   "Trained on SPAM 2020, a modelled product; checked against field data only in Niger, "
                   "Nigeria, Burkina Faso, Mali and Senegal.",
                   "The secondary line is not validated on survey data and is shown apart from the ranking."]
        if in_grid:
            caveats.insert(0, IN_GRID_CAVEAT)
        return {"place": place, "in_training_grid": in_grid, "ranking_rule": RANKING_RULE,
                "water_access": water_access, "overrides": dict(overrides or {}),
                "ranking": ranking, "also_well_suited_relative_to_typical": also, "caveats": caveats,
            "glossary": GLOSSARY}
