"""Вспомогательные генераторы клавиатур Telegram (без кнопки админки)."""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from config.settings import CONFIG


def make_kb(rows: list[list[tuple[str, str]]]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t, callback_data=d) for t, d in row] for row in rows]
    )


def webapp_button(text: str = "📱 Открыть Mini App", path: str = "") -> InlineKeyboardButton | None:
    if not CONFIG.webapp_url or not CONFIG.webapp_url.lower().startswith("https://"):
        return None
    url = f"{CONFIG.webapp_url}{path}"
    return InlineKeyboardButton(text=text, web_app=WebAppInfo(url=url))


def main_menu_kb(is_admin: bool = False, chat_id: int | None = None, is_private: bool = True) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if is_private and CONFIG.webapp_url.lower().startswith("https://"):
        suffix = f"?chat={chat_id}" if chat_id else ""
        btn = webapp_button("📱 Открыть Formula Manager", suffix)
        if btn:
            rows.append([btn])
    rows.append(
        [
            InlineKeyboardButton(text="🤖 Соло против ИИ", callback_data="menu:solo"),
            InlineKeyboardButton(text="🏁 Сезон в чате", callback_data="menu:career"),
        ]
    )
    rows.append(
        [
            InlineKeyboardButton(text="🏢 Мой штаб", callback_data="menu:hq"),
            InlineKeyboardButton(text="📸 Таблица 2026", callback_data="tbl:show"),
        ]
    )
    rows.append(
        [
            InlineKeyboardButton(text="🎁 Бонус дня", callback_data="menu:daily"),
            InlineKeyboardButton(text="🎴 Пак пилотов", callback_data="menu:pack"),
        ]
    )
    rows.append(
        [
            InlineKeyboardButton(text="❓ Как играть и команды", callback_data="menu:help"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)
