"""Plain-text rendering of a recommend() result."""
from __future__ import annotations


def format_text(res: dict) -> str:
    L = [f"{res['place']} | in training grid: {res['in_training_grid']} | {res['ranking_rule']}"]
    for r in res["ranking"]:
        L.append(f"{r['rank']}. {r['crop']}  share {r['predicted_share']}  flags: {r['flags'] or 'none'}")
        feats = [f"{x['feature']} ({x['direction'] or 'direction mixed'})" for x in r["reasons"]["features"]]
        L.append(f"    families (%): {r['reasons']['families_pct']} | {feats}")
        if r["reasons"]["caveat"]:
            L.append(f"    caveat: {r['reasons']['caveat']}")
        n = r["nutrition"]
        if n["status"] != "ok":
            L.append(f"    nutrition: {n['status']}")
        else:
            bits = [f"{k} {v['value']:g} {v['unit']}" if v else f"{k}: no data" for k, v in n["nutrients"].items()]
            L.append(f"    nutrition ({n['basis']}): " + "; ".join(bits))
    L.append(f"Also well suited (relative to typical): {res['also_well_suited_relative_to_typical'] or 'none'}")
    L.append("Caveats:")
    L += [f"  - {c}" for c in res["caveats"]]
    return "\n".join(L)
