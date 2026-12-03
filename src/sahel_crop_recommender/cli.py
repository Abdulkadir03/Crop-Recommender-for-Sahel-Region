"""Command line: sahel-recommend --lon 7.1 --lat 13.5 [--override chirps_annual_mean=700] [--water-access]"""
from __future__ import annotations

import argparse
import json
import sys

from .data import load_recommender
from .report import format_text


def _override(s: str):
    k, _, v = s.partition("=")
    try:
        return k, float(v)
    except ValueError:
        raise argparse.ArgumentTypeError(f"override must look like name=number, got {s!r}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="sahel-recommend", description="Rank crops for a location in the Sahel.")
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--override", type=_override, action="append", default=[], metavar="NAME=VALUE",
                    help="what-if value for an environment feature (rainfall totals move together)")
    ap.add_argument("--water-access", action="store_true", help="irrigation or floodplain water is available (rice rule)")
    ap.add_argument("--top-n", type=int, default=5)
    ap.add_argument("--data-dir"); ap.add_argument("--artifacts-dir")
    ap.add_argument("--no-legend", action="store_true", help="hide the 'How to read this' guide")
    ap.add_argument("--no-explain", action="store_true", help="skip the per-location explanation")
    ap.add_argument("--json", action="store_true", help="print the full result as JSON")
    a = ap.parse_args(argv)
    try:
        rec = load_recommender(a.data_dir, a.artifacts_dir)
        res = rec.recommend(location=(a.lon, a.lat), overrides=dict(a.override) or None,
                            water_access=a.water_access, top_n=a.top_n,
                            explain=not a.no_explain)
    except (FileNotFoundError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(res, indent=1) if a.json else format_text(res, legend=not a.no_legend))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
