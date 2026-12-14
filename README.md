# OpenCode Go Limits Tracker

[English](README.en.md) | 中文

监控 [OpenCode Go](https://opencode.ai/console/go) 套餐的模型 Limits 变化：**每 2 小时**抓取控制台 Limits 表格与公开 Models API，与上次快照逐字段对比——模型新增/移除、月额度、请求估算、单价、上下文等任一变化，推送飞书卡片并可同步到飞书多维表格。无变化完全静默。

纯 Python 标准库，零第三方依赖。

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
cp config.example.json config.json   # 填入你的 webhook（可选 base_token/table_id）
python fetch_limits.py               # 第一次运行：抓取并生成基线快照
python monitor.py                    # 第一次运行：建立基线（有 webhook 会推启动卡片）
```

之后定时跑这两条命令即可（计划任务 / cron / GitHub Actions 均可）。有变化才推送，无变化只写日志静默。

## 配置

配置优先级：**环境变量 > `config.json` > 默认值**。`config.json` 已被 gitignore，不会泄漏密钥。

| config.json 键 | 环境变量 | 说明 |
|----------------|----------|------|
| `notify_backend` | `OCGL_NOTIFY_BACKEND` | 通知后端：`generic`（默认，POST 标准JSON）/ `feishu` / `slack` / `discord` / `telegram` / `none` |
| `webhook_url` | `OCGL_WEBHOOK_URL` | webhook 地址（feishu/slack/discord/generic 后端使用） |
| `telegram_bot_token` + `telegram_chat_id` | `OCGL_TELEGRAM_BOT_TOKEN` / `OCGL_TELEGRAM_CHAT_ID` | telegram 后端使用 |
| `base_token` | `OCGL_BASE_TOKEN` | 飞书多维表格 app token（启用 Base 同步） |
| `table_id` | `OCGL_TABLE_ID` | 飞书多维表格 table id |
| `lark_cli` | `OCGL_LARK_CLI` | lark CLI 路径；未配置则跳过 Base 同步，仅对比+通知 |
| `lang` | `OCGL_LANG` | 通知语言：`zh`（默认）/ `en` |
| `data_dir` | `OCGL_DATA_DIR` | 数据目录（快照/状态/记录映射），默认 `./data` |
| `page_url` / `api_url` | `OCGL_PAGE_URL` / `OCGL_API_URL` | 数据源地址（页面改版前可临时切换） |

无论哪个后端，最近一次变化报告始终写入 `data/report.md`（markdown），任何 agent / 人都能直接消费；`monitor.py` stdout 输出结构化 JSON 摘要（`{"added":n,"removed":n,"changed":n,...}`）。

### 运行形态

1. **纯通知**（零配置）：只填 `webhook_url`。抓取 → 对比 → 有变化推卡片。
2. **通知 + 飞书多维表**：另配 `base_token` / `table_id` / `lark_cli`。模型变化自动增/改/删多维表记录，卡片附「打开多维表」按钮。多维表列结构见 [docs/base-schema.md](docs/base-schema.md)。
3. **GitHub Actions 托管**：仓库自带 [`.github/workflows/monitor.yml`](.github/workflows/monitor.yml)，每 2 小时自动抓取，快照/状态变更自动提交回仓库——仓库本身成为 Limits 公开历史档案。在 repo Secrets 配 `OCGL_WEBHOOK_URL` 即可同时收通知。

## 行为细节

- **首次运行**：建立基线。配了 Base 同步则全量写入多维表；推「监控已启动」卡片。
- **后续运行**：`diff(snapshot, state)` 逐字段对比 → 新增模型建记录、变更模型更新记录（状态列标「变更」）、移除模型删记录 → 推「变更提醒」卡片（明细每项 `旧值 → 新值`）。
- **无变化**：不推送、不更新记录，完全静默。
- **异常**：抓取失败自动重试（间隔 4s）；仍失败时向 webhook 推「Limits 监控异常」卡片（fetch / monitor 阶段标注），然后以非零退出码结束，便于调度器感知。

## 数据文件（`data/`，随仓库提交作为公开历史）

| 文件 | 内容 |
|------|------|
| `limits_snapshot.json` | 最近一次抓取的归一化快照（含抓取时间、来源、模型明细） |
| `limits_state.json` | 上次对比基线（model_id → 14 个跟踪字段） |
| `record_map.json` | model_id → 飞书记录 id 映射（仅 Base 同步模式产生） |

## 作为 WorkBuddy skill 使用

`skill/` 目录是可导入 [WorkBuddy](https://workbuddy.app) 的技能包（双语），把本监控暴露为对话指令：让 agent 按需触发抓取、查询当前 Limits、查看最近变更。见 [skill/SKILL.md](skill/SKILL.md)。

## License

[MIT](LICENSE)
