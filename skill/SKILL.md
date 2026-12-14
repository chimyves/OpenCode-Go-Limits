---
name: opencode-go-limits
description: Track OpenCode Go plan model limits. Fetch the console Limits table and models API, diff against the previous snapshot, show current limits or recent changes, optionally sync to Feishu Base and push webhook cards. Use when the user asks about OpenCode Go limits, model quotas, pricing changes, or wants to run/check the limits monitor.
description_zh: "监控 OpenCode Go 套餐模型 Limits：抓取控制台额度表与 Models API，对比上次快照，查询当前额度、单价、上下文，或查看最近变更；可同步飞书多维表格并推送变更卡片。"
description_en: "Track OpenCode Go plan model limits: fetch the console Limits table and models API, diff against the previous snapshot, query current quotas, pricing, context sizes, or show recent changes; optionally syncs a Feishu Base and pushes change cards."
version: 1.0.0
---

# OpenCode Go Limits | OpenCode Go 额度监控

Bilingual monitor for the OpenCode Go plan's model limits. Runs from the repo at
`D:\Projects\OpenCode-Go-Limits` (config in `config.json`, data in `data/`).

## Commands

```bash
# Fetch the latest limits (console page + models API -> data/limits_snapshot.json)
python fetch_limits.py

# Diff against the previous baseline; syncs Feishu Base and notifies on change
python monitor.py

# Show the current TOP-N cheapest models by blended price (input+output per 1M)
python scripts/top_models.py --top 10 --by total

# Show what changed in the last monitor run (reads data/limits_state.json vs snapshot)
python scripts/last_changes.py --markdown
```

Always run with the repo root as the working directory. Both fetch and monitor
report errors through the configured webhook and exit non-zero on failure.

## What users can ask for

- "现在的 Go 额度表" / "current Go limits" → run `fetch_limits.py` then
  `scripts/top_models.py` and paste the table.
- "最近有什么变化" / "recent changes" → run `scripts/last_changes.py --markdown`.
- "跑一次监控" / "run the monitor" → run `fetch_limits.py` then `monitor.py`,
  then summarize the diff JSON from stdout.

## Fields tracked per model

`monthly_limit_go, monthly_limit_go_plus, api_monthly_go_teams,
est_requests_5h_go, est_requests_5h_go_plus, price_input_per_1m,
price_output_per_1m, context_limit, training, zdr, limited_regions,
featured, type, name`

## Notes

- Configuration precedence: env (`OCGL_*`) > `config.json` > defaults. See repo README.
- First run establishes the baseline (no change card). Base sync requires a lark CLI.
- `lang: zh|en` in `config.json` switches card language.
