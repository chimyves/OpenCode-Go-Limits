# -*- coding: utf-8 -*-
"""Pluggable change notifications: feishu / slack / discord / telegram / generic / none.

Every notification is first rendered as a structured message
(title, color, markdown body), then delivered by the configured backend:

  notify.backend = feishu   Feishu/Lark custom-bot webhook interactive card (lark_md)
                = slack    Slack Incoming Webhook (mrkdwn)
                = discord  Discord webhook (content, markdown-ish)
                = telegram Telegram Bot API sendMessage (bot_token + chat_id)
                = generic  POST {"title","color","body_md"} JSON to any URL
                = none     no delivery; report still written to data/report.md

Regardless of backend, the latest change report is always written to
data/report.md so agents/humans can consume it without any webhook.
"""
import json
import os
import urllib.request

STRINGS = {
    "zh": {
        "change_title": "🟢 OpenCode Go Limits 变更提醒",
        "start_title": "🟢 OpenCode Go Limits 监控已启动",
        "error_title": "⚠️ Limits 监控异常",
        "fetched_at": "🕐 抓取时间",
        "added": "🆕 新增", "removed": "🗑️ 移除", "changed": "✏️ 变更",
        "added_hdr": "🆕 **新增模型（%d）**",
        "removed_hdr": "🗑️ **移除模型（%d）**",
        "changed_hdr": "✏️ **变更模型（%d）**",
        "more": "• …另有 %d 个模型变更",
        "started_body": "✅ 已写入 **%d** 个模型到多维表\n🕐 启动时间：**%s**\n⏰ 定时自动检查，有变化会及时通知。",
        "started_body_nosync": "✅ 已建立基线快照：**%d** 个模型\n🕐 启动时间：**%s**\n⏰ 定时自动检查，有变化会及时通知。",
        "error_body": "**%s 阶段失败**：%s",
        "check_page": "页面结构可能已改版，请人工检查 [Limits 页面](%s)",
    },
    "en": {
        "change_title": "🟢 OpenCode Go Limits Change Alert",
        "start_title": "🟢 OpenCode Go Limits Monitor Started",
        "error_title": "⚠️ Limits Monitor Error",
        "fetched_at": "🕐 Fetched at",
        "added": "🆕 Added", "removed": "🗑️ Removed", "changed": "✏️ Changed",
        "added_hdr": "🆕 **Added models (%d)**",
        "removed_hdr": "🗑️ **Removed models (%d)**",
        "changed_hdr": "✏️ **Changed models (%d)**",
        "more": "• …and %d more changed",
        "started_body": "✅ Wrote **%d** models to the Base table\n🕐 Started at: **%s**\n⏰ Checks run on schedule; you'll be notified on any change.",
        "started_body_nosync": "✅ Baseline snapshot created: **%d** models\n🕐 Started at: **%s**\n⏰ Checks run on schedule; you'll be notified on any change.",
        "error_body": "**%s stage failed**: %s",
        "check_page": "Page layout may have changed; check the [Limits page](%s) manually.",
    },
}

FIELD_LABELS = {
    "zh": {
        "monthly_limit_go": "Go月额度", "monthly_limit_go_plus": "GoPlus月额度",
        "api_monthly_go_teams": "Teams月额度",
        "est_requests_5h_go": "Go请求/5h", "est_requests_5h_go_plus": "GoPlus请求/5h",
        "price_input_per_1m": "输入价$/1M", "price_output_per_1m": "输出价$/1M",
        "context_limit": "上下文", "training": "训练数据", "zdr": "ZDR",
        "limited_regions": "受限地区", "featured": "精选", "type": "类型", "name": "名称",
    },
    "en": {
        "monthly_limit_go": "Go limit($)", "monthly_limit_go_plus": "Go Plus limit($)",
        "api_monthly_go_teams": "Teams limit($)",
        "est_requests_5h_go": "Go req/5h", "est_requests_5h_go_plus": "Go Plus req/5h",
        "price_input_per_1m": "Input $/1M", "price_output_per_1m": "Output $/1M",
        "context_limit": "Context", "training": "Training", "zdr": "ZDR",
        "limited_regions": "Region-limited", "featured": "Featured",
        "type": "Type", "name": "Name",
    },
}


def s(lang, key):
    return STRINGS.get(lang, STRINGS["en"])[key]


def label(lang, key):
    return FIELD_LABELS.get(lang, FIELD_LABELS["en"]).get(key, key)


# ---------------------------- message builders ----------------------------
# A "message" is (title, color, body_md); backends render/deliver it.

