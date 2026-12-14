# OpenCode Go Limits Tracker

English | [中文](README.md)

Tracks model-limit changes on the [OpenCode Go](https://opencode.ai/console/go) plan: every 2 hours it scrapes the console Limits table and the public Models API, diffs field-by-field against the previous snapshot, and on any change — model added/removed, monthly limits, request estimates, pricing, context size — sends a Feishu (Lark) card and optionally syncs a Feishu Base (multi-dimensional table). Completely silent when nothing changed.

Pure Python standard library. Zero third-party dependencies.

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
cp config.example.json config.json   # fill in your webhook (base_token/table_id optional)
python fetch_limits.py               # first run: fetch and build the baseline snapshot
python monitor.py                    # first run: establish baseline (startup card if webhook set)
```

Schedule those two commands afterwards (Task Scheduler / cron / GitHub Actions). Notifications fire only on change.

## Configuration

Priority: **environment variables > `config.json` > defaults**. `config.json` is gitignored, so secrets never leave your machine.

| config.json key | Env var | Purpose |
|-----------------|---------|---------|
| `notify_backend` | `OCGL_NOTIFY_BACKEND` | Delivery backend: `generic` (default, plain JSON POST) / `feishu` / `slack` / `discord` / `telegram` / `none` |
| `webhook_url` | `OCGL_WEBHOOK_URL` | Webhook URL (feishu/slack/discord/generic backends) |
| `telegram_bot_token` + `telegram_chat_id` | `OCGL_TELEGRAM_BOT_TOKEN` / `OCGL_TELEGRAM_CHAT_ID` | telegram backend |
| `base_token` | `OCGL_BASE_TOKEN` | Feishu Base app token (enables Base sync) |
| `table_id` | `OCGL_TABLE_ID` | Feishu Base table id |
| `lark_cli` | `OCGL_LARK_CLI` | Path to a lark CLI; unset -> Base sync skipped, diff+notify only |
| `lang` | `OCGL_LANG` | Message language: `zh` (default) / `en` |
| `data_dir` | `OCGL_DATA_DIR` | Data dir (snapshot/state/record map), default `./data` |
| `page_url` / `api_url` | `OCGL_PAGE_URL` / `OCGL_API_URL` | Source URLs (switch temporarily if the page redesigns) |

Whichever backend is used, the latest change report is always written to `data/report.md` (markdown), consumable by any agent or human; `monitor.py` prints a structured JSON summary on stdout (`{"added":n,"removed":n,"changed":n,...}`).

### Ways to run

1. **Notify only** (zero config beyond webhook): fetch -> diff -> card on change.
2. **Notify + Feishu Base**: also set `base_token` / `table_id` / `lark_cli`. Added/changed/removed models are created/updated/deleted as Base records; cards carry an "Open Base" button. Column schema in [docs/base-schema.md](docs/base-schema.md).
3. **Hosted on GitHub Actions**: the bundled [`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) runs every 2 hours and commits snapshot/state changes back to the repo — the repository itself becomes a public Limits history archive. Add `OCGL_WEBHOOK_URL` to repo Secrets to also get cards.

## Behaviour details

- **First run**: baseline is established. With Base sync configured, all models are written to the table; a "monitor started" card is sent.
- **Later runs**: `diff(snapshot, state)` per field -> create records for new models, update changed ones (status column marks 变更/changed), delete removed ones -> send a "change alert" card with `old → new` details per field.
- **No change**: nothing pushed, nothing updated — fully silent.
- **Errors**: fetch retries (4s apart); on persistent failure an error card is pushed to the webhook (fetch / monitor stage labeled) and the process exits non-zero so schedulers notice.

## Data files (`data/`, committed as public history)

| File | Content |
|------|---------|
| `limits_snapshot.json` | Latest normalized snapshot (fetch time, sources, per-model details) |
| `limits_state.json` | Previous diff baseline (model_id -> 14 tracked fields) |
| `record_map.json` | model_id -> Feishu record id map (only in Base-sync mode) |

## Use as a WorkBuddy skill

The `skill/` directory is a bilingual importable [WorkBuddy](https://workbuddy.app) skill pack exposing this monitor as conversational commands: on-demand fetch, query current limits, show recent changes. See [skill/SKILL.md](skill/SKILL.md).

## License

[MIT](LICENSE)
