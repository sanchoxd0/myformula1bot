"""REST API админ-панели в Mini App (защищено проверкой ADMIN_IDS)."""
import asyncio

from aiohttp import web

from config.economy import SETTING_META
from config.settings import CONFIG
from core.season_service import mark_ready_or_simulate
from database import create_backup, get_recent_history, seasons_repo, settings_repo, users_repo
from webapp.auth import extract_request_user


def _require_admin(request: web.Request) -> dict:
    user = extract_request_user(request)
    if not CONFIG.is_admin(int(user["id"])):
        raise web.HTTPForbidden(
            text='{"error":"Доступ только для администраторов"}',
            content_type="application/json",
        )
    return user


async def api_admin_overview(request: web.Request) -> web.Response:
    _require_admin(request)
    cfg = settings_repo.get_all_settings()
    settings_list = [
        {
            "key": k,
            "label": meta[0],
            "kind": meta[1],
            "min": meta[2],
            "max": meta[3],
            "value": cfg[k],
        }
        for k, meta in SETTING_META.items()
    ]
    return web.json_response(
        {
            "stats": {
                **users_repo.count_users(),
                "seasons": seasons_repo.count_seasons(),
                "webapp_url": CONFIG.webapp_url,
            },
            "settings": settings_list,
            "users": users_repo.list_users(limit=40, search=request.query.get("q", "")),
            "seasons": seasons_repo.list_seasons(limit=30),
            "history": get_recent_history(limit=12),
        }
    )


async def api_admin_update_setting(request: web.Request) -> web.Response:
    _require_admin(request)
    body = await request.json()
    key = str(body.get("key", ""))
    value = body.get("value")
    if key not in SETTING_META:
        return web.json_response({"ok": False, "message": "Неизвестный параметр"}, status=400)
    try:
        parsed = settings_repo.set_setting(key, value)
        return web.json_response({"ok": True, "key": key, "value": parsed})
    except ValueError as exc:
        return web.json_response({"ok": False, "message": str(exc)}, status=400)


async def api_admin_reset_settings(request: web.Request) -> web.Response:
    _require_admin(request)
    settings_repo.reset_settings()
    return web.json_response({"ok": True, "message": "Настройки сброшены"})


async def api_admin_user_action(request: web.Request) -> web.Response:
    _require_admin(request)
    body = await request.json()
    uid = int(body.get("user_id", 0))
    action = str(body.get("action", ""))
    if action == "add_coins":
        users_repo.add_coins(uid, int(body.get("amount", 0)))
        return web.json_response({"ok": True, "message": "Баланс обновлён"})
    if action == "set_coins":
        users_repo.set_coins(uid, int(body.get("amount", 0)))
        return web.json_response({"ok": True, "message": "Баланс установлен"})
    if action == "ban":
        users_repo.set_banned(uid, True)
        return web.json_response({"ok": True, "message": "Игрок заблокирован"})
    if action == "unban":
        users_repo.set_banned(uid, False)
        return web.json_response({"ok": True, "message": "Игрок разблокирован"})
    return web.json_response({"ok": False, "message": "Неизвестное действие"}, status=400)


async def api_admin_season_action(request: web.Request) -> web.Response:
    _require_admin(request)
    body = await request.json()
    chat_id = int(body.get("chat_id", 0))
    action = str(body.get("action", ""))
    if action == "delete":
        ok = seasons_repo.delete_season(chat_id)
        return web.json_response({"ok": ok, "message": "Сезон удалён" if ok else "Не найден"})
    if action == "force_gp":
        s = seasons_repo.load_season(chat_id)
        if not s:
            return web.json_response({"ok": False, "message": "Сезон не найден"}, status=404)
        status, data = mark_ready_or_simulate(chat_id, int(s["owner"]), force=True)
        return web.json_response({"ok": status == "simulated", "message": data.get("message") or f"Этап {data.get('round')} проведён"})
    return web.json_response({"ok": False, "message": "Неизвестное действие"}, status=400)


async def api_admin_backup(request: web.Request) -> web.Response:
    _require_admin(request)
    path = create_backup()
    return web.json_response({"ok": True, "path": path, "message": "Резервная копия создана"})


async def api_admin_broadcast(request: web.Request) -> web.Response:
    _require_admin(request)
    body = await request.json()
    text = str(body.get("text", "")).strip()
    if not text:
        return web.json_response({"ok": False, "message": "Введите текст рассылки"}, status=400)
    bot = request.app.get("bot")
    if bot is None:
        return web.json_response({"ok": False, "message": "Бот не подключён"}, status=400)
    ids = users_repo.list_all_user_ids()
    sent, failed = 0, 0
    for uid in ids:
        try:
            await bot.send_message(uid, f"📢 Объявление:\n\n{text}")
            sent += 1
            await asyncio.sleep(0.04)
        except Exception:
            failed += 1
    return web.json_response({"ok": True, "sent": sent, "failed": failed})
