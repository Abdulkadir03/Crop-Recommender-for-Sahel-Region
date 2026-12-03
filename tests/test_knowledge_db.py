import sqlite3

import numpy as np
import pandas as pd
import pytest

from conftest import REPO
from sahel_crop_recommender import knowledge_db as kdb
from sahel_crop_recommender.nutrition import nutrition_card

CROPS = ["pmil", "cott"]


@pytest.fixture
def schema_sql():
    p = REPO / "docs" / "schema.sql"
    if not p.exists():
        pytest.skip(f"{p} not found")
    return p.read_text(encoding="utf-8")


def _req():
    rows = []
    for c in CROPS:
        rows.append({"crop": c, "ecocrop_name": f"{c} species", "ecocrop_code": 1234.0, "tmin": 10, "topmn": 25,
                     "topmx": 32, "tmax": 40, "rmin": 300, "ropmn": 400, "ropmx": 800, "rmax": 1200,
                     "phmin": 5, "phopmn": 5.5, "phopmx": 7, "phmax": 8, "gmin": 70, "gmax": 120,
                     "sal": "low", "salr": "med", "text": "light", "textr": "medium", "dra": "good",
                     "drar": "poor", "fer": "low", "ferr": "low", "dep": "deep", "depr": "medium"})
    return pd.DataFrame(rows)


def _nut():
    spec = [("Energy (kcal)", "ENERC", "kcal", 361.0, "value"), ("Energy (kJ)", "ENERC", "kJ", 1510.0, "value"),
            ("Water (g)", "WATER", "g", 12.0, "value"), ("Protein (g)", "PROTCNT", "g", 11.0, "value"),
            ("Fat (g)", "FAT", "g", 5.0, "value"), ("Available carbohydrate (g)", "CHOAVLDF", "g", 68.0, "value"),
            ("Fibre (g)", "FIBTG", "g", 2.0, "value"), ("Ash (g)", "ASH", "g", 2.0, "value"),
            ("Iron (mg)", "FE", "mg", np.nan, "missing"), ("Zinc (mg)", "ZN", "mg", 2.5, "estimated"),
            ("Sodium (mg)", "nan", "mg", 5.0, "value"), ("Edible portion", "EDIBLE1", "", 1.0, "value")]
    rows = [{"crop": "pmil", "food_code": "01_017", "food_name": "Pearl millet", "component": c, "tag": t,
             "unit": u, "value": v, "flag": f, "status": "ok"} for c, t, u, v, f in spec]
    rows.append({"crop": "cott", "food_code": None, "status": "no food entry"})
    return pd.DataFrame(rows)


NAMES = pd.DataFrame({"food_id": ["01_017", "01_018"], "name_en": ["Pearl millet", "Other"],
                      "name_fr": ["Millet", "Autre"]})


def test_nutrient_key():
    assert kdb.nutrient_key("Sodium (mg)", "nan") == "NA"
    assert kdb.nutrient_key("Energy (kJ)", "ENERC") == "ENERC_kJ"
    assert kdb.nutrient_key("Energy (kcal)", "ENERC") == "ENERC_kcal"
    assert kdb.nutrient_key("Iron (mg)", "FE") == "FE"


def test_build_tables_content():
    t = kdb.build_tables(_req(), _nut(), NAMES, CROPS)
    assert list(t["food"].food_id) == ["01_017"]                       # only the mapped food
    assert "EDIBLE1" not in set(t["nutrient"].nutrient_id) and "NA" in set(t["nutrient"].nutrient_id)
    assert t["crop"].set_index("crop_id").is_food_staple.to_dict() == {"pmil": 1, "cott": 0}
    assert t["crop"].set_index("crop_id").ecocrop_code["pmil"] == "1234"
    assert set(t["crop_food"].crop_id) == {"pmil"}                     # cotton has no food entry
    assert set(t["crop_requirement"].variable) == {"temperature", "rainfall", "ph", "cycle"}
    assert set(t["source"].source_id) == {"wafct2019", "ecocrop"}
    assert "YYYY" not in " ".join(t["source"].accessed.astype(str))


def test_write_validate_and_query(tmp_path, schema_sql):
    db = tmp_path / "knowledge.db"
    kdb.write_db(kdb.build_tables(_req(), _nut(), NAMES, CROPS), schema_sql, db)
    assert kdb.validate_db(db) == []
    card = nutrition_card("pmil", db)          # the runtime query works on the loader's output
    assert card["status"] == "ok" and card["nutrients"]["Energy"]["value"] == 361.0
    assert card["nutrients"]["Iron"] is None and card["nutrients"]["Zinc"]["estimated"] is True
    assert nutrition_card("cott", db)["status"] == "not a food staple"


def test_rebuild_replaces_existing_file(tmp_path, schema_sql):
    db = tmp_path / "knowledge.db"
    t = kdb.build_tables(_req(), _nut(), NAMES, CROPS)
    kdb.write_db(t, schema_sql, db)
    kdb.write_db(t, schema_sql, db)            # second run must not fail or duplicate rows
    n = sqlite3.connect(db).execute("SELECT COUNT(*) FROM crop").fetchone()[0]
    assert n == 2


def test_validation_detects_problems(tmp_path, schema_sql):
    db = tmp_path / "knowledge.db"
    kdb.write_db(kdb.build_tables(_req(), _nut(), NAMES, CROPS), schema_sql, db)
    con = sqlite3.connect(db)
    con.execute("UPDATE crop_requirement SET abs_min = 100 WHERE crop_id='pmil' AND variable='temperature'")
    con.execute("UPDATE food_nutrient SET value = 900 WHERE nutrient_id = 'ENERC_kJ'")
    con.execute("UPDATE food_nutrient SET value = 30 WHERE nutrient_id = 'WATER'")
    con.commit(); con.close()
    msgs = " | ".join(kdb.validate_db(db))
    assert "out of order" in msgs and "energy kJ/kcal" in msgs and "proximates" in msgs