def build_change(lang, added, removed, changed, now, base_url):
    if not (added or removed or changed):
        return None
    n_add, n_rm, n_ch = len(added), len(removed), len(changed)
    lines = [
        "%s：**%s**" % (s(lang, "fetched_at"), now),
        "%s **%d**　%s **%d**　%s **%d**" % (
            s(lang, "added"), n_add, s(lang, "removed"), n_rm,
            s(lang, "changed"), n_ch),
        "",
    ]
    if added:
        lines.append(s(lang, "added_hdr") % n_add)
        lines += ["• %s" % m for m in added]
        lines.append("")
    if removed:
        lines.append(s(lang, "removed_hdr") % n_rm)
        lines += ["• %s" % m for m in removed]
        lines.append("")
    if changed:
        lines.append(s(lang, "changed_hdr") % n_ch)
        for mid, d in changed[:20]:
            parts = ["%s `%s → %s`" % (label(lang, k), o, n) for k, (o, n) in d.items()]
            lines.append("• **%s**：%s" % (mid, "；".join(parts)))
        if len(changed) > 20:
            lines.append(s(lang, "more") % (len(changed) - 20))
    if base_url:
        lines += ["", "[📊 %s](%s)" % (_base_label(lang), base_url)]
    return (s(lang, "change_title"), "blue", "\n".join(lines))


def _base_label(lang):
    return "打开多维表 / Open Base" if lang == "zh" else "Open Base"


def build_started(lang, count, now, synced):
    body = (s(lang, "started_body") if synced else s(lang, "started_body_nosync")) \
        % (count, now)
    return (s(lang, "start_title"), "turquoise", body)


def build_error(lang, stage, message):
    return (s(lang, "error_title"), "red",
            s(lang, "error_body") % (stage, message))


# ---------------------------- backends ----------------------------

def _post(url, payload, timeout=15):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def _send_feishu(cfg, title, color, body_md):
    elements = [{"tag": "div", "text": {"tag": "lark_md", "content": body_md}}]
    base_url = ""
    if cfg.get("base_token") and cfg.get("table_id"):
        base_url = ("https://my.feishu.cn/base/%s?table=%s"
                    % (cfg["base_token"], cfg["table_id"]))
        elements.append({
            "tag": "action",
            "actions": [{"tag": "button",
                         "text": {"tag": "plain_text",
                                  "content": _base_label(cfg["lang"])},
                         "url": base_url, "type": "primary"}],
        })
    return _post(cfg["webhook_url"], {
        "msg_type": "interactive",
        "card": {
            "config": {"wide_screen_mode": True},
            "header": {"title": {"tag": "plain_text", "content": title},
                       "template": color},
            "elements": elements,
        },
    })


def _send_slack(cfg, title, color, body_md):
    color_map = {"blue": "#0052cc", "turquoise": "#2eb886", "red": "#d00000"}
    return _post(cfg["webhook_url"], {
        "username": "opencode-go-limits",
        "attachments": [{"color": color_map.get(color, "#0052cc"),
                         "title": title, "text": body_md}],
    })


def _send_discord(cfg, title, color, body_md):
    # Discord content cap is 2000 chars; keep the tail of details.
    text = "**%s**\n%s" % (title, body_md)
    if len(text) > 1990:
        text = text[:1990] + "…"
    return _post(cfg["webhook_url"], {"content": text})


def _send_telegram(cfg, title, color, body_md):
    api = "https://api.telegram.org/bot%s/sendMessage" % cfg["telegram_bot_token"]
    return _post(api, {
        "chat_id": cfg["telegram_chat_id"],
        "text": "*%s*\n%s" % (title, body_md),
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    })


def _send_generic(cfg, title, color, body_md):
    return _post(cfg["webhook_url"],
                 {"title": title, "color": color, "body_md": body_md})


BACKENDS = {
    "feishu": ("webhook_url", _send_feishu),
    "slack": ("webhook_url", _send_slack),
    "discord": ("webhook_url", _send_discord),
    "telegram": ("telegram_bot_token", _send_telegram),
    "generic": ("webhook_url", _send_generic),
}


def deliver(cfg, message):
    """Send (title, color, body_md) via the configured backend. Returns bool."""
    backend = cfg.get("notify_backend") or "generic"
    if backend == "none":
        return False
    entry = BACKENDS.get(backend)
    if not entry or not cfg.get(entry[0]):
        return False
    title, color, body_md = message
    try:
        entry[1](cfg, title, color, body_md)
        return True
    except Exception:
        return False


def write_report(cfg, message):
    """Always persist the latest message as data/report.md (agent-friendly)."""
    from config import paths
    title, color, body_md = message
    p = paths(cfg)
    report = os.path.join(cfg["data_dir"], "report.md")
    with open(report, "w", encoding="utf-8") as f:
        f.write("# %s\n\n%s\n" % (title, body_md))
    return report


# ---------------------------- public API ----------------------------

def notify_changes(cfg, added, removed, changed, now, base_url=None):
    msg = build_change(cfg["lang"], added, removed, changed, now, base_url)
    if msg is None:
        return False
    write_report(cfg, msg)
    return deliver(cfg, msg)


def notify_started(cfg, count, now, synced, base_url=None):
    msg = build_started(cfg["lang"], count, now, synced)
    write_report(cfg, msg)
    return deliver(cfg, msg)


def notify_error(cfg, stage, message):
    if not cfg.get("webhook_url") and not cfg.get("telegram_bot_token"):
        return False
    msg = build_error(cfg["lang"], stage, message)
    write_report(cfg, msg)
    return deliver(cfg, msg)
