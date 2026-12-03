"""SHAP reasons (decision 4): global model associations, identical for every location."""
from __future__ import annotations

from .config import MAX_FEATS, RHO_MIN, SUPPRESS, WEAK, crop_name
from .explain import general_summary

NOTE = ("Model associations, not causes. These are the features the model relies on most for this crop "
        "across the whole region, not an explanation of this location's score.")
WEAK_CAVEAT = ("The model for this crop is less reliable (weak agreement with field data); "
               "treat the explanation with extra caution.")


def shap_reasons(crop: str, shap: dict) -> dict:
    """`shap` is reference["shap"]: {"family_share": {crop: {family: pct}}, "top_features": {crop: [rows]}}."""
    fam = sorted(shap["family_share"][crop].items(), key=lambda kv: -kv[1])
    rows = sorted((r for r in shap["top_features"][crop] if r["feature"] not in SUPPRESS),
                  key=lambda r: r["rank"])[:MAX_FEATS]
    feats = []
    for r in rows:
        rho = r.get("rho")
        if rho is not None and abs(rho) >= RHO_MIN:
            direction = "higher values favour this crop" if rho > 0 else "lower values favour this crop"
        else:
            direction = None             # weak or mixed relation: direction not shown
        feats.append({"feature": r["feature"], "family": r["family"], "direction": direction})
    fam_pct = {k: round(float(v), 1) for k, v in fam}
    return {"families_pct": fam_pct, "features": feats,
            "summary": general_summary(crop_name(crop), fam_pct, feats),
            "caveat": WEAK_CAVEAT if crop in WEAK else None, "note": NOTE}
