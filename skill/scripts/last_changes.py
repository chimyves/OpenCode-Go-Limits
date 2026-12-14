#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Show the diff between the current snapshot and the last recorded baseline.

Usage:
    python skill/scripts/last_changes.py [--markdown]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
from config import load_config, paths  # noqa: E402
from monitor import TRACK, diff, load_json  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--markdown", action="store_true", help="render as markdown")
    args = ap.parse_args()

    cfg = load_config()
    p = paths(cfg)
    with open(p["snapshot"], encoding="utf-8") as f:
        snap = json.load(f)
    state = load_json(p["state"], {})
    added, removed, changed = diff(snap["models"], state)

    if not (added or removed or changed):
        print("no changes since baseline" if not state else
              "no changes since last run")
        return

    if args.markdown:
        if added:
            print("**Added (%d)**" % len(added))
            for m in added:
                print("- %s" % m)
        if removed:
            print("**Removed (%d)**" % len(removed))
            for m in removed:
                print("- %s" % m)
        if changed:
            print("**Changed (%d)**" % len(changed))
            for mid, d in changed:
                print("- **%s**" % mid)
                for k, (o, n) in d.items():
                    print("  - %s: %s -> %s" % (k, o, n))
    else:
        print(json.dumps({
            "added": added,
            "removed": removed,
            "changed": {m: d for m, d in changed},
            "tracked_fields": TRACK,
        }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
