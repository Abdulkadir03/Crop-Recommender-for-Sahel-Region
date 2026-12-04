import numpy as np

from sahel_crop_recommender.explain import feature_label, local_explanation

ENVL = ["chirps_annual_mean", "chirps_trend_mm_per_yr", "phh2o_top", "srad_mean", "elevation", "sand_sub"]
FAM = {"chirps_annual_mean": "climate", "chirps_trend_mm_per_yr": "climate", "phh2o_top": "soil",
       "srad_mean": "climate", "elevation": "terrain", "sand_sub": "soil"}
FEATS = {"chirps_annual_mean": 450.0, "phh2o_top": 6.2, "srad_mean": 22.0, "elevation": 300.0, "sand_sub": 55.0}


def row(*v):
    return np.array(list(v) + [0.1])          # last value = baseline


def test_labels():
    assert feature_label("phh2o_top") == "topsoil pH"
    assert feature_label("cec_sub") == "subsoil nutrient-holding capacity"
    assert feature_label("chirps_annual_mean") == "annual rainfall"
    assert feature_label("something_new") == "something new"


def test_direction_strength_and_values():
    e = local_explanation("Sesame", FEATS, row(0.8, 0.0, -0.3, 0.0, 0.0, 0.0), ENVL, FAM)
    assert e["families"]["climate"] == {"effect": "raises", "strength": "strongly"}
    assert e["families"]["soil"]["effect"] == "lowers"
    assert [d["feature"] for d in e["raised_by"]] == ["chirps_annual_mean"]
    assert "annual rainfall (450 mm)" in e["summary"] and "topsoil pH (6.2)" in e["summary"]
    assert "Sesame" in e["summary"] and e["caveats"] == []


def test_suppressed_feature_not_named_but_counted_in_family():
    e = local_explanation("Maize", FEATS, row(0.0, 0.9, 0.0, 0.0, 0.0, 0.1), ENVL, FAM)
    assert e["families"]["climate"]["effect"] == "raises"
    assert all(d["feature"] != "chirps_trend_mm_per_yr" for d in e["raised_by"] + e["lowered_by"])


def test_proxy_caveat_when_sunshine_or_elevation_named():
    e = local_explanation("Maize", FEATS, row(0.0, 0.0, 0.0, 0.7, -0.2, 0.0), ENVL, FAM)
    assert e["caveats"] and "stand in for where a place lies" in e["caveats"][0]


def test_tiny_effects_and_degenerate_input():
    e = local_explanation("Maize", FEATS, row(0.5, 0.0, 0.01, 0.0, 0.0, 0.0), ENVL, FAM)
    assert e["families"]["soil"]["effect"] == "little effect"
    assert local_explanation("Maize", FEATS, row(0, 0, 0, 0, 0, 0), ENVL, FAM) is None
    assert local_explanation("Maize", FEATS, np.zeros(3), ENVL, FAM) is None       # wrong length


def test_possessive_and_plural_verb():
    from sahel_crop_recommender.explain import possessive
    assert possessive("Yams") == "Yams'" and possessive("Maize") == "Maize's"
    e = local_explanation("Yams", FEATS, row(0.7, 0.0, 0.0, 0.0, 0.15, 0.0), ENVL, FAM)
    assert "Yams' predicted share" in e["summary"]
    assert "climate strongly and terrain moderately raise it" in e["summary"]


def test_numbers_have_units_and_no_scientific_notation():
    from sahel_crop_recommender.explain import _with_value
    assert _with_value("chirps_annual_recent", 1880.4) == "recent annual rainfall (1880 mm)"
    assert _with_value("srad_mean", 238.2) == "sunshine (solar radiation) (238 W/m²)"
    assert _with_value("era5_temp_mean", 27.64) == "mean temperature (reanalysis) (27.6 °C)"
    assert _with_value("cec_top", 8.151) == "topsoil nutrient-holding capacity (8.15 cmol/kg)"
    assert _with_value("phh2o_top", 6.59) == "topsoil pH (6.59)"
    assert "e+" not in _with_value("chirps_annual_mean", 123456.0)
