# OpenCode Go Limits Tracker

English | [中文](README.zh-CN.md)

Tracks model-limit changes on the [OpenCode Go](https://opencode.ai/console/go) plan: every 2 hours it scrapes the console Limits table and the public Models API, diffs field-by-field against the previous snapshot — model added/removed, monthly limits, request estimates, unit prices, context size — and delivers a change report through a pluggable webhook backend (Feishu, Slack, Discord, Telegram, or plain JSON), with optional sync to a Feishu Base table. Completely silent when nothing changed.

English by default (`lang: en`); Chinese messages via `lang: zh`. Pure Python standard library, zero third-party dependencies. Works as a CLI, a cron/Task Scheduler job, or an agent skill.

## What is tracked

| Source | Data |
|--------|------|
| `https://opencode.ai/console/go` page | Limits table: Go / Go Plus monthly limits ($), estimated requests per 5h |
| `https://opencode.ai/inference/go/v1/models` API | Model catalog: unit prices (input/output $/1M), context/output limits, training data, ZDR, region restrictions, Teams monthly usage |

Both sources are merged by `model_id` (page values win). 14 fields participate in change detection:

`Go limit · Go Plus limit · Teams limit · Go/GoPlus req per 5h · input/output $/1M · context · training · ZDR · region-limited · featured · type · name`

## Quick start

```bash
git clone https://github.com/chimyves/OpenCode-Go-Limits.git
cd OpenCode-Go-Limits
cp config.example.json config.json   # optional: add your webhook for alerts
python fetch_limits.py               # first run: fetch and build the baseline snapshot
python monitor.py                    # first run: establish baseline
```

Schedule those two commands afterwards (cron / Task Scheduler / GitHub Actions — see below). Alerts fire only on change; the latest change report is always written to `data/report.md`.

## Configuration

Priority: **environment variables > `config.json` > defaults**. `config.json` is gitignored, so secrets never leave your machine.

| config.json key | Env var | Purpose |
|-----------------|---------|---------|
| `notify_backend` | `OCGL_NOTIFY_BACKEND` | Delivery backend: `generic` (default, plain JSON POST) / `feishu` / `slack` / `discord` / `telegram` / `none` |
| `webhook_url` | `OCGL_WEBHOOK_URL` | Webhook URL (feishu/slack/discord/generic backends) |
| `telegram_bot_token` + `telegram_chat_id` | `OCGL_TELEGRAM_BOT_TOKEN` / `OCGL_TELEGRAM_CHAT_ID` | telegram backend |
| `base_token` | `OCGL_BASE_TOKEN` | Feishu Base app token (enables Base sync; China-friendly extra) |
| `table_id` | `OCGL_TABLE_ID` | Feishu Base table id |
| `lark_cli` | `OCGL_LARK_CLI` | Path to a lark CLI; unset -> Base sync skipped, diff+notify only |
| `lang` | `OCGL_LANG` | Message language: `en` (default) / `zh` |
| `data_dir` | `OCGL_DATA_DIR` | Data dir (snapshot/state/record map), default `./data` |
| `page_url` / `api_url` | `OCGL_PAGE_URL` / `OCGL_API_URL` | Source URLs (switch temporarily if the page redesigns) |

Regardless of backend, the latest change report is always written to `data/report.md` (markdown), consumable by any agent or human; `monitor.py` prints a structured JSON summary on stdout (`{"added":n,"removed":n,"changed":n,...}`).

## Behaviour details

- **First run**: baseline is established. With Base sync configured, all models are written to the table; a "monitor started" message is sent.
- **Later runs**: `diff(snapshot, state)` per field -> create records for new models, update changed ones, delete removed ones -> send a change alert with `old → new` details per field.
- **No change**: nothing pushed, nothing updated — fully silent.
- **Errors**: fetch retries (4s apart); on persistent failure an error message is pushed through the webhook (fetch / monitor stage labeled) and the process exits non-zero so schedulers notice.

## Data files (`data/`, committed as public history)

| File | Content |
|------|---------|
| `limits_snapshot.json` | Latest normalized snapshot (fetch time, sources, per-model details) |
| `limits_state.json` | Previous diff baseline (model_id -> 14 tracked fields) |
| `record_map.json` | model_id -> Base record id map (only in Base-sync mode) |
| `report.md` | Latest change report (always written, agent-friendly) |

## Scheduling (bring your own)

- **cron**: `0 */2 * * * cd /path/to/repo && python fetch_limits.py && python monitor.py`
- **Windows Task Scheduler**: two actions or a `.cmd` wrapper, `pythonw.exe` for windowless runs
- **GitHub Actions (opt-in)**: this project itself does **not** run Actions. To run it on your own fork/repo every 2 hours, copy [`docs/github-actions-monitor.example.yml`](docs/github-actions-monitor.example.yml) to `.github/workflows/monitor.yml` and optionally set the `OCGL_WEBHOOK_URL` secret. The workflow commits snapshot/state changes back to your repo, turning it into a public Limits history archive.

## Use as an agent skill

The repo root is itself a standard Agent Skills package (`SKILL.md` + scripts at the root), importable into any compatible app:

- **Claude Code / ZCode / OpenCode agents**: clone or copy this repo into your skills directory (e.g. `~/.claude/skills/`, `~/.agents/skills/`, `~/.zcode/skills/`)
- **WorkBuddy**: copy into `~/.workbuddy/skills/`
- Anything else that reads `SKILL.md`

Once installed, users can ask: *"current Go limits"*, *"recent changes"*, *"run the monitor"* — the skill runs `fetch_limits.py` / `monitor.py` / `scripts/top_models.py` / `scripts/last_changes.py` and formats the output. Bilingual (English default, Chinese supported).

## Feishu Base sync (optional, China-friendly)

If you live in the Feishu/Lark ecosystem, set `notify_backend: feishu`, `webhook_url` to a custom-bot webhook, and optionally `base_token` / `table_id` / `lark_cli` to mirror changes into a Base table (column schema in [docs/base-schema.md](docs/base-schema.md)). Without them, the tool is fully provider-neutral.

## License

[MIT](LICENSE)
