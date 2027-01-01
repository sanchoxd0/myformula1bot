"""REST API карьеры менеджера, отделов, рынка пилотов, ИИ-лаборатории и симуляции Гран-при."""
from aiohttp import web

from core.ai_engine import ai_research_simulation
from core.departments import get_market_candidates, sign_driver
from core.season_service import (
    assign_team,
    create_season,
    get_player_team,
    mark_ready_or_simulate,
    serialize_season_for_api,
    start_department_upgrade,
    update_race_strategy,
)
from database import seasons_repo, settings_repo
from webapp.auth import extract_request_user


def _resolve_season_key(request: web.Request, user: dict, body: dict | None = None) -> int:
    raw = None
    if body and body.get("chat_id") is not None and str(body.get("chat_id")).strip() != "":
        raw = body.get("chat_id")
    elif request.query.get("chat"):
        raw = request.query.get("chat")
    if raw is not None:
        try:
            return int(raw)
        except ValueError:
            pass
    return int(user["id"])


async def api_career_state(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    season_key = _resolve_season_key(request, user)
    season = seasons_repo.load_season(season_key)
    if not season:
        return web.json_response({"has_season": False, "season_key": season_key})
    return web.json_response(
        {
            "has_season": True,
            "season_key": season_key,
            "season": serialize_season_for_api(season, int(user["id"])),
        }
    )


async def api_career_create(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    body = await request.json()
    season_key = _resolve_season_key(request, user, body)
    diff = str(body.get("diff", "mid"))
    team_idx = body.get("team_idx")
    solo = bool(body.get("solo", season_key == int(user["id"])))

    season = create_season(season_key, diff, int(user["id"]), solo=solo)
    if team_idx is not None:
        ok, msg, updated = assign_team(season_key, int(team_idx), int(user["id"]), user["name"])
        if not ok:
            return web.json_response({"ok": False, "message": msg}, status=400)
        season = updated or season

    return web.json_response(
        {
            "ok": True,
            "season_key": season_key,
            "season": serialize_season_for_api(season, int(user["id"])),
        }
    )


async def api_career_join(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    body = await request.json()
    season_key = _resolve_season_key(request, user, body)
    team_idx = int(body.get("team_idx", 0))
    ok, msg, season = assign_team(season_key, team_idx, int(user["id"]), user["name"])
    if not ok or not season:
        return web.json_response({"ok": False, "message": msg}, status=400)
    return web.json_response(
        {
            "ok": True,
            "message": msg,
            "season": serialize_season_for_api(season, int(user["id"])),
        }
    )


async def api_dept_upgrade(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    body = await request.json()
    season_key = _resolve_season_key(request, user, body)
    dept_key = str(body.get("dept", ""))
    rd_mode = str(body.get("rd_mode", "normal"))
    ok, msg = start_department_upgrade(season_key, int(user["id"]), dept_key, rd_mode=rd_mode)
    season = seasons_repo.load_season(season_key)
    return web.json_response(
        {
            "ok": ok,
            "message": msg,
            "season": serialize_season_for_api(season, int(user["id"])) if season else None,
        },
        status=200 if ok else 400,
    )


async def api_ai_research(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    body = await request.json()
    season_key = _resolve_season_key(request, user, body)
    dept_key = str(body.get("dept", "engine"))
    season = seasons_repo.load_season(season_key)
    team = season and get_player_team(season, int(user["id"]))
    if not season or not team:
        return web.json_response({"ok": False, "message": "Нет активной команды"}, status=400)
    sim = ai_research_simulation(season, team, dept_key, settings_repo.get_all_settings())
    return web.json_response({"ok": True, "research": sim})


async def api_strategy(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    body = await request.json()
    season_key = _resolve_season_key(request, user, body)
    ok, msg = update_race_strategy(
        season_key,
        int(user["id"]),
        tire=body.get("tire"),
        style=body.get("style"),
    )
    season = seasons_repo.load_season(season_key)
    return web.json_response(
        {
            "ok": ok,
            "message": msg,
            "season": serialize_season_for_api(season, int(user["id"])) if season else None,
        },
        status=200 if ok else 400,
    )


async def api_market(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    season_key = _resolve_season_key(request, user)
    season = seasons_repo.load_season(season_key)
    team = season and get_player_team(season, int(user["id"]))
    if not season or not team:
        return web.json_response({"candidates": []})
    return web.json_response({"candidates": get_market_candidates(season, team, limit=15)})


async def api_market_sign(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    body = await request.json()
    season_key = _resolve_season_key(request, user, body)
    driver_id = int(body.get("driver_id", -1))
    season = seasons_repo.load_season(season_key)
    team = season and get_player_team(season, int(user["id"]))
    if not season or not team:
        return web.json_response({"ok": False, "message": "Нет команды"}, status=400)
    ok, msg = sign_driver(season, team, driver_id)
    if ok:
        seasons_repo.save_season(season_key, season, mode="solo" if season.get("solo") else "chat")
    return web.json_response(
        {
            "ok": ok,
            "message": msg,
            "season": serialize_season_for_api(season, int(user["id"])),
        },
        status=200 if ok else 400,
    )


async def api_simulate_round(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    body = await request.json()
    season_key = _resolve_season_key(request, user, body)
    force = bool(body.get("force", False))
    status, data = mark_ready_or_simulate(season_key, int(user["id"]), force=force)
    season = seasons_repo.load_season(season_key)
    return web.json_response(
        {
            "status": status,
            "race": data if status == "simulated" else None,
            "waiting": data.get("waiting", []) if status == "waiting" else [],
            "message": data.get("message", ""),
            "season": serialize_season_for_api(season, int(user["id"])) if season else None,
        },
        status=400 if status == "error" else 200,
    )


async def api_share_last_race(request: web.Request) -> web.Response:
    user = extract_request_user(request)
    body = await request.json()
    season_key = _resolve_season_key(request, user, body)
    season = seasons_repo.load_season(season_key)
    if not season or not season.get("last_race"):
        return web.json_response({"ok": False, "message": "Нет итогов для отправки"}, status=400)

    bot = request.app.get("bot")
    target_chat = int(body.get("target_chat") or season_key)
    if bot is None:
        return web.json_response({"ok": False, "message": "Бот недоступен в dev-режиме"}, status=400)
    try:
        await bot.send_message(target_chat, "📢 Итоги из Mini App:\n\n" + season["last_race"]["text"])
        return web.json_response({"ok": True, "message": "Итоги отправлены в Telegram-чат!"})
    except Exception as exc:
        return web.json_response({"ok": False, "message": f"Не удалось отправить: {exc}"}, status=400)
