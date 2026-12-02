"""Build the small files committed under data/ from the Drive outputs of notebooks 07, 10 and 11.

Run in Colab (Drive mounted) or locally with a copy of the Drive files:
    python scripts/export_reference_data.py --drive-dir /content/drive/MyDrive/crop_project --out data

Writes data/reference.json (mean share per crop + SHAP tables) and copies training_config.json and
ecocrop_flags.json. The CSV/parquet inputs stay out of git (.gitignore); the JSON outputs are small.
"""
import argparse
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd


def clean(x):
    return None if pd.isna(x) else float(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--drive-dir", default="/content/drive/MyDrive/crop_project")
    ap.add_argument("--out", default="data")
    a = ap.parse_args()
    d, out = Path(a.drive_dir), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    cfg = json.load(open(d / "training_config.json"))
    crops = cfg["crops"]
    share = [f"share_{c}" for c in crops]
    tt = pd.read_parquet(d / "training_table.parquet", columns=["px", "py", "has_label"] + share)
    pix = tt[tt.has_label].groupby(["px", "py"])[share].first()
    mean = np.clip(pix.to_numpy("float64"), 0, 1).mean(0)       # same as MEAN_SHARE in notebook 12

    fam = pd.read_csv(d / "shap_family_share_env.csv", index_col=0)      # rows: families, columns: crops
    top = pd.read_csv(d / "shap_top_features_env.csv")
    ref = {"mean_share": {c: float(m) for c, m in zip(crops, mean)},
           "shap": {"family_share": {c: {k: float(v) for k, v in fam[c].items()} for c in crops},
                    "top_features": {c: [{"rank": int(r.rank), "feature": r.feature, "family": r.family,
                                          "mean_abs_shap": clean(r.mean_abs_shap), "rho": clean(r.rho)}
                                         for r in top[top.crop == c].sort_values("rank").itertuples()]
                                     for c in crops}},
           "source": "notebooks 07 (mean share), 11 (SHAP, environment-only LightGBM)"}
    json.dump(ref, open(out / "reference.json", "w"), indent=1)
    for name in ("training_config.json", "ecocrop_flags.json"):
        shutil.copy(d / name, out / name)
    print("Wrote", out / "reference.json", "and copied training_config.json, ecocrop_flags.json")
    print("GitHub Release assets (not committed): grid_lookup.parquet, lgb_env_models/*.txt "
          "(optional: knowledge.db built by notebook 06, not redistributable)")


if __name__ == "__main__":
    main()
