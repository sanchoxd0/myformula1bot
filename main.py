"""Точка входа: запуск Telegram-бота (aiogram) и сервера Mini App (aiohttp)."""
import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand, MenuButtonWebApp, WebAppInfo
from aiohttp import web

from bot import GuardMiddleware, register_handlers
from config.settings import CONFIG
from database import get_db
from webapp import create_webapp


async def configure_bot_ui(bot: Bot) -> None:
    commands = [
        BotCommand(command="start", description="Меню и справка"),
        BotCommand(command="app", description="Открыть Mini App"),
        BotCommand(command="career", description="Общий сезон в чате"),
        BotCommand(command="solo", description="Соло-карьера против ИИ"),
        BotCommand(command="hq", description="Штаб команды и отделы"),
        BotCommand(command="income", description="Спонсоры, задания и доход"),
        BotCommand(command="pace", description="Темп гонок (5с / 20с / 2с)"),
        BotCommand(command="ai", description="Аналитик и прогноз ИИ"),
        BotCommand(command="ready", description="Готовность к гонке"),
        BotCommand(command="table", description="HD-фото таблицы чемпионата"),
        BotCommand(command="race", description="Быстрая гонка со ставками"),
        BotCommand(command="pack", description="Открыть пак карт"),
        BotCommand(command="cards", description="Коллекция пилотов"),
        BotCommand(command="daily", description="Ежедневный бонус"),
    ]
    await bot.set_my_commands(commands)
    if CONFIG.webapp_url:
        try:
            await bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(text="F1 Manager", web_app=WebAppInfo(url=CONFIG.webapp_url))
            )
        except Exception as exc:
            logging.warning("Не удалось установить MenuButtonWebApp: %s", exc)


async def run() -> None:
    logging.basicConfig(
        level=getattr(logging, CONFIG.log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    get_db()  # инициализация схемы и возврат незавершённых ставок

    bot: Bot | None = None
    if CONFIG.bot_token:
        bot = Bot(CONFIG.bot_token)
    elif not CONFIG.webapp_dev_mode:
        raise RuntimeError("Не задан BOT_TOKEN! Скопируйте .env.example в .env и укажите токен от @BotFather.")

    runner: web.AppRunner | None = None
    if CONFIG.webapp_enabled:
        app = create_webapp(bot=bot)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, CONFIG.webapp_host, CONFIG.webapp_port)
        await site.start()
        logging.info("Mini App сервер запущен: http://%s:%s", CONFIG.webapp_host, CONFIG.webapp_port)
        if CONFIG.webapp_url:
            logging.info("Публичный WEBAPP_URL: %s", CONFIG.webapp_url)

    try:
        if bot is not None:
            dp = Dispatcher()
            dp.message.middleware(GuardMiddleware())
            dp.callback_query.middleware(GuardMiddleware())
            register_handlers(dp)
            await configure_bot_ui(bot)
            logging.info("Telegram-бот запущен (long polling). Админы: %s", sorted(CONFIG.admin_ids) or "не заданы")
            await dp.start_polling(bot)
        else:
            logging.warning("Режим WEBAPP_DEV_MODE без BOT_TOKEN: работает только веб-сервер Mini App.")
            while True:
                await asyncio.sleep(3600)
    finally:
        if runner is not None:
            await runner.cleanup()
        if bot is not None:
            await bot.session.close()


if __name__ == "__main__":
    asyncio.run(run())
