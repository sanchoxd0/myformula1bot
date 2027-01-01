"""Проверка подписи Telegram WebApp initData (HMAC-SHA256) и dev-режим для локальной проверки."""
import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

from aiohttp import web

from config.settings import CONFIG
from database import users_repo


def verify_init_data(init_data: str, bot_token: str, max_age_seconds: int = 86400) -> dict | None:
    if not init_data or not bot_token:
        return None
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        return None

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    calc_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc_hash, received_hash):
        return None

    auth_date = int(pairs.get("auth_date", "0") or "0")
    if max_age_seconds and auth_date and (time.time() - auth_date) > max_age_seconds:
        return None

    user_raw = pairs.get("user")
    if not user_raw:
        return None
    try:
        user_data = json.loads(user_raw)
    except json.JSONDecodeError:
        return None

    return {
        "user": user_data,
        "chat_id": pairs.get("chat_instance") or None,
        "start_param": pairs.get("start_param") or "",
    }


def extract_request_user(request: web.Request) -> dict:
    """Возвращает авторизованного пользователя Telegram или dev-пользователя при WEBAPP_DEV_MODE=true."""
    init_data = request.headers.get("X-Telegram-Init-Data", "")
    if init_data and CONFIG.bot_token:
        verified = verify_init_data(init_data, CONFIG.bot_token)
        if verified and verified.get("user"):
            tu = verified["user"]
            uid = int(tu["id"])
            full_name = " ".join(p for p in [tu.get("first_name", ""), tu.get("last_name", "")] if p).strip() or f"Player {uid}"
            user = users_repo.ensure_user(uid, full_name, tu.get("username", ""))
            if user.get("banned") and not CONFIG.is_admin(uid):
                raise web.HTTPForbidden(text=json.dumps({"error": "Аккаунт заблокирован"}, ensure_ascii=False), content_type="application/json")
            return user

    if CONFIG.webapp_dev_mode:
        dev_id = int(request.headers.get("X-Dev-User-Id", "9990001"))
        user = users_repo.ensure_user(dev_id, "Dev Manager", "dev_manager")
        return user

    raise web.HTTPUnauthorized(
        text=json.dumps({"error": "Откройте Mini App через Telegram-бота (или включите WEBAPP_DEV_MODE=true для локального теста)."}, ensure_ascii=False),
        content_type="application/json",
    )
