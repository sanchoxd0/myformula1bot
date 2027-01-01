"""Веб-сервер aiohttp для Telegram Mini App."""
from pathlib import Path

from aiohttp import web

from webapp import api_admin, api_career, api_user

STATIC_DIR = Path(__file__).resolve().parent / "static"


@web.middleware
async def headers_middleware(request: web.Request, handler):
    if request.method == "OPTIONS":
        resp = web.Response(status=204)
    else:
        resp = await handler(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Cache-Control"] = "no-store" if request.path.startswith("/api/") else "public, max-age=60"
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Telegram-Init-Data, X-Dev-User-Id"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return resp


async def index_page(_request: web.Request) -> web.FileResponse:
    return web.FileResponse(STATIC_DIR / "index.html")


async def health_check(_request: web.Request) -> web.Response:
    return web.json_response({"ok": True, "service": "f1_manager_miniapp"})


def create_webapp(bot=None) -> web.Application:
    app = web.Application(middlewares=[headers_middleware])
    app["bot"] = bot

    # Health & Frontend
    app.router.add_get("/health", health_check)
    app.router.add_get("/", index_page)
    app.router.add_static("/static", STATIC_DIR)

    # User & Cards API
    app.router.add_get("/api/bootstrap", api_user.api_bootstrap)
    app.router.add_post("/api/daily", api_user.api_daily)
    app.router.add_post("/api/pack", api_user.api_pack)
    app.router.add_get("/api/cards", api_user.api_cards)
    app.router.add_post("/api/cards/use", api_user.api_use_card)
    app.router.add_get("/api/top", api_user.api_top)

    # Career, Departments, AI & Simulation API
    app.router.add_get("/api/career", api_career.api_career_state)
    app.router.add_post("/api/career/create", api_career.api_career_create)
    app.router.add_post("/api/career/join", api_career.api_career_join)
    app.router.add_post("/api/career/upgrade", api_career.api_dept_upgrade)
    app.router.add_post("/api/career/research", api_career.api_ai_research)
    app.router.add_post("/api/career/strategy", api_career.api_strategy)
    app.router.add_get("/api/career/market", api_career.api_market)
    app.router.add_post("/api/career/market/sign", api_career.api_market_sign)
    app.router.add_post("/api/career/simulate", api_career.api_simulate_round)
    app.router.add_post("/api/career/share", api_career.api_share_last_race)

    # Admin API
    app.router.add_get("/api/admin/overview", api_admin.api_admin_overview)
    app.router.add_post("/api/admin/setting", api_admin.api_admin_update_setting)
    app.router.add_post("/api/admin/settings/reset", api_admin.api_admin_reset_settings)
    app.router.add_post("/api/admin/user", api_admin.api_admin_user_action)
    app.router.add_post("/api/admin/season", api_admin.api_admin_season_action)
    app.router.add_post("/api/admin/backup", api_admin.api_admin_backup)
    app.router.add_post("/api/admin/broadcast", api_admin.api_admin_broadcast)

    return app
