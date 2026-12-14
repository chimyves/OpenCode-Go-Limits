---
name: opencode-go-limits
description: Track OpenCode Go plan model limits. Fetch the console Limits table and models API, diff against the previous snapshot, show current limits or recent changes, optionally push webhook alerts and sync a Feishu Base. Use when the user asks about OpenCode Go limits, model quotas, pricing or context changes, or wants to run/check the limits monitor.
description_zh: "监控 OpenCode Go 套餐模型 Limits：抓取控制台额度表与 Models API，对比上次快照，查询当前额度、单价、上下文或最近变更；可选 webhook 告警与飞书多维表同步。"
description_en: "Track OpenCode Go plan model limits: fetch the console Limits table and models API, diff against the previous snapshot, query current quotas, pricing or context sizes, or show recent changes; optional webhook alerts and Feishu Base sync."
version: 1.1.0
---

# OpenCode Go Limits

Monitor for the OpenCode Go plan's model limits. The repo root is the working
directory; config comes from `config.json` / `OCGL_*` env vars, data lives in `data/`.
English is the default language (`lang: en`); set `lang: zh` for Chinese messages.

## Commands

```bash
# Fetch latest limits (console page + models API -> data/limits_snapshot.json)
python fetch_limits.py

# Diff against the previous baseline; optional Base sync + webhook alert on change
python monitor.py

# Show current TOP-N cheapest models by blended price (input+output $/1M)
python scripts/top_models.py --top 10 --by total

# Show what changed since the last monitor run
python scripts/last_changes.py --markdown
```

Both entry points report errors through the configured webhook (fetch/monitor
stage labeled) and exit non-zero on failure.

## What users can ask for

- "current Go limits" / "现在的 Go 额度表" → `python fetch_limits.py`, then
  `python scripts/top_models.py` and paste the table.
- "recent changes" / "最近有什么变化" → `python scripts/last_changes.py --markdown`
  (or read `data/report.md`).
- "run the monitor" / "跑一次监控" → `fetch_limits.py` then `monitor.py`,
  then summarize the JSON summary from stdout.

## Fields tracked per model

`monthly_limit_go, monthly_limit_go_plus, api_monthly_go_teams,
est_requests_5h_go, est_requests_5h_go_plus, price_input_per_1m,
price_output_per_1m, context_limit, training, zdr, limited_regions,
featured, type, name`

## Notes

- Config precedence: env (`OCGL_*`) > `config.json` > defaults. See README.
- First run establishes the baseline (no change alert).
- Notification backends: `generic` (default) / `feishu` / `slack` / `discord` /
  `telegram` / `none`; the latest change report is always written to `data/report.md`.
- Scheduling is bring-your-own: cron, Windows Task Scheduler, or the opt-in
  GitHub Actions template in `docs/github-actions-monitor.example.yml`.
