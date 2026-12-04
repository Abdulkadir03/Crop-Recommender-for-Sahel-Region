"""Plain-English explanations: per-location (SHAP via LightGBM contributions) and region-wide wording."""
from __future__ import annotations

import re

import numpy as np

from .config import SUPPRESS

LABELS = {
    "chirps_annual_mean": "annual rainfall", "chirps_annual_cv": "year-to-year rainfall variability",
    "chirps_annual_p10": "rainfall in dry years", "chirps_jjas_mean": "June to September rainfall",
    "chirps_trend_mm_per_yr": "rainfall trend", "chirps_annual_recent": "recent annual rainfall",
    "chirps_recent_anom_pct": "recent rainfall anomaly", "temp_mean": "mean temperature",
    "tmax_hottest_month": "hottest-month temperature", "tmin_coldest_month": "coldest-month temperature",
    "pet_annual": "potential evapotranspiration", "def_annual": "annual water deficit",
    "aet_annual": "actual evapotranspiration", "soil_moisture_mean": "soil moisture",
    "vpd_mean": "air dryness", "srad_mean": "sunshine (solar radiation)",
    "growing_months": "number of growing months", "wet_months_50mm": "months with over 50 mm of rain",
    "era5_temp_mean": "mean temperature (reanalysis)", "era5_soilwater_l1_jjas": "wet-season topsoil water",
    "era5_soilwater_l2_jjas": "wet-season deeper soil water", "era5_precip_annual": "annual rainfall (reanalysis)",
    "aridity_index": "aridity index", "elevation": "elevation", "slope_deg": "slope",
    "northness": "north-facing slope", "eastness": "east-facing slope", "elevation_std": "terrain roughness",
    "sal_mean_2016": "soil salinity (2016)", "sal_share_2016": "share of salty soil (2016)",
    "sal_mean_allyears": "soil salinity (1986 to 2016)", "sal_max_allyears": "highest soil salinity (1986 to 2016)",
    "sal_change_1986_2016": "change in soil salinity",
}
SOIL = {"phh2o": "pH", "soc": "organic carbon", "clay": "clay content", "sand": "sand content",
        "silt": "silt content", "cec": "nutrient-holding capacity", "nitrogen": "nitrogen",
        "bdod": "bulk density", "cfvo": "coarse fragments"}
UNITS = {"chirps_annual_mean": " mm", "chirps_annual_p10": " mm", "chirps_jjas_mean": " mm",
         "chirps_annual_recent": " mm", "era5_precip_annual": " mm", "temp_mean": " °C",
         "era5_temp_mean": " °C", "tmax_hottest_month": " °C", "tmin_coldest_month": " °C",
         "elevation": " m", "elevation_std": " m", "slope_deg": "°", "pet_annual": " mm", "def_annual": " mm",
         "aet_annual": " mm", "soil_moisture_mean": " mm", "vpd_mean": " kPa", "srad_mean": " W/m²",
         "growing_months": " months", "wet_months_50mm": " months"}
SOIL_UNITS = {"soc": " g/kg", "clay": " %", "sand": " %", "silt": " %", "cec": " cmol/kg",
              "nitrogen": " g/kg", "bdod": " kg/dm³", "cfvo": " %"}   # after the conversions in notebook 03
FAMILY_NAME = {"climate": "climate", "soil": "soil", "terrain": "terrain", "salinity": "soil salinity",
               "other": "other factors"}
PROXY = {"srad_mean", "elevation"}
PROXY_CAVEAT = ("Sunshine and elevation partly stand in for where a place lies in the region, so read them as "
                "patterns, not as requirements.")
BASIS = ("Compared with an average place in the region. Patterns the model learned, not proven causes.")
STRONG, MODERATE, MIN_EFFECT, MIN_DRIVER = 0.35, 0.15, 0.05, 0.05


def feature_label(f: str) -> str:
    if f in LABELS:
        return LABELS[f]
    m = re.match(r"^(.+)_(top|sub)$", f)
    if m and m.group(1) in SOIL:
        return f"{'topsoil' if m.group(2) == 'top' else 'subsoil'} {SOIL[m.group(1)]}"
    return f.replace("_", " ")


