"""Nutrition card from knowledge.db (decision 9). The SQL lives in one place: QUERY."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from .config import KEY_NUTRIENTS, NOT_FOOD

QUERY = "SELECT nutrient_id, unit, value, flag FROM v_crop_nutrition WHERE crop_id = ?"
BASIS = "per 100 g, raw or dry product (not as eaten)"


def query_crop_nutrients(crop: str, db_path) -> pd.DataFrame:
    con = sqlite3.connect(str(db_path))
    try:
        return pd.read_sql(QUERY, con, params=(crop,))
    finally:
        con.close()


def nutrition_card(crop: str, db_path=None) -> dict:
    if crop in NOT_FOOD:
        return {"crop": crop, "status": "not a food staple", "basis": None, "nutrients": {}}
    if db_path is None or not Path(db_path).exists():
        return {"crop": crop, "status": "knowledge database not available", "basis": None, "nutrients": {}}
    d = query_crop_nutrients(crop, db_path)
    out = {}
    for nid, label in KEY_NUTRIENTS.items():
        r = d[d.nutrient_id == nid]
        if len(r) and pd.notna(r.value.iloc[0]):
            out[label] = {"value": float(r.value.iloc[0]), "unit": r.unit.iloc[0] or "",
                          "estimated": r.flag.iloc[0] == "estimated"}
        else:
            out[label] = None            # shown as "no data", never as zero
    return {"crop": crop, "status": "ok", "basis": BASIS, "nutrients": out}
