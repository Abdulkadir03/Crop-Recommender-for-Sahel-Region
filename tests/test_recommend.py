import pytest

from sahel_crop_recommender.config import IN_GRID_CAVEAT
from sahel_crop_recommender.recommend import Recommender

MARADI, KANO, DAKAR = (7.1, 13.5), (8.5, 12.0), (-17.4, 14.7)


def test_smoke_structure(recommender):
    res = recommender.recommend(location=MARADI)
    assert [r["rank"] for r in res["ranking"]] == [1, 2, 3, 4, 5]
    assert [r["crop"] for r in res["ranking"]] == ["sorg", "pmil", "cowp", "grou", "maiz"]
    for r in res["ranking"]:
        assert isinstance(r["flags"], list) and r["reasons"]["families_pct"] and "status" in r["nutrition"]
    assert res["place"]["country"] == "Niger" and res["in_training_grid"] is True
    assert res["caveats"][0] == IN_GRID_CAVEAT
    assert res["ranking_rule"].endswith("(w = 0)")


def test_rainfall_override_changes_ranking_and_drops_grid_caveat(recommender):
    base = recommender.recommend(location=MARADI)
    wet = recommender.recommend(location=MARADI, overrides={"chirps_annual_mean": 1200})
    assert [r["crop"] for r in wet["ranking"]] == ["rice", "maiz", "sorg", "cass", "cowp"]
    assert [r["crop"] for r in wet["ranking"]] != [r["crop"] for r in base["ranking"]]
    assert wet["in_training_grid"] is False and IN_GRID_CAVEAT not in wet["caveats"]


def test_water_access_removes_rice_rainfall_flag(recommender):
    f = {"temp_mean": 29.5, "phh2o_top": 6.2, "chirps_annual_mean": 1200.0}
    r = recommender.recommend(features={**f, "chirps_annual_mean": 700.0}, top_n=16, min_share=0.0)
    rice = next(x for x in r["ranking"] if x["crop"] == "rice")
    assert rice["flags"]
    r2 = recommender.recommend(features={**f, "chirps_annual_mean": 700.0}, water_access=True,
                               top_n=16, min_share=0.0)
    assert next(x for x in r2["ranking"] if x["crop"] == "rice")["flags"] == []


def test_also_well_suited_line(recommender):
    kano = recommender.recommend(location=KANO)
    assert [a["crop"] for a in kano["also_well_suited_relative_to_typical"]] == ["cass"]
    assert recommender.recommend(location=MARADI)["also_well_suited_relative_to_typical"] == []


def test_unlabelled_cell_and_far_point(recommender):
    d = recommender.recommend(location=DAKAR)
    assert d["in_training_grid"] is False and "no SPAM pixel" in d["place"]["features_used"]
    far = recommender.recommend(location=(30.0, 0.0))
    assert "warning" in far["place"] and far["in_training_grid"] is False


def test_features_dict_and_errors(recommender):
    r = recommender.recommend(features={"chirps_annual_mean": 450.0, "temp_mean": 29.5, "phh2o_top": 6.2})
    assert r["place"]["features_used"] == "user-supplied" and r["in_training_grid"] is False
    with pytest.raises(ValueError):
        recommender.recommend()
    with pytest.raises(ValueError):
        recommender.recommend(location=MARADI, overrides={"bogus": 1})


def test_construction_validates_inputs(lookup, models, flags, reference, config):
    with pytest.raises(ValueError, match="models missing"):
        Recommender(lookup, {k: v for k, v in models.items() if k != "sorg"}, flags, reference, config)
    with pytest.raises(ValueError, match="lookup missing"):
        Recommender(lookup.drop(columns="vpd_mean"), models, flags, reference, config)


def test_nutrition_included_when_database_present(lookup, models, flags, reference, config, knowledge_db):
    rec = Recommender(lookup, models, flags, reference, config, db_path=knowledge_db)
    pmil = next(r for r in rec.recommend(location=MARADI)["ranking"] if r["crop"] == "pmil")
    assert pmil["nutrition"]["status"] == "ok" and pmil["nutrition"]["nutrients"]["Iron"] is None
