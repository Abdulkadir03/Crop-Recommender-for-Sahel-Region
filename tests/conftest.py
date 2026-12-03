"""Fixtures. No Drive data needed: fake models, a tiny lookup and a database built from docs/schema.sql."""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from sahel_crop_recommender.config import ModelConfig
from sahel_crop_recommender.recommend import Recommender

REPO = Path(__file__).resolve().parents[1]
CROPS = ("sorg", "pmil", "cowp", "grou", "maiz", "rice", "cass", "cott",
         "yams", "sesa", "onio", "soyb", "toma", "bean", "swpo", "sugc")
ENV = ("temp_mean", "phh2o_top", "chirps_annual_mean", "chirps_annual_p10", "chirps_jjas_mean",
       "chirps_annual_recent", "era5_precip_annual", "vpd_mean")

# share = c0 + c1 * rain/1000 (clipped to 0..1); unlisted crops stay at 0.01 (below MIN_SHARE)
COEF = {"sorg": (0.4, -0.1), "pmil": (0.6, -0.6), "cowp": (0.2, 0.0), "grou": (0.15, 0.0),
        "maiz": (0.0, 0.25), "rice": (-0.05, 0.3), "cass": (-0.1, 0.3)}


class FakeModel:
    def __init__(self, c0, c1):
        self.c0, self.c1 = c0, c1

    def predict(self, X, pred_contrib=False):
        rain = X["chirps_annual_mean"].to_numpy(float) / 1000
        if pred_contrib:                      # only rainfall contributes; last column = baseline
            out = np.zeros((len(X), len(X.columns) + 1))
            out[:, list(X.columns).index("chirps_annual_mean")] = self.c1 * (rain - 0.6)
            return out
        return np.clip(self.c0 + self.c1 * rain, 0, 1)


class NoContribModel:
    """A model type without contribution support: explanations must degrade to None, not crash."""
    def __init__(self, inner):
        self.inner = inner

    def predict(self, X):
        return self.inner.predict(X)


def _cell(grid_id, lon, lat, adm0, labelled, rain):
    return {"grid_id": grid_id, "lon": lon, "lat": lat, "adm0": adm0, "has_label": labelled,
            "temp_mean": 29.5, "phh2o_top": 6.2, "chirps_annual_mean": rain, "chirps_annual_p10": rain * 0.7,
            "chirps_jjas_mean": rain * 0.9, "chirps_annual_recent": rain * 0.97,
            "era5_precip_annual": rain * 1.02, "vpd_mean": 2.0}


@pytest.fixture
def crops():
    return CROPS


@pytest.fixture
def config():
    fam = {f: "climate" for f in ENV}
    fam["phh2o_top"] = "soil"
    return ModelConfig(crops=CROPS, env=ENV, families=fam)


@pytest.fixture
def lookup():
    return pd.DataFrame([_cell("maradi", 7.1, 13.5, "Niger", True, 450.0),
                         _cell("kano", 8.5, 12.0, "Nigeria", True, 800.0),
                         _cell("dakar", -17.4, 14.7, "Senegal", False, 500.0)])


@pytest.fixture
def models():
    return {c: FakeModel(*COEF.get(c, (0.01, 0.0))) for c in CROPS}


@pytest.fixture
def flags():
    out = {}
    for c in CROPS:
        terms = {"temperature": {"abs_min": 10.0, "abs_max": 40.0}, "ph": {"abs_min": 4.5, "abs_max": 8.5},
                 "rainfall": {"abs_min": 300.0, "abs_max": 2000.0}}
        note = ""
        if c == "sorg":
            terms["rainfall"]["abs_max"] = 1170.0
        if c == "rice":
            terms["rainfall"]["abs_min"] = 600.0
        if c == "yams":
            terms["rainfall"]["abs_min"] = 800.0
            note = "Rainfall minimum of 800 mm rests on SPAM only; no field pixels to validate it."
        if c in ("onio", "toma", "sugc"):
            del terms["rainfall"]
        out[c] = {"name": c, "terms": terms, "flag_threshold": 0.5, "note": note}
    return {"threshold": 0.5, "crops": out}


@pytest.fixture
def reference():
    top = [{"rank": 1, "feature": "srad_mean", "family": "climate", "mean_abs_shap": 0.5, "rho": 0.8},
           {"rank": 2, "feature": "chirps_trend_mm_per_yr", "family": "climate", "mean_abs_shap": 0.4, "rho": 0.9},
           {"rank": 3, "feature": "elevation", "family": "terrain", "mean_abs_shap": 0.3, "rho": -0.2},
           {"rank": 4, "feature": "phh2o_top", "family": "soil", "mean_abs_shap": 0.2, "rho": -0.7},
           {"rank": 5, "feature": "vpd_mean", "family": "climate", "mean_abs_shap": 0.1, "rho": None}]
    fam = {"climate": 60.0, "soil": 25.0, "terrain": 10.0, "salinity": 5.0}
    mean = {c: 0.05 for c in CROPS}
    mean["cass"] = 0.02
    return {"mean_share": mean,
            "shap": {"family_share": {c: dict(fam) for c in CROPS},
                     "top_features": {c: [dict(r) for r in top] for c in CROPS}}}


@pytest.fixture
def recommender(lookup, models, flags, reference, config):
    return Recommender(lookup, models, flags, reference, config, db_path=None)


@pytest.fixture
def knowledge_db(tmp_path):
    schema = REPO / "docs" / "schema.sql"
    if not schema.exists():
        pytest.skip(f"{schema} not found; the nutrition tests build their database from it")
    path = tmp_path / "knowledge.db"
    con = sqlite3.connect(path)
    con.executescript(schema.read_text())
    con.execute("INSERT INTO source (source_id, title) VALUES ('wafct2019', 'WAFCT')")
    con.execute("INSERT INTO crop (crop_id, name_en) VALUES ('pmil', 'Pearl millet')")
    con.execute("INSERT INTO food (food_id, name_en, source_id) VALUES ('01_017', 'Pearl millet', 'wafct2019')")
    con.execute("INSERT INTO crop_food (crop_id, food_id) VALUES ('pmil', '01_017')")
    for nid, name, unit in [("ENERC_kcal", "Energy", "kcal"), ("PROTCNT", "Protein", "g"), ("FE", "Iron", "mg"),
                            ("ZN", "Zinc", "mg"), ("FAT", "Fat", "g")]:
        con.execute("INSERT INTO nutrient VALUES (?, ?, ?)", (nid, name, unit))
    for nid, val, flag in [("ENERC_kcal", 361.0, "value"), ("PROTCNT", 11.0, "value"), ("FE", None, "missing"),
                           ("ZN", 2.5, "estimated"), ("FAT", None, "trace")]:
        con.execute("INSERT INTO food_nutrient VALUES ('01_017', ?, ?, ?, 'wafct2019')", (nid, val, flag))
    con.commit()
    con.close()
    return path
