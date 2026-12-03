"""Build and validate knowledge.db from the notebook 06 outputs (cells 15 and 16 as a module).

Inputs: crop_requirements.parquet, crop_nutrition_long.parquet and the WAFCT Excel (food names).
The schema is read from docs/schema.sql. The database is never committed (FAO licences).
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

from .config import NOT_FOOD, crop_name, default_data_dir, repo_root

WAFCT_SHEET = "03 NV_sum_39 (per 100g EP)"
SOURCES = [
    {"source_id": "wafct2019", "title": "FAO/INFOODS Food Composition Table for Western Africa (2019)",
     "publisher": "FAO/INFOODS", "year": 2019, "url": "https://openknowledge.fao.org/handle/20.500.14283/ca7779b",
     "licence": "CC BY-NC-SA 3.0 IGO", "accessed": "2026-11-03"},
    {"source_id": "ecocrop", "title": "FAO EcoCrop database (EcoCrop_DB.csv, retrieved via OpenCLIM/ecocrop v1.0)",
     "publisher": "FAO", "year": None, "url": "https://doi.org/10.5281/zenodo.10845193",
     "licence": "FAO terms (to verify)", "accessed": "2026-11-03"},
]
VARS = {"temperature": ("tmin", "topmn", "topmx", "tmax", "degC"),
        "rainfall": ("rmin", "ropmn", "ropmx", "rmax", "mm"),
        "ph": ("phmin", "phopmn", "phopmx", "phmax", "pH")}
PROPS = {"salinity": ("sal", "salr"), "texture": ("text", "textr"), "drainage": ("dra", "drar"),
         "fertility": ("fer", "ferr"), "depth": ("dep", "depr")}
FLAGS = ("value", "estimated", "trace", "missing")


def nutrient_key(component: str, tag) -> str:
    t = str(tag).strip()
    if t in ("nan", "None", "") and component.startswith("Sodium"):
        return "NA"                                   # pandas reads the tag "NA" as missing
    if t == "ENERC":
        return "ENERC_kJ" if "(kJ)" in component else "ENERC_kcal"
    return t


def load_food_names(wafct_xlsx) -> pd.DataFrame:
    n = pd.read_excel(wafct_xlsx, sheet_name=WAFCT_SHEET, header=None, usecols=[0, 1, 2]).iloc[3:]
    n.columns = ["food_id", "name_en", "name_fr"]
    return n


def build_tables(req: pd.DataFrame, nut: pd.DataFrame, names: pd.DataFrame, crops) -> dict:
    """req: crop_requirements; nut: crop_nutrition_long; names: food_id, name_en, name_fr."""
    crops = list(crops)
    source = pd.DataFrame(SOURCES)

    crop = pd.DataFrame({"crop_id": crops, "name_en": [crop_name(c) for c in crops]})
    crop = crop.merge(req[["crop", "ecocrop_name", "ecocrop_code"]].rename(
        columns={"crop": "crop_id", "ecocrop_name": "scientific_name"}), on="crop_id", how="left")
    crop["ecocrop_code"] = crop.ecocrop_code.map(lambda x: None if pd.isna(x) else str(int(x)))
    crop["spam_code"] = crop.crop_id
    crop["is_food_staple"] = (~crop.crop_id.isin(NOT_FOOD)).astype(int)

    okn = nut[(nut.status == "ok") & (nut.tag != "EDIBLE1")].copy()
    food = names[names.food_id.isin(okn.food_code.unique())].drop_duplicates("food_id").copy()
    food["source_id"], food["basis"] = "wafct2019", "per 100 g edible portion"
    crop_food = okn[["crop", "food_code"]].drop_duplicates().rename(
        columns={"crop": "crop_id", "food_code": "food_id"})
    crop_food["rationale"] = "raw commodity entry chosen as the representative food (notebook 06)"

    okn["nutrient_id"] = [nutrient_key(c, t) for c, t in zip(okn.component, okn.tag)]
    nutrient = okn[["nutrient_id", "component", "unit"]].drop_duplicates("nutrient_id").rename(
        columns={"component": "name_en"})
    nutrient["name_en"] = (nutrient.name_en.str.replace(r"\s*\((?:kJ|kcal|g|mg|mcg)\)\s*$", "", regex=True)
                           .str.replace(r"\s+", " ", regex=True).str.strip())
    fn = okn[["food_code", "nutrient_id", "value", "flag"]].rename(columns={"food_code": "food_id"})
    fn["source_id"] = "wafct2019"
    fn = fn[fn.flag.isin(FLAGS)].drop_duplicates(["food_id", "nutrient_id"])

    rows = []
    for _, r in req.iterrows():
        for v, (a, b, c_, d_, u) in VARS.items():
            rows.append({"crop_id": r.crop, "variable": v, "abs_min": r[a], "opt_min": r[b], "opt_max": r[c_],
                         "abs_max": r[d_], "unit": u, "source_id": "ecocrop"})
        rows.append({"crop_id": r.crop, "variable": "cycle", "abs_min": r["gmin"], "opt_min": None,
                     "opt_max": None, "abs_max": r["gmax"], "unit": "days", "source_id": "ecocrop"})
    crop_requirement = pd.DataFrame(rows)
    crop_soil_class = pd.DataFrame([{"crop_id": r.crop, "property": p, "optimal": r[o], "absolute": r[a],
                                     "source_id": "ecocrop"}
                                    for _, r in req.iterrows() for p, (o, a) in PROPS.items() if o in req.columns])
    return {"source": source, "crop": crop, "food": food, "crop_food": crop_food, "nutrient": nutrient,
            "food_nutrient": fn, "crop_requirement": crop_requirement, "crop_soil_class": crop_soil_class}


def write_db(tables: dict, schema_sql: str, db_path) -> None:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(str(db_path))
    try:
        con.executescript(schema_sql)
        for name in ("source", "crop", "food", "crop_food", "nutrient", "food_nutrient",
                     "crop_requirement", "crop_soil_class"):       # parents before children
            tables[name].to_sql(name, con, if_exists="append", index=False)
        con.commit()
    finally:
        con.close()


def validate_db(db_path) -> list:
    """Return a list of problems (empty = clean): foreign keys, ordered ranges, energy and proximate checks."""
    con = sqlite3.connect(str(db_path))
    con.execute("PRAGMA foreign_keys = ON")
    problems = []
    try:
        fk = con.execute("PRAGMA foreign_key_check").fetchall()
        if fk:
            problems.append(f"{len(fk)} foreign key violation(s)")
        bad = con.execute("""SELECT crop_id, variable FROM crop_requirement
            WHERE abs_min > opt_min OR opt_min > opt_max OR opt_max > abs_max OR abs_min > abs_max""").fetchall()
        if bad:
            problems.append(f"requirement ranges out of order: {bad}")
        w = pd.read_sql("SELECT food_id, nutrient_id, value FROM food_nutrient", con).pivot(
            index="food_id", columns="nutrient_id", values="value")
        if {"ENERC_kJ", "ENERC_kcal"} <= set(w.columns):
            ratio = w["ENERC_kJ"] / w["ENERC_kcal"]
            off = ratio[(ratio < 4.0) | (ratio > 4.4)].index.tolist()
            if off:
                problems.append(f"energy kJ/kcal outside 4.0-4.4: {off}")
        prox = ["WATER", "PROTCNT", "FAT", "CHOAVLDF", "FIBTG", "ASH"]
        if set(prox) <= set(w.columns):
            tot = w[prox].sum(axis=1)
            off = {k: round(float(v), 1) for k, v in tot[(tot < 97) | (tot > 103)].items()}
            if off:
                problems.append(f"proximates outside 97-103 g per 100 g: {off}")
    finally:
        con.close()
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="sahel-build-db", description="Build knowledge.db from notebook 06 outputs.")
    ap.add_argument("--requirements", required=True, help="crop_requirements.parquet")
    ap.add_argument("--nutrition", required=True, help="crop_nutrition_long.parquet")
    ap.add_argument("--wafct-xlsx", required=True, help="WAFCT_2019.xlsx (food names)")
    ap.add_argument("--config", default=str(default_data_dir() / "training_config.json"))
    ap.add_argument("--schema", default=str(repo_root() / "docs" / "schema.sql"))
    ap.add_argument("--out", default=str(repo_root() / "models" / "knowledge.db"))
    a = ap.parse_args(argv)
    try:
        crops = json.load(open(a.config))["crops"]
        tables = build_tables(pd.read_parquet(a.requirements), pd.read_parquet(a.nutrition),
                              load_food_names(a.wafct_xlsx), crops)
        write_db(tables, Path(a.schema).read_text(encoding="utf-8"), a.out)
    except (OSError, KeyError, ValueError, sqlite3.Error) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print({k: len(v) for k, v in tables.items()})
    problems = validate_db(a.out)
    print("Validation:", "clean" if not problems else problems)
    print("Written to", a.out)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
