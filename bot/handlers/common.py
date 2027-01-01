"""Общие команды: /start, /help, /app, /me, /daily, /top."""
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from bot.keyboards import main_menu_kb
from config.difficulties import DIFFICULTIES, get_difficulty
from config.game_data import DRIVERS
from config.settings import CONFIG
from core.cards_service import open_pack
from database import settings_repo, users_repo
from bot.keyboards import make_kb

router = Router(name="common")


def _welcome_text() -> str:
    return (
        "🏎 <b>ДОБРО ПОЖАЛОВАТЬ В FORMULA MANAGER 2026!</b>\n"
        "<i>Стань руководителем настоящей команды Формулы-1</i>\n\n"
        "🔥 <b>Что тебя ждёт:</b>\n"
        "• <b>11 реальных команд и 24 пилота 2026</b> — все стартуют с <b>0 очков</b>!\n"
        "• <b>Полная дистанция кругов</b> на каждой трассе (Монако — 78, Спа — 44, Абу-Даби — 58)\n"
        "• <b>Все отделы команды:</b> мотор, аэро, шасси, надёжность, пит-стопы, завод, ИИ-лаборатория, маркетинг, PR и академия\n"
        "• <b>Спонсоры, задания и доходы</b> — зарабатывай и развивай болид\n"
        "• <b>Встроенный ИИ</b> — анализирует гонки, даёт советы и управляет соперниками\n"
        "• <b>HD-таблица чемпионата</b> обновляется и присылается после каждой гонки!\n\n"
        "👇 <b>Нажми кнопку ниже, чтобы начать карьеру:</b>"
    )


def _help_text() -> str:
    return (
        "❓ <b>Команды Formula Manager 2026</b>\n\n"
        "📋 <b>Карьера менеджера:</b>\n"
        "/career — общий сезон в чате\n"
        "/solo — соло-сезон против ИИ\n"
        "/join — выбрать свободную команду\n"
        "/hq — штаб, болид, пилоты и отделы\n"
        "/income — спонсоры, задания и источники дохода\n"
        "/pace — режим гонок (Быстрый 5с / Стандарт 20с / Полный)\n"
        "/ai — прогноз и советы встроенного ИИ\n"
        "/ready — отметить готовность к этапу\n"
        "/gp — принудительный старт этапа (создатель)\n"
        "/table — HD-фото таблицы чемпионата 2026\n"
        "/share — повторить итоги последнего этапа\n\n"
        "🎴 <b>Карточки и быстрые гонки:</b>\n"
        "/me · /daily · /pack · /cards · /race · /bet · /top\n\n"
        "<i>Монеты только игровые: их нельзя купить или вывести.</i>"
    )


@router.message(Command("start"))
async def cmd_start(m: Message) -> None:
    is_private = m.chat.type == "private"
    kb = main_menu_kb(is_admin=False, chat_id=None, is_private=is_private)
    await m.answer(_welcome_text(), reply_markup=kb, parse_mode="HTML")


@router.message(Command("help"))
async def cmd_help(m: Message) -> None:
    await m.answer(_help_text(), parse_mode="HTML")


@router.callback_query(F.data == "menu:help")
async def cb_menu_help(c: CallbackQuery) -> None:
    await c.answer()
    await c.message.answer(_help_text(), parse_mode="HTML")


@router.callback_query(F.data == "menu:solo")
async def cb_menu_solo(c: CallbackQuery) -> None:
    overrides = settings_repo.get_all_settings()
    buttons = [
        [(f"{v['label']} ({int(get_difficulty(k, overrides)['budget'])} млн)", f"new:{k}:{c.from_user.id}:solo")]
        for k, v in DIFFICULTIES.items()
    ]
    await c.answer()
    await c.message.answer(
        "🤖 <b>Соло-карьера 2026 против ИИ (24 пилота, все с 0 очков)</b>\nВыбери сложность:",
        reply_markup=make_kb(buttons),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "menu:career")
