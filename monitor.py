#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OpenCode Go Limits monitor: diff snapshot vs state -> sync Feishu Base -> notify on change.

Usage:
    python monitor.py                 # diff against previous state
    python monitor.py --snapshot s.json

Behaviour:
  - First run (no state): create all Base records (if a lark CLI is configured)
    and send a startup card; otherwise just write the baseline state.
  - Later runs: create records for new models, update changed ones, delete removed
    ones, then send a change card. No change -> completely silent.
  - If no lark CLI is configured, Base sync is skipped (pure diff + webhook notify).
  - Unhandled errors are reported to the webhook with stage=monitor, then re-raised.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

import notify
from config import load_config, paths

# fields tracked for change detection (the Limits-relevant subset)
TRACK = ["monthly_limit_go", "monthly_limit_go_plus", "api_monthly_go_teams",
         "est_requests_5h_go", "est_requests_5h_go_plus",
         "price_input_per_1m", "price_output_per_1m", "context_limit",
         "training", "zdr", "limited_regions", "featured", "type", "name"]


# ---------------------------- Feishu Base sync (optional) ----------------------------

def make_lark_runner(cfg):
    """Return run_lark(args, input_json) bound to the configured CLI, or None."""
    cli = cfg.get("lark_cli")
    if not cli or not os.path.exists(cli):
        return None

    def run_lark(args, input_json=None, _dir=cfg["data_dir"]):
        cmd = [cli] + args
        tmpfile = None
        if input_json is not None:
            tmpfile = os.path.join(_dir, "_payload.json")
            with open(tmpfile, "w", encoding="utf-8") as f:
                json.dump(input_json, f, ensure_ascii=False)
            cmd += ["--json", "@" + tmpfile]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        if tmpfile and os.path.exists(tmpfile):
            os.remove(tmpfile)
        if p.returncode != 0:
            raise RuntimeError("lark-cli failed: " + (p.stderr or p.stdout)[:1000])
        out = p.stdout.strip()
        try:
            return json.loads(out)
        except Exception:
            # sometimes the CLI prints a notice after the json; take the {...} span
            s, e = out.find("{"), out.rfind("}")
            if s >= 0 and e > s:
                return json.loads(out[s:e + 1])
            raise RuntimeError("cannot parse lark output: " + out[:500])

    return run_lark


def to_record(row, now):
    return {
        "模型": row["model_id"],
        "名称": row.get("name") or row["model_id"],
        "类型": row.get("type") or "",
        "系列": row.get("family") or "",
        "Go月额度(USD)": row.get("monthly_limit_go") if row.get("monthly_limit_go") is not None else 0,
        "GoPlus月额度(USD)": row.get("monthly_limit_go_plus") if row.get("monthly_limit_go_plus") is not None else 0,
        "GoTeams月额度(USD)": row.get("api_monthly_go_teams") if row.get("api_monthly_go_teams") is not None else 0,
        "Go估算请求/5h": row.get("est_requests_5h_go") or 0,
        "GoPlus估算请求/5h": row.get("est_requests_5h_go_plus") or 0,
        "输入价$/1M": row.get("price_input_per_1m") if row.get("price_input_per_1m") is not None else 0,
        "输出价$/1M": row.get("price_output_per_1m") if row.get("price_output_per_1m") is not None else 0,
        "上下文": row.get("context_limit") or 0,
        "训练数据": bool(row.get("training")),
        "ZDR": bool(row.get("zdr")),
        "受限地区": bool(row.get("limited_regions")),
        "精选": bool(row.get("featured")),
        "状态": "正常",
        "抓取时间": now,
    }


# ---------------------------- diff engine ----------------------------

def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default


