from sahel_crop_recommender.shap_reasons import shap_reasons


def test_suppressed_feature_never_shown_and_max_three(reference):
    r = shap_reasons("sorg", reference["shap"])
    names = [f["feature"] for f in r["features"]]
    assert "chirps_trend_mm_per_yr" not in names and len(names) == 3
    assert names == ["srad_mean", "elevation", "phh2o_top"]   # next feature fills the gap


def test_direction_only_above_rho_threshold(reference):
    f = {x["feature"]: x["direction"] for x in shap_reasons("sorg", reference["shap"])["features"]}
    assert f["srad_mean"] == "higher values favour this crop"
    assert f["phh2o_top"] == "lower values favour this crop"
    assert f["elevation"] is None            # |rho| = 0.2


def test_caveat_for_weak_crops_only(reference):
    for c in ("sugc", "yams", "swpo", "rice"):
        assert shap_reasons(c, reference["shap"])["caveat"]
    assert shap_reasons("sorg", reference["shap"])["caveat"] is None


def test_families_sorted_and_note(reference):
    r = shap_reasons("maiz", reference["shap"])
    assert list(r["families_pct"])[0] == "climate" and "not causes" in r["note"]


def test_general_summary_is_plain_english(reference):
    t = shap_reasons("sorg", reference["shap"])["summary"]
    assert t.startswith("Across the whole region, the Sorghum model relies mostly on climate (60%) and soil (25%).")
    assert "places with higher sunshine (solar radiation) tend to have a higher share" in t
    assert "elevation matters, but the effect is mixed" in t
