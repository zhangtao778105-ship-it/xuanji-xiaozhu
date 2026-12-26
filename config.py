# -*- coding: utf-8 -*-
"""全局配置"""

import os

# 尝试加载 .env 文件
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env'))
except ImportError:
    pass

# 服务配置
HOST = "0.0.0.0"
# 端口：默认 9090（本地 / Docker / fly.io / natapp 隧道一致）
# 腾讯云 SCF 要求监听 9000，部署时用 PORT=9000 覆盖（见 scf_bootstrap）
PORT = int(os.environ.get("PORT", "9090"))
DEBUG = False

# 项目路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')
STATIC_DIR = os.path.join(BASE_DIR, 'static')

# 时区配置（PythonAnywhere 是 UTC，需显式设为东八区）
TIMEZONE = os.environ.get("TIMEZONE", "Asia/Shanghai")

# 道长配置
PRIEST_NAME = "凤年真人"
PRIEST_TITLE = "玄机小筑 · 掌院真人"
SITE_TITLE = "玄机小筑"

# AI 配置（从环境变量读取）
AI_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")


def ai_enabled():
    """旧部署即使仍有密钥和旧开关，也默认只读本地文案。"""
    return (os.environ.get("XUANJI_READING_MODE", "static").strip().lower() == "ai"
            and os.environ.get("AI_API_ENABLED", "false").strip().lower() == "true"
            and bool(os.environ.get("DEEPSEEK_API_KEY", "").strip()))


AI_API_ENABLED = ai_enabled()
AI_API_MODEL = os.environ.get("AI_API_MODEL", "deepseek-chat")
AI_CACHE_TTL_DAYS = int(os.environ.get("AI_CACHE_TTL_DAYS", "90"))
