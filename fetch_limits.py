#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch OpenCode Go Limits (console page + models API) into a normalized JSON snapshot.

Usage:
    python fetch_limits.py            # write data/limits_snapshot.json
    python fetch_limits.py -o out.json

Pure standard library; no third-party dependencies.
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.request

from config import load_config, paths

UA = {"User-Agent": "Mozilla/5.0 (compatible; opencode-go-limits/1.0)"}


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def text_of(html_fragment):
    t = re.sub(r"<[^>]+>", "|", html_fragment)
    t = re.sub(r"\|+", "|", t).strip("|")
    return t


def parse_page(html):
    """Return dict model-id -> limits row from the console Limits table."""
    rows = {}
    for m in re.finditer(r'<tr[^>]*data-model="([^"]+)"[^>]*>(.*?)</tr>', html, re.S):
        mid, body = m.group(1), m.group(2)
        text = text_of(body)
        parts = [p.strip() for p in text.split("|") if p.strip()]
        # patterns: Name | 98 | 392 | Go: 98; Go Plus: 392 | $15 | $60 | Go: $15; Go Plus: $60
        nums = [p for p in parts if re.fullmatch(r"[\d,]+", p)]
        money = [p for p in parts if re.fullmatch(r"\$[\d,]+", p)]
        name = parts[0] if parts else mid

        def num(v):
            return int(v.replace(",", "")) if v else None

        go_req = num(nums[0]) if len(nums) >= 1 else None
        plus_req = num(nums[1]) if len(nums) >= 2 else None
        # money: first two are Go and Go Plus monthly limit; $∞/unlimited -> None
        go_lim = num(money[0][1:]) if len(money) >= 1 else None
        plus_lim = num(money[1][1:]) if len(money) >= 2 else None
        rows[mid] = {
            "name": name,
            "est_requests_5h_go": go_req,
            "est_requests_5h_go_plus": plus_req,
            "monthly_limit_go": go_lim,
            "monthly_limit_go_plus": plus_lim,
        }
    if not rows:
        raise RuntimeError(
            "Limits table not found on console page (layout may have changed)")
    return rows


def parse_api(raw):
    data = json.loads(raw).get("data", [])
    out = {}
    for m in data:
        mid = m.get("id")
        go = m.get("go") or {}
        mu = go.get("monthly_usage") or {}
        cost = (m.get("cost") or {}).get("text") or {}
        inp = (cost.get("input") or {}).get("price")
        outp = (cost.get("output") or {}).get("price")
        lim = m.get("limit") or {}
        out[mid] = {
            "id": mid,
            "name": m.get("name"),
            "type": m.get("type"),
            "family": m.get("family"),
            "api_monthly_go": mu.get("go"),
            "api_monthly_go_plus": mu.get("go-plus"),
            "api_monthly_go_teams": mu.get("go-teams"),
            "price_input_per_1m": inp,
            "price_output_per_1m": outp,
            "context_limit": lim.get("context"),
            "output_limit": lim.get("output"),
            "training": go.get("training"),
            "zdr": go.get("zdr"),
            "limited_regions": go.get("limited_regions"),
            "featured": go.get("featured"),
        }
    return out


def build_snapshot(page, api, page_url, api_url):
    """Merge page rows and API rows; page values win for shared fields."""
    merged = {}
    for mid in set(list(api.keys()) + list(page.keys())):
        row = dict(api.get(mid, {"id": mid, "name": mid}))
        row.update(page.get(mid, {}))
        row["model_id"] = mid
        row["name"] = row.get("name") or mid
        # cross-check: API monthly vs page monthly; prefer page (what Limits shows)
        for k in ("go", "go_plus"):
            if row.get("monthly_limit_" + k) is None:
                row["monthly_limit_" + k] = row.get("api_monthly_" + k)
        merged[mid] = row
    return {
        "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source": {"page": page_url, "api": api_url},
        "page_model_count": len(page),
        "api_model_count": len(api),
        "models": [merged[k] for k in sorted(merged)],
    }


def main():
    ap = argparse.ArgumentParser(description="Fetch OpenCode Go Limits snapshot")
    ap.add_argument("-o", "--out", help="output path (default: data/limits_snapshot.json)")
    ap.add_argument("--save-html", help="dump raw console HTML to this file (debug)")
    args = ap.parse_args()

    cfg = load_config()
    p = paths(cfg)
    out = args.out or p["snapshot"]

    page_html = fetch(cfg["page_url"], cfg["timeout"])
    api_raw = fetch(cfg["api_url"], cfg["timeout"])
    if args.save_html:
        with open(args.save_html, "w", encoding="utf-8") as f:
            f.write(page_html)
    page = parse_page(page_html)
    api = parse_api(api_raw)
    snap = build_snapshot(page, api, cfg["page_url"], cfg["api_url"])

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=2)
    print(json.dumps({"ok": True, "out": out, "page_models": len(page),
                      "api_models": len(api), "total": len(snap["models"])},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # report through webhook, then fail the task
        try:
            from config import load_config
            import notify
            notify.notify_error(load_config(), "fetch", repr(exc))
        except Exception:
            pass
        print(f"FETCH_ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
