"""Reading guide shown with every recommendation (plain language)."""
from __future__ import annotations

GLOSSARY = {
    "Crop name (code)": "The crop's full name, with the short code used in the project's data files in brackets.",
    "Predicted share": ("The model's estimate of the fraction of farmed (harvested) area that this crop usually "
                        "occupies in places with conditions like these. 0.32 means about 32%. It is not a yield, a "
                        "profit or a chance of success. Crops are ranked by this number; crops below 0.02 are not listed."),
    "Warnings": ("Checks of the location against published FAO EcoCrop limits (temperature, rainfall, soil pH). "
                 "They never change the ranking. A warning means conditions fall outside the crop's usual limits, "
                 "so check locally. Rice also depends on irrigation or floodplain water where rainfall is low."),
    "Why here": ("What pushed this crop's score up or down at this location, compared with an average place in the "
                 "region. These are patterns the model learned, not proven causes. 'Strongly', 'moderately' and "
                 "'slightly' describe how large the effect is."),
    "In general": ("How the crop's model works across the whole region. The same text appears for every location "
                   "and is not about this place. The percentages show how much climate, soil, terrain and salinity "
                   "features matter to the model overall."),
    "Also well suited": ("Rarer crops whose predicted share is at least twice their typical regional share. This "
                         "line is not validated against field data and is shown apart from the ranking."),
    "Nutrition": ("Values per 100 g of the raw or dry product, not as eaten. 'no data' means the source does not "
                  "report the value (it is never zero). Cotton and sugarcane are not food staples."),
    "In training grid": ("The location lies inside the area the models were trained on, so the ranking partly "
                         "reflects the training data. Changing an input (a what-if) removes this note."),
}


def format_legend() -> str:
    lines = ["How to read this:"]
    for term, text in GLOSSARY.items():
        lines.append(f"  {term}: {text}")
    return "\n".join(lines)
