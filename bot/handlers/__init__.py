"""Сборщик роутеров Telegram-бота."""
from aiogram import Dispatcher

from bot.handlers import admin, cards, career, common, races


def register_handlers(dp: Dispatcher) -> None:
    dp.include_router(admin.router)
    dp.include_router(common.router)
    dp.include_router(cards.router)
    dp.include_router(races.router)
    dp.include_router(career.router)