def unit_of(f: str) -> str:
    if f in UNITS:
        return UNITS[f]
    m = re.match(r"^(.+)_(top|sub)$", f)
    return SOIL_UNITS.get(m.group(1), "") if m else ""


def _fmt(v: float) -> str:
    a = abs(v)
    if a >= 100:
        return f"{v:.0f}"
    if a >= 10:
        return f"{v:.1f}".rstrip("0").rstrip(".")
    return f"{v:.3g}"


def _with_value(f: str, value) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return feature_label(f)
    return f"{feature_label(f)} ({_fmt(float(value))}{unit_of(f)})"


def _strength(frac: float) -> str:
    return "strongly" if frac >= STRONG else "moderately" if frac >= MODERATE else "slightly"


def possessive(name: str) -> str:
    return name + ("'" if name.endswith("s") else "'s")


def _join(items: list) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def local_explanation(name: str, feats: dict, contrib, env, families: dict, max_drivers: int = 3):
    """contrib: LightGBM pred_contrib row (one value per feature, baseline last). Signs and relative sizes
    are meaningful; absolute values are on a log-odds scale, so only words are shown."""
    c = np.asarray(contrib, dtype="float64")
    if len(c) != len(env) + 1:
        return None
    v = c[:-1]
    total = float(np.abs(v).sum())
    if not np.isfinite(total) or total == 0:
        return None
    net: dict = {}
    for f, x in zip(env, v):
        k = families.get(f, "other")
        net[k] = net.get(k, 0.0) + float(x)
    fam = {}
    for k, x in sorted(net.items(), key=lambda kv: -abs(kv[1])):
        frac = abs(x) / total
        fam[k] = {"effect": "little effect" if frac < MIN_EFFECT else "raises" if x > 0 else "lowers",
                  "strength": _strength(frac) if frac >= MIN_EFFECT else None}

    ranked = [(f, float(x)) for f, x in sorted(zip(env, v), key=lambda t: -abs(t[1]))
              if f not in SUPPRESS and abs(x) / total >= MIN_DRIVER]
    mk = lambda f: {"feature": f, "label": feature_label(f), "value": feats.get(f),
                    "text": _with_value(f, feats.get(f))}
    up = [mk(f) for f, x in ranked if x > 0][:max_drivers]
    down = [mk(f) for f, x in ranked if x < 0][:max_drivers]

    parts = []
    for eff in ("raises", "lowers"):
        ks = [k for k, d in fam.items() if d["effect"] == eff]
        if ks:
            verb = eff[:-1] if len(ks) > 1 else eff              # "raise" for several groups, "raises" for one
            parts.append(_join([f"{FAMILY_NAME.get(k, k)} {fam[k]['strength']}" for k in ks]) + f" {verb} it")
    sentences = []
    if parts:
        sentences.append(f"At this location, {possessive(name)} predicted share is affected as follows: "
                         + "; ".join(parts) + ".")
    else:
        sentences.append(f"No single group of factors stands out for {name} at this location.")
    if up:
        sentences.append("Factors raising it most: " + _join([d["text"] for d in up]) + ".")
    if down:
        sentences.append("Factors lowering it most: " + _join([d["text"] for d in down]) + ".")
    caveats = [PROXY_CAVEAT] if any(d["feature"] in PROXY for d in up + down) else []
    return {"summary": " ".join(sentences), "families": fam, "raised_by": up, "lowered_by": down,
            "basis": BASIS, "caveats": caveats}


def general_summary(name: str, families_pct: dict, features: list) -> str:
    """Region-wide wording of the notebook 11 tables (identical for every location)."""
    fams = [(k, p) for k, p in families_pct.items() if p >= 10][:2]
    s = f"Across the whole region, the {name} model relies mostly on " + \
        _join([f"{FAMILY_NAME.get(k, k)} ({p:.0f}%)" for k, p in fams]) + "."
    bits = []
    for f in features:
        lab = feature_label(f["feature"])
        if f["direction"] is None:
            bits.append(f"{lab} matters, but the effect is mixed")
        elif f["direction"].startswith("higher"):
            bits.append(f"places with higher {lab} tend to have a higher share")
        else:
            bits.append(f"places with lower {lab} tend to have a higher share")
    if bits:
        s += " Among single factors: " + "; ".join(bits) + "."
    return s
