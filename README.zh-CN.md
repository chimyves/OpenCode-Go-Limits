# OpenCode Go Limits Tracker

[English](README.md) | 中文

监控 [OpenCode Go](https://opencode.ai/console/go) 套餐的模型 Limits 变化：**每 2 小时**抓取控制台 Limits 表格与公开 Models API，与上次快照逐字段对比——模型新增/移除、月额度、请求估算、单价、上下文等任一变化，即通过可插拔 webhook 后端（飞书 / Slack / Discord / Telegram / 通用 JSON）推送变更报告，可选同步到飞书多维表格。无变化完全静默。

默认英文（`lang: en`），`lang: zh` 切换中文。纯 Python 标准库，零第三方依赖；可作为 CLI、定时任务或 agent skill 使用。

## 监控口径

| 来源 | 内容 |
|------|------|
| `https://opencode.ai/console/go` 页面 | Limits 表格：Go / Go Plus 月额度($)、每 5 小时估算请求数 |
| `https://opencode.ai/inference/go/v1/models` API | 模型清单：单价(输入/输出 $/1M)、上下文/输出上限、训练数据、ZDR、受限地区、Teams 月额度等 |

两路数据按 `model_id` 合并（页面值优先），共 14 个字段参与变化检测：

`Go月额度 · GoPlus月额度 · Teams月额度 · Go/GoPlus请求·5h · 输入/输出价$/1M · 上下文 · 训练数据 · ZDR · 受限地区 · 精选 · 类型 · 名称`

## 快速开始

```bash
git clone https://github.com/chimyves/OpenCode-Go-Limits.git
cd OpenCode-Go-Limits
cp config.example.json config.json   # 可选：填 webhook 接收告警
python fetch_limits.py               # 第一次运行：抓取并生成基线快照
python monitor.py                    # 第一次运行：建立基线
```

之后定时跑这两条命令即可（cron / 计划任务 / GitHub Actions，见下）。有变化才推送；最近一次变更报告始终写入 `data/report.md`。

## 配置

优先级：**环境变量 > `config.json` > 默认值**。`config.json` 已被 gitignore，密钥不会离开本机。

| config.json 键 | 环境变量 | 说明 |
|----------------|----------|------|
| `notify_backend` | `OCGL_NOTIFY_BACKEND` | 通知后端：`generic`（默认，标准JSON POST）/ `feishu` / `slack` / `discord` / `telegram` / `none` |
| `webhook_url` | `OCGL_WEBHOOK_URL` | webhook 地址（feishu/slack/discord/generic 后端使用） |
| `telegram_bot_token` + `telegram_chat_id` | `OCGL_TELEGRAM_BOT_TOKEN` / `OCGL_TELEGRAM_CHAT_ID` | telegram 后端使用 |
| `base_token` | `OCGL_BASE_TOKEN` | 飞书多维表格 app token（启用 Base 同步） |
| `table_id` | `OCGL_TABLE_ID` | 飞书多维表格 table id |
| `lark_cli` | `OCGL_LARK_CLI` | lark CLI 路径；未配置则跳过 Base 同步，仅对比+通知 |
| `lang` | `OCGL_LANG` | 通知语言：`en`（默认）/ `zh` |
| `data_dir` | `OCGL_DATA_DIR` | 数据目录，默认 `./data` |
| `page_url` / `api_url` | `OCGL_PAGE_URL` / `OCGL_API_URL` | 数据源地址（页面改版前可临时切换） |

无论哪个后端，最近一次变化报告始终写入 `data/report.md`（markdown），任何 agent / 人都能直接消费；`monitor.py` stdout 输出结构化 JSON 摘要（`{"added":n,"removed":n,"changed":n,...}`）。

## 行为细节

- **首次运行**：建立基线。配了 Base 同步则全量写入多维表；发送「监控已启动」消息。
- **后续运行**：逐字段对比 → 新增模型建记录、变更模型更新记录、移除模型删记录 → 推送「变更提醒」（每项 `旧值 → 新值`）。
- **无变化**：不推送、不更新，完全静默。
- **异常**：抓取失败自动重试（间隔 4s）；仍失败时通过 webhook 推错误（fetch / monitor 阶段标注），非零退出码便于调度器感知。

## 数据文件（`data/`，随仓库提交作为公开历史）

| 文件 | 内容 |
|------|------|
| `limits_snapshot.json` | 最近一次抓取的归一化快照 |
| `limits_state.json` | 上次对比基线（model_id → 14 个跟踪字段） |
| `record_map.json` | model_id → 多维表记录 id 映射（仅 Base 同步模式） |
| `report.md` | 最近一次变更报告（永远写，agent 友好） |

## 定时调度（自带即可）

- **cron**：`0 */2 * * * cd /path/to/repo && python fetch_limits.py && python monitor.py`
- **Windows 计划任务**：两个操作或 `.cmd` 包装，用 `pythonw.exe` 无窗口运行
- **GitHub Actions（opt-in）**：本项目自身**不**执行 Actions。想在自己的 fork/仓库每 2 小时运行，把 [`docs/github-actions-monitor.example.yml`](docs/github-actions-monitor.example.yml) 复制为 `.github/workflows/monitor.yml`，可选配置 `OCGL_WEBHOOK_URL` secret。该 workflow 会把快照/状态变更提交回你的仓库，使其成为 Limits 公开历史档案。

## 作为 agent skill 使用

仓库根本身就是一个标准 Agent Skills 技能包（`SKILL.md` + scripts），可导入任何兼容应用：

- **Claude Code / ZCode / OpenCode 等 agent**：clone 或复制本仓库到技能目录（如 `~/.claude/skills/`、`~/.agents/skills/`、`~/.zcode/skills/`）
- **WorkBuddy**：复制到 `~/.workbuddy/skills/`
- 其他任何读取 `SKILL.md` 的应用

安装后可直接对话：*“现在的 Go 额度表”、“最近有什么变化”、“跑一次监控”*——skill 调用 `fetch_limits.py` / `monitor.py` / `scripts/top_models.py` / `scripts/last_changes.py` 并格式化输出。双语（默认英文，支持中文）。

## 飞书多维表同步（可选）

如果你在飞书/Lark 生态内：`notify_backend: feishu` + 自定义机器人 webhook，可选配 `base_token` / `table_id` / `lark_cli` 把变化镜像到多维表格（列结构见 [docs/base-schema.md](docs/base-schema.md)）。不配置则完全供应商中立。

## License

[MIT](LICENSE)
