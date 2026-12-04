"""Plain-text rendering of a recommend() result."""
from __future__ import annotations

from .glossary import format_legend


def _nutrition_line(n: dict) -> str:
    if n["status"] == "knowledge database not available":
        return "Nutrition: not shown (knowledge.db not found in models/; see 'Using it' in the README)"
    if n["status"] != "ok":
        return f"Nutrition: {n['status']}"
    bits = [f"{k} {v['value']:g} {v['unit']}" if v else f"{k}: no data" for k, v in n["nutrients"].items()]
    return f"Nutrition ({n['basis']}): " + "; ".join(bits)


def format_text(res: dict, legend: bool = True) -> str:
    p = res["place"]
    head = [f"Location: {p.get('country') or 'user-supplied'}"
            + (f", nearest grid cell {p['nearest_cell_km']} km away" if "nearest_cell_km" in p else "")
            + f" | in training grid: {res['in_training_grid']}",
            f"Ranking: {res['ranking_rule']}"]
    if p.get("warning"):
        head.append(f"WARNING: {p['warning']}")
    L = head + [""]
    for r in res["ranking"]:
        L.append(f"{r['rank']}. {r['crop_name']} ({r['crop']}), predicted share {r['predicted_share']}")
        L.append("   Warnings: " + ("; ".join(r["flags"]) if r["flags"] else "none"))
        le = r.get("local_explanation")
        if le:
            L.append("   Why here: " + le["summary"])
            for c in le["caveats"]:
                L.append("             Note: " + c)
        L.append("   In general: " + r["reasons"]["summary"])
        if r["reasons"]["caveat"]:
            L.append("   Caution: " + r["reasons"]["caveat"])
        L.append("   " + _nutrition_line(r["nutrition"]))
        L.append("")
    also = res["also_well_suited_relative_to_typical"]
    L.append("Also well suited (relative to typical, not validated): " +
             ("; ".join(f"{a['crop_name']} ({a['times_typical_share']}x typical share"
                        + (f", warnings: {'; '.join(a['flags'])}" if a["flags"] else "") + ")" for a in also)
              if also else "none"))
    L.append("")
    L.append("Caveats:")
    L += [f"  - {c}" for c in res["caveats"]]
    if legend:
        L += ["", format_legend()]
    return "\n".join(L)
