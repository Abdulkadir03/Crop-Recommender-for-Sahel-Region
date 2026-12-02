"""Loading of the shipped artefacts. Everything is loaded once and handed to Recommender."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .config import default_artifacts_dir, default_data_dir, load_model_config
from .recommend import Recommender

RELEASE_HINT = ("Download the models and lookup from the GitHub Release into the artifacts directory "
                "(default: <repo>/models), or set SAHEL_ARTIFACTS_DIR / SAHEL_DATA_DIR.")


def load_recommender(data_dir=None, artifacts_dir=None) -> Recommender:
    data_dir = Path(data_dir or default_data_dir())
    art = Path(artifacts_dir or default_artifacts_dir())
    config = load_model_config(data_dir / "training_config.json")
    needed = [data_dir / "training_config.json", data_dir / "ecocrop_flags.json", data_dir / "reference.json",
              art / "grid_lookup.parquet"] + [art / "lgb_env_models" / f"{c}.txt" for c in config.crops]
    missing = [str(p) for p in needed if not p.exists()]
    if missing:
        raise FileNotFoundError("Missing files:\n  " + "\n  ".join(missing) + "\n" + RELEASE_HINT)
    import lightgbm as lgb                      # imported here so tests need not install it
    models = {c: lgb.Booster(model_file=str(art / "lgb_env_models" / f"{c}.txt")) for c in config.crops}
    db = art / "knowledge.db"
    return Recommender(lookup=pd.read_parquet(art / "grid_lookup.parquet"), models=models,
                       flags=json.load(open(data_dir / "ecocrop_flags.json")),
                       reference=json.load(open(data_dir / "reference.json")),
                       config=config, db_path=db if db.exists() else None)
