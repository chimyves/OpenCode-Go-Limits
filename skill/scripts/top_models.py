#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""List models from the latest snapshot, sorted by blended price or context.

Usage:
    python skill/scripts/top_models.py [--top 10] [--by total|input|output|context]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
from config import load_config, paths  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--by", choices=["total", "input", "output", "context"],
                    default="total")
    args = ap.parse_args()

    p = paths(load_config())
    with open(p["snapshot"], encoding="utf-8") as f:
        snap = json.load(f)

    def key(r):
        if args.by == "context":
            return -(r.get("context_limit") or 0)
        if args.by == "input":
            return r.get("price_input_per_1m") or 0
        if args.by == "output":
            return r.get("price_output_per_1m") or 0
        return ((r.get("price_input_per_1m") or 0)
                + (r.get("price_output_per_1m") or 0))

    rows = sorted(snap["models"], key=key)[:args.top]
    print("fetched_at: %s  (%d models, by %s)" %
          (snap.get("fetched_at"), len(snap["models"]), args.by))
    print()
    print("| # | model | in $/1M | out $/1M | ctx | Go $/mo | Go+ $/mo | req/5h Go |")
    print("|---|-------|---------|----------|-----|---------|----------|-----------|")
    for i, r in enumerate(rows, 1):
        q = r.get("est_requests_5h_go")
        print("| %d | %s | %s | %s | %s | %s | %s | %s |" % (
            i, r["model_id"],
            r.get("price_input_per_1m", "-"), r.get("price_output_per_1m", "-"),
            r.get("context_limit", "-"),
            r.get("monthly_limit_go", "-"), r.get("monthly_limit_go_plus", "-"),
            f"{q:,}" if q else "-"))


if __name__ == "__main__":
    main()
