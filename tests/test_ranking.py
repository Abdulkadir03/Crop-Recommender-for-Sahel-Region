import numpy as np
import pytest

from sahel_crop_recommender.overrides import apply_overrides
from sahel_crop_recommender.ranking import also_well_suited, top_crops

FEATS = {"chirps_annual_mean": 400.0, "chirps_annual_p10": 280.0, "chirps_jjas_mean": 360.0,
         "chirps_annual_recent": 390.0, "era5_precip_annual": 410.0, "temp_mean": 29.0}
ENVL = list(FEATS)


def test_rainfall_totals_scale_together_other_features_fixed():
    out = apply_overrides(FEATS, {"chirps_annual_mean": 800.0}, ENVL)
    assert out["chirps_annual_mean"] == 800.0
    assert out["chirps_annual_p10"] == pytest.approx(560.0)
    assert out["era5_precip_annual"] == pytest.approx(820.0)
    assert out["temp_mean"] == 29.0


def test_explicit_second_rainfall_override_is_not_scaled():
    out = apply_overrides(FEATS, {"chirps_annual_mean": 800.0, "chirps_jjas_mean": 100.0}, ENVL)
    assert out["chirps_jjas_mean"] == 100.0


def test_unknown_override_rejected():
    with pytest.raises(ValueError):
        apply_overrides(FEATS, {"not_a_feature": 1.0}, ENVL)


def test_min_share_and_rank_numbering(crops):
    shares = np.full(len(crops), 0.01); shares[0], shares[1], shares[2] = 0.3, 0.1, 0.02
    listed, top = top_crops(shares, crops, top_n=5, min_share=0.02)
    assert [(r, c) for r, c, _ in listed] == [(1, "sorg"), (2, "pmil"), (3, "cowp")]
    assert len(top) == 5          # the 'also' line excludes all top-5 crops, listed or not


def test_also_well_suited_rare_only_and_capped(crops):
    shares = np.full(len(crops), 0.01); shares[0] = 0.5
    mean = np.full(len(crops), 0.05)
    mean[crops.index("sorg")] = 0.01            # common crop with huge lift must be ignored
    mean[crops.index("cass")] = mean[crops.index("sesa")] = mean[crops.index("bean")] = 0.002
    out = also_well_suited(shares, mean, list(crops), top_idx={0}, rare=[c for c in crops if c not in
                           ("sorg", "pmil", "cowp", "grou", "maiz")])
    assert len(out) == 2 and all(c in ("cass", "sesa", "bean") for c, _ in out)
