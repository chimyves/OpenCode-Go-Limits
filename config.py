# -*- coding: utf-8 -*-
"""Configuration loader: environment variables > config.json > built-in defaults.

Environment variables (prefix OCGL_):
  OCGL_WEBHOOK_URL     Feishu custom-bot webhook for change notifications
  OCGL_BASE_TOKEN      Feishu Base app token (multi-dimensional table)
  OCGL_TABLE_ID        Feishu Base table id
  OCGL_LARK_CLI        Path to lark CLI used for Base sync (workbuddy lark-cli, or any
                       compatible CLI). Empty/missing -> Base sync disabled (diff+notify only)
  OCGL_LANG            Notification language: zh (default) | en
  OCGL_DATA_DIR        Directory for snapshot/state/record_map (default: ./data)
  OCGL_PAGE_URL        Console page to scrape (default: https://opencode.ai/console/go)
  OCGL_API_URL         Models API (default: https://opencode.ai/inference/go/v1/models)
"""
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))

DEFAULTS = {
    "webhook_url": "",
    "base_token": "",
    "table_id": "",
    "lark_cli": "",
    "lang": "zh",
    "data_dir": os.path.join(ROOT, "data"),
    "page_url": "https://opencode.ai/console/go",
    "api_url": "https://opencode.ai/inference/go/v1/models",
    "timeout": 30,
    # notifications: feishu | slack | discord | telegram | generic | none
    "notify_backend": "generic",
    "telegram_bot_token": "",
    "telegram_chat_id": "",
}

_ENV_MAP = {
    "webhook_url": "OCGL_WEBHOOK_URL",
    "base_token": "OCGL_BASE_TOKEN",
    "table_id": "OCGL_TABLE_ID",
    "lark_cli": "OCGL_LARK_CLI",
    "lang": "OCGL_LANG",
    "data_dir": "OCGL_DATA_DIR",
    "page_url": "OCGL_PAGE_URL",
    "api_url": "OCGL_API_URL",
    "notify_backend": "OCGL_NOTIFY_BACKEND",
    "telegram_bot_token": "OCGL_TELEGRAM_BOT_TOKEN",
    "telegram_chat_id": "OCGL_TELEGRAM_CHAT_ID",
}


def load_config(path=None):
    """Merge config.json (if present) with env vars and defaults. Env wins."""
    cfg = dict(DEFAULTS)
    cfg_path = path or os.path.join(ROOT, "config.json")
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, encoding="utf-8") as f:
                user = json.load(f)
            if isinstance(user, dict):
                cfg.update({k: v for k, v in user.items() if k in DEFAULTS and v})
        except (OSError, ValueError):
            pass  # broken config.json -> fall back to defaults + env
    for key, env in _ENV_MAP.items():
        val = os.environ.get(env)
        if val:
            cfg[key] = val
    if not os.path.isabs(cfg["data_dir"]):
        cfg["data_dir"] = os.path.join(ROOT, cfg["data_dir"])
    os.makedirs(cfg["data_dir"], exist_ok=True)
    return cfg


def paths(cfg):
    """Convenience: well-known file locations inside data_dir."""
    d = cfg["data_dir"]
    return {
        "snapshot": os.path.join(d, "limits_snapshot.json"),
        "state": os.path.join(d, "limits_state.json"),
        "record_map": os.path.join(d, "record_map.json"),
        "log": os.path.join(d, "monitor.log"),
    }
