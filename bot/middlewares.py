"""Middleware проверки бана, техработ и автоматической регистрации игрока."""
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from config.settings import CONFIG
from database import settings_repo, users_repo


class GuardMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        from_user = getattr(event, "from_user", None)
        if not from_user:
            return await handler(event, data)

        user_row = users_repo.ensure_user(from_user.id, from_user.full_name, from_user.username or "")
        data["db_user"] = user_row

        if not CONFIG.is_admin(from_user.id):
            if user_row.get("banned"):
                if isinstance(event, Message):
                    await event.answer("⛔ Ваш аккаунт заблокирован администратором.")
                elif isinstance(event, CallbackQuery):
                    await event.answer("⛔ Аккаунт заблокирован", show_alert=True)
                return None

            if int(settings_repo.get_setting("maintenance_mode", 0)) == 1:
                if isinstance(event, Message):
                    await event.answer("🛠 Бот на технических работах. Попробуйте чуть позже.")
                elif isinstance(event, CallbackQuery):
                    await event.answer("🛠 Идут техработы", show_alert=True)
                return None

        return await handler(event, data)
