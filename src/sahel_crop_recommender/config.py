"""Constants and path helpers shared by all modules.

Values follow the standing decisions: ranking rule w = 0 (7), EcoCrop flags (3),
SHAP presentation (4), in-grid caveat (8), nutrition (9).
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

# ---- ranking (decision 7) ----
EASY = ("sorg", "pmil", "cowp", "grou", "maiz")   # the five most common crops
TOP_N = 5
MIN_SHARE = 0.02                 # a listed crop needs a predicted share of at least this
RELATIVE_MIN_LIFT = 2.0          # "also well suited": at least 2x the crop's mean share
RELATIVE_N = 2                   # ... at most 2 crops; unvalidated, shown apart from the ranking
RANKING_RULE = "raw predicted share of harvested area (w = 0)"

# ---- location lookup (decision 8) ----
IN_GRID_KM = 10.0
IN_GRID_CAVEAT = (
    "Inside the study grid the models were fitted on this location, so the ranking partly reflects SPAM "
    "itself (e.g. an extreme SPAM share is reproduced more strongly than out-of-fold predictions). "
    "Validated skill refers to out-of-fold predictions. Overrides and unseen conditions are genuine predictions."
)
RAIN_TOTALS = ("chirps_annual_mean", "chirps_annual_p10", "chirps_jjas_mean",
               "chirps_annual_recent", "era5_precip_annual")

# ---- EcoCrop flags (decision 3) ----
FEATURE_OF = {"temperature": "temp_mean", "rainfall": "chirps_annual_mean", "ph": "phh2o_top"}
LABEL = {"temperature": "mean temperature", "rainfall": "annual rainfall", "ph": "topsoil pH"}
UNIT = {"temperature": " °C", "rainfall": " mm", "ph": ""}

# ---- SHAP reasons (decision 4) ----
SUPPRESS = frozenset({"chirps_trend_mm_per_yr", "chirps_recent_anom_pct"})
WEAK = frozenset({"sugc", "yams", "swpo", "rice"})
RHO_MIN = 0.5
MAX_FEATS = 3

# ---- nutrition (decision 9) ----
KEY_NUTRIENTS = {"ENERC_kcal": "Energy", "PROTCNT": "Protein", "FAT": "Fat", "CHOAVLDF": "Carbohydrate",
                 "FIBTG": "Fibre", "CA": "Calcium", "FE": "Iron", "ZN": "Zinc",
                 "VITA_RAE": "Vitamin A (RAE)", "VITC": "Vitamin C", "FOL": "Folate"}
NOT_FOOD = frozenset({"cott", "sugc"})


CROP_NAMES = {"sorg": "Sorghum", "pmil": "Pearl millet", "cowp": "Cowpea", "grou": "Groundnut",
              "maiz": "Maize", "rice": "Rice", "cass": "Cassava", "cott": "Cotton", "yams": "Yams",
              "sesa": "Sesame", "onio": "Onion", "soyb": "Soybean", "toma": "Tomato",
              "bean": "Dry bean", "swpo": "Sweet potato", "sugc": "Sugarcane"}


def crop_name(code: str) -> str:
    return CROP_NAMES.get(code, code)


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def default_data_dir() -> Path:
    """Small committed files: training_config.json, ecocrop_flags.json, reference.json."""
    return Path(os.environ.get("SAHEL_DATA_DIR", repo_root() / "data"))


def default_artifacts_dir() -> Path:
    """Release downloads: grid_lookup.parquet, lgb_env_models/, optional knowledge.db."""
    return Path(os.environ.get("SAHEL_ARTIFACTS_DIR", repo_root() / "models"))


@dataclass(frozen=True)
class ModelConfig:
    crops: tuple
    env: tuple
    families: dict = field(default_factory=dict)     # feature -> family (climate, soil, terrain, salinity)

    @property
    def rare(self) -> tuple:
        return tuple(c for c in self.crops if c not in EASY)


def load_model_config(path) -> ModelConfig:
    cfg = json.load(open(path))
    g = cfg["groups"]
    env = g["climate"] + g["soil"] + g["terrain"] + g["salinity"]
    fam = {f: k for k in ("climate", "soil", "terrain", "salinity") for f in g[k]}
    return ModelConfig(crops=tuple(cfg["crops"]), env=tuple(env), families=fam)
