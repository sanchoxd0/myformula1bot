"""Пакет Telegram-бота."""
from bot.handlers import register_handlers
from bot.middlewares import GuardMiddleware

__all__ = ["register_handlers", "GuardMiddleware"]
