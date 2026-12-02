from sahel_crop_recommender.flags import ecocrop_flags

DRY = {"temp_mean": 29.5, "chirps_annual_mean": 450.0, "phh2o_top": 6.2}


def test_rice_dry_without_water_access_is_flagged(flags):
    out = ecocrop_flags(DRY, "rice", flags, water_access=False)
    assert len(out) == 1 and "below the EcoCrop minimum" in out[0]


def test_rice_water_access_drops_rainfall_limit(flags):
    assert ecocrop_flags(DRY, "rice", flags, water_access=True) == []


def test_rice_irrigation_warning_between_minimum_and_1000mm(flags):
    out = ecocrop_flags({**DRY, "chirps_annual_mean": 800.0}, "rice", flags)
    assert len(out) == 1 and "irrigation or floodplain" in out[0]
    assert ecocrop_flags({**DRY, "chirps_annual_mean": 1200.0}, "rice", flags) == []


def test_yams_note_only_after_rainfall_flag(flags):
    dry = ecocrop_flags(DRY, "yams", flags)
    assert len(dry) == 2 and "rests on SPAM only" in dry[1]
    assert ecocrop_flags({**DRY, "chirps_annual_mean": 1000.0}, "yams", flags) == []


def test_sorghum_widened_maximum(flags):
    assert ecocrop_flags({**DRY, "chirps_annual_mean": 1100.0}, "sorg", flags) == []
    out = ecocrop_flags({**DRY, "chirps_annual_mean": 1200.0}, "sorg", flags)
    assert "above the EcoCrop maximum" in out[0]


def test_irrigation_crops_have_no_rainfall_check(flags):
    assert ecocrop_flags({**DRY, "chirps_annual_mean": 50.0}, "onio", flags) == []


def test_temperature_and_missing_values(flags):
    assert "mean temperature" in ecocrop_flags({**DRY, "temp_mean": 45.0}, "maiz", flags)[0]
    assert ecocrop_flags({"chirps_annual_mean": float("nan")}, "maiz", flags) == []
