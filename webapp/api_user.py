"""REST API профиля, бонусов, карточек и глобального топа."""
from aiohttp import web

from config.difficulties import DIFFICULTIES, get_difficulty
from config.game_data import DRIVERS, STYLES, TEAMS, TIRES
from config.settings import CONFIG
from core.cards_service import get_user_collection, open_pack
from database import settings_repo, users_repo
from webapp.auth import extract_request_user


async def api_bootstrap(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    cfg = settings_repo.get_all_settings()
    uid = int(user["id"])
    return web.json_response(
        {
            "user": {
                "id": uid,
                "name": user["name"],
                "username": user.get("username", ""),
                "coins": int(user["coins"]),
                "points": int(user["points"]),
                "wins": int(user.get("wins", 0)),
                "races": int(user.get("races", 0)),
                "active": int(user["active"]),
                "active_driver": DRIVERS[int(user["active"])]["name"],
                "active_rating": users_repo.get_card_driver_rating(uid, int(user["active"])),
                "is_admin": CONFIG.is_admin(uid),
            },
            "pack_price": int(cfg["pack_price"]),
            "daily_bonus": int(cfg["daily_bonus"]),
            "maintenance_mode": bool(int(cfg["maintenance_mode"])),
            "difficulties": [
                {
                    "code": code,
                    "label": meta["label"],
                    "budget": int(get_difficulty(code, cfg)["budget"]),
                    "description": meta["description"],
                }
                for code, meta in DIFFICULTIES.items()
            ],
            "teams": [
                {
                    "idx": idx,
                    "name": t["name"],
                    "engine": t["engine"],
                    "aero": t["aero"],
                    "chassis": t["chassis"],
                    "rel": t["rel"],
                    "color": t.get("color", "#64c4ff"),
                }
                for idx, t in enumerate(TEAMS)
            ],
            "tires": TIRES,
            "styles": {k: {"label": v[0], "bonus": v[1], "risk": v[2]} for k, v in STYLES.items()},
        }
    )


async def api_daily(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    bonus = int(settings_repo.get_setting("daily_bonus", 500))
    ok, rem = users_repo.claim_daily(int(user["id"]), bonus)
    updated = users_repo.get_user(int(user["id"]))
    return web.json_response(
        {
            "ok": ok,
            "bonus": bonus,
            "remaining_seconds": rem,
            "coins": int(updated["coins"]) if updated else int(user["coins"]),
            "message": f"+{bonus} монет!" if ok else "Бонус уже получен сегодня.",
        }
    )


async def api_pack(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    ok, msg, card = open_pack(int(user["id"]))
    updated = users_repo.get_user(int(user["id"]))
    return web.json_response(
        {
            "ok": ok,
            "message": msg,
            "card": card,
            "coins": int(updated["coins"]) if updated else int(user["coins"]),
        },
        status=200 if ok else 400,
    )


async def api_cards(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    return web.json_response({"cards": get_user_collection(int(user["id"]))})


async def api_use_card(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    body = await request.json()
    driver_id = int(body.get("driver_id", -1))
    ok = users_repo.set_active_driver(int(user["id"]), driver_id)
    if not ok:
        return web.json_response({"ok": False, "message": "Карточка не найдена в коллекции"}, status=400)
    return web.json_response(
        {
            "ok": True,
            "driver_id": driver_id,
            "name": DRIVERS[driver_id]["name"],
            "rating": users_repo.get_card_driver_rating(int(user["id"]), driver_id),
        }
    )


async def api_top(request: web.Request) -> web.Response:
    extract_request_user(request)
    return web.json_response({"top": users_repo.get_leaderboard(20)})
