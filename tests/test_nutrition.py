from sahel_crop_recommender.nutrition import nutrition_card


def test_cotton_and_sugarcane_not_food():
    for c in ("cott", "sugc"):
        assert nutrition_card(c, None)["status"] == "not a food staple"


def test_missing_database_is_reported(tmp_path):
    assert nutrition_card("pmil", tmp_path / "nope.db")["status"] == "knowledge database not available"


def test_values_missing_never_zero(knowledge_db):
    card = nutrition_card("pmil", knowledge_db)
    n = card["nutrients"]
    assert card["status"] == "ok"
    assert n["Energy"] == {"value": 361.0, "unit": "kcal", "estimated": False}
    assert n["Zinc"]["estimated"] is True
    for label in ("Iron", "Fat", "Calcium", "Folate"):    # missing flag, trace, or no row
        assert n[label] is None
    assert all(v is None or v["value"] > 0 for v in n.values())
