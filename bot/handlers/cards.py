"""Команды карточек: /pack, /cards и выбор активного пилота."""
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from core.cards_service import get_user_collection, open_pack
from config.game_data import DRIVERS
from database import users_repo

router = Router(name="cards")


@router.message(Command("pack"))
async def cmd_pack(m: Message) -> None:
    ok, msg, card = open_pack(m.from_user.id)
    if not ok or not card:
        return await m.answer(msg)
    await m.answer(
        f"🎴 {card['rarity']}\n"
        f"{card['name']}, {card['team']}\n"
        f"Рейтинг {card['rating']} (в коллекции ×{card['count']})\n"
        f"Списано: {card['price']} монет"
    )


@router.message(Command("cards"))
async def cmd_cards(m: Message) -> None:
    items = get_user_collection(m.from_user.id)
    if not items:
        return await m.answer("Коллекция пуста. Открой /pack!")
    kb = [
        [
            InlineKeyboardButton(
                text=f"{'✅ ' if it['active'] else ''}{it['name']} {it['rating']} ×{it['count']}",
                callback_data=f"use:{m.from_user.id}:{it['driver_id']}",
            )
        ]
        for it in items
    ]
    await m.answer(
        "Нажми, чтобы выбрать активного пилота. Дубликаты повышают рейтинг (до +5).",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb),
    )


@router.callback_query(F.data.startswith("use:"))
async def cb_use_card(c: CallbackQuery) -> None:
    _, uid, d = c.data.split(":")
    if int(uid) != c.from_user.id:
        return await c.answer("Это чужая коллекция", show_alert=True)
    driver_id = int(d)
    if not users_repo.set_active_driver(c.from_user.id, driver_id):
        return await c.answer("Карты нет в коллекции", show_alert=True)
    await c.answer(f"Выбран: {DRIVERS[driver_id]['name']}")