def save_json(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def key_of(row):
    return {k: row.get(k) for k in TRACK}


def diff(new_rows, old_state):
    added, removed, changed = [], [], []
    new_ids = {r["model_id"] for r in new_rows}
    for r in new_rows:
        mid = r["model_id"]
        if mid not in old_state:
            added.append(mid)
        else:
            d = {k: (old_state[mid].get(k), r.get(k)) for k in TRACK
                 if old_state[mid].get(k) != r.get(k)}
            if d:
                changed.append((mid, d))
    for mid in old_state:
        if mid not in new_ids:
            removed.append(mid)
    return added, removed, changed


# ---------------------------- main flow ----------------------------

def main():
    ap = argparse.ArgumentParser(description="Diff OpenCode Go Limits snapshot")
    ap.add_argument("--snapshot", help="snapshot path (default: data/limits_snapshot.json)")
    args = ap.parse_args()

    cfg = load_config()
    p = paths(cfg)
    snap_path = args.snapshot or p["snapshot"]
    if not os.path.exists(snap_path):
        raise SystemExit("snapshot not found, run fetch_limits.py first")
    with open(snap_path, encoding="utf-8") as f:
        snap = json.load(f)
    rows = snap["models"]
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    base_cfg_ready = bool(cfg.get("base_token") and cfg.get("table_id"))
    base_url = ("https://my.feishu.cn/base/%s?table=%s"
                % (cfg["base_token"], cfg["table_id"])) if base_cfg_ready else ""
    run_lark = make_lark_runner(cfg) if base_cfg_ready else None

    old_state = load_json(p["state"], {})
    recmap = load_json(p["record_map"], {})
    added, removed, changed = diff(rows, old_state)
    first_run = not old_state

    if first_run:
        if run_lark:
            recs = [to_record(r, now) for r in rows]
            res = run_lark(["base", "+record-batch-create", "--base-token", cfg["base_token"],
                            "--table-id", cfg["table_id"], "--as", "user"],
                           {"create_records": recs})
            ids = (res.get("data") or {}).get("record_id_list") or []
            for r, rid in zip(rows, ids):
                recmap[r["model_id"]] = rid
            save_json(p["record_map"], recmap)
            print("created records:", len(ids), "of", len(rows))
        if cfg.get("webhook_url"):
            notify.notify_started(cfg, len(rows), now, synced=bool(run_lark), base_url=base_url)
    else:
        if run_lark:
            # newly added models need brand-new records (they have no record_id yet)
            new_recs = []
            for r in rows:
                mid = r["model_id"]
                if mid in added and mid not in recmap:
                    rec = to_record(r, now)
                    rec["状态"] = "新增"
                    new_recs.append((mid, rec))
            if new_recs:
                res = run_lark(["base", "+record-batch-create", "--base-token", cfg["base_token"],
                                "--table-id", cfg["table_id"], "--as", "user"],
                               {"create_records": [x[1] for x in new_recs]})
                ids = (res.get("data") or {}).get("record_id_list") or []
                for (mid, _), rid in zip(new_recs, ids):
                    recmap[mid] = rid
                print("created records:", len(ids))

            updates = {}
            changed_ids = {m for m, _ in changed}
            for r in rows:
                mid = r["model_id"]
                if mid in recmap and mid in changed_ids:
                    rec = to_record(r, now)
                    rec["状态"] = "变更"
                    updates[recmap[mid]] = rec
            if updates:
                # batch update in chunks of 100
                items = list(updates.items())
                for i in range(0, len(items), 100):
                    chunk = dict(items[i:i + 100])
                    run_lark(["base", "+record-batch-update", "--base-token", cfg["base_token"],
                              "--table-id", cfg["table_id"], "--as", "user"],
                             {"update_records": chunk})
                print("updated records:", len(updates))
            # delete removed records (scoped to rows this tool created)
            to_delete = [recmap[mid] for mid in removed if mid in recmap]
            if to_delete:
                run_lark(["base", "+record-delete", "--base-token", cfg["base_token"],
                          "--table-id", cfg["table_id"], "--record-id", " ".join(to_delete),
                          "--as", "user", "--yes"])
                for mid in removed:
                    recmap.pop(mid, None)
            save_json(p["record_map"], recmap)
        if cfg.get("webhook_url"):
            notify.notify_changes(cfg, added, removed, changed, now, base_url)

    new_state = {r["model_id"]: key_of(r) for r in rows}
    save_json(p["state"], new_state)
    print(json.dumps({"added": len(added), "removed": len(removed),
                      "changed": len(changed), "total": len(rows),
                      "first_run": first_run, "base_sync": bool(run_lark)},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:  # report through webhook, then fail the task
        cfg = load_config()
        notify.notify_error(cfg, "monitor", repr(exc))
        print(f"MONITOR_ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