async def cb_menu_career(c: CallbackQuery) -> None:
    overrides = settings_repo.get_all_settings()
    buttons = [
        [(f"{v['label']} ({int(get_difficulty(k, overrides)['budget'])} млн)", f"new:{k}:{c.from_user.id}:chat")]
        for k, v in DIFFICULTIES.items()
    ]
    await c.answer()
    await c.message.answer(
        "🏁 <b>Общий сезон 2026 (24 пилота, все с 0 очков)</b>\nВыбери сложность:",
        reply_markup=make_kb(buttons),
        parse_mode="HTML",
    )


@router.message(Command("app"))
async def cmd_app(m: Message) -> None:
    if not CONFIG.webapp_url:
        return await m.answer(
            "📱 Mini App пока не подключён.\n"
            "Задайте WEBAPP_URL в .env (HTTPS ссылка, например через ngrok/cloudflared или домен), "
            "перезапустите бота — и кнопка откроет приложение прямо в Telegram."
        )
    if m.chat.type != "private":
        return await m.answer(
            "📱 Откройте Mini App в личных сообщениях с ботом командой /app (Telegram ограничивает WebApp-кнопки в группах)."
        )
    await m.answer(
        "Откройте визуальный Formula Manager Mini App:",
        reply_markup=main_menu_kb(is_admin=CONFIG.is_admin(m.from_user.id), is_private=True),
    )


@router.message(Command("me"))
async def cmd_me(m: Message) -> None:
    u = users_repo.ensure_user(m.from_user.id, m.from_user.full_name, m.from_user.username or "")
    a = int(u["active"])
    eff_rating = users_repo.get_card_driver_rating(m.from_user.id, a)
    await m.answer(
        f"👤 {u['name']}\n"
        f"💰 {u['coins']} монет | 🏆 {u['points']} очков\n"
        f"🏁 Гонок: {u['races']} | Побед: {u['wins']}\n"
        f"Пилот: {DRIVERS[a]['name']} (рейтинг {eff_rating})"
    )


@router.message(Command("daily"))
async def cmd_daily(m: Message) -> None:
    bonus = int(settings_repo.get_setting("daily_bonus", 500))
    ok, rem = users_repo.claim_daily(m.from_user.id, bonus)
    if ok:
        await m.answer(f"🎁 +{bonus} монет! Приходи завтра за новым бонусом.")
    else:
        hrs = rem // 3600
        mins = (rem % 3600) // 60
        await m.answer(f"Бонус уже получен. Следующий через {hrs} ч {mins} мин.")


@router.message(Command("top"))
async def cmd_top(m: Message) -> None:
    rows = users_repo.get_leaderboard(10)
    if not rows:
        return await m.answer("Пока пусто")
    lines = ["🏆 Топ игроков (быстрые гонки)"]
    for i, r in enumerate(rows, 1):
        lines.append(f"{i}. {r['name']}: {r['points']} очк. | {r['wins']} побед | {r['coins']} монет")
    await m.answer("\n".join(lines))


@router.callback_query(F.data == "menu:daily")
async def cb_daily(c: CallbackQuery) -> None:
    bonus = int(settings_repo.get_setting("daily_bonus", 500))
    ok, rem = users_repo.claim_daily(c.from_user.id, bonus)
    if ok:
        await c.answer(f"+{bonus} монет!", show_alert=True)
    else:
        hrs = rem // 3600
        await c.answer(f"Уже получено (через ~{hrs} ч)", show_alert=True)


@router.callback_query(F.data == "menu:pack")
async def cb_pack(c: CallbackQuery) -> None:
    ok, msg, card = open_pack(c.from_user.id)
    if not ok or not card:
        return await c.answer(msg, show_alert=True)
    await c.answer("Пак открыт!")
    await c.message.answer(
        f"🎴 {card['rarity']}\n"
        f"{card['name']} — {card['team']}\n"
        f"Рейтинг: {card['rating']} (×{card['count']})"
    )
