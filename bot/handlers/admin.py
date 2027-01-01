"""Админ-панель в Telegram: /admin (статистика, настройки, игроки, сезоны, рассылка, бэкап)."""
import asyncio

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, FSInputFile, Message

from bot.handlers.career import send_standings_photo
from bot.keyboards import make_kb
from config.economy import SETTING_META
from config.game_data import DRIVERS
from config.settings import CONFIG
from core.season_service import mark_ready_or_simulate
from database import create_backup, seasons_repo, settings_repo, users_repo

router = Router(name="admin")


def _check_admin(user_id: int) -> bool:
    return CONFIG.is_admin(user_id)


def _admin_home_kb():
    return make_kb(
        [
            [("📊 Статистика", "adm:stats"), ("⚙️ Настройки", "adm:settings")],
            [("👥 Игроки", "adm:users"), ("🏆 Сезоны", "adm:seasons")],
            [("🛠 Техработы", "adm:toggle_maint"), ("🤖 Вкл/Выкл ИИ", "adm:toggle_ai")],
            [("💾 Бэкап БД", "adm:backup"), ("📢 Справка рассылки", "adm:broadcast_help")],
        ]
    )


def _admin_stats_text() -> str:
    u_stats = users_repo.count_users()
    s_count = seasons_repo.count_seasons()
    cfg = settings_repo.get_all_settings()
    return (
        "🛠 Админ-панель Formula Manager\n\n"
        f"👥 Игроков: {u_stats['total']} (забанено: {u_stats['banned']})\n"
        f"💰 Всего монет в экономике: {u_stats['total_coins']}\n"
        f"🏆 Активных сезонов: {s_count}\n"
        f"🛠 Техработы: {'ВКЛ' if int(cfg['maintenance_mode']) else 'ВЫКЛ'}\n"
        f"🤖 Развитие ИИ: {'ВКЛ' if int(cfg['ai_auto_develop_enabled']) else 'ВЫКЛ'}\n"
        f"📱 Mini App: {CONFIG.webapp_url or 'не настроен'}"
    )


@router.message(Command("sancho"))
async def cmd_admin(m: Message) -> None:
    if not _check_admin(m.from_user.id):
        return
    await m.answer(_admin_stats_text(), reply_markup=_admin_home_kb())


@router.callback_query(F.data == "adm:home")
async def cb_adm_home(c: CallbackQuery) -> None:
    if not _check_admin(c.from_user.id):
        return await c.answer("Нет доступа", show_alert=True)
    await c.answer()
    await c.message.answer(_admin_stats_text(), reply_markup=_admin_home_kb())


@router.callback_query(F.data == "adm:stats")
async def cb_adm_stats(c: CallbackQuery) -> None:
    if not _check_admin(c.from_user.id):
        return await c.answer("Нет доступа", show_alert=True)
    await c.answer()
    await c.message.answer(_admin_stats_text(), reply_markup=_admin_home_kb())


@router.callback_query(F.data == "adm:settings")
async def cb_adm_settings(c: CallbackQuery) -> None:
    if not _check_admin(c.from_user.id):
        return await c.answer("Нет доступа", show_alert=True)
    cfg = settings_repo.get_all_settings()
    lines = ["⚙️ Текущие настройки (менять: /set ключ значение):"]
    for key, (label, _, _, _) in SETTING_META.items():
        lines.append(f"• {key} = {cfg[key]} — {label}")
    lines.append("\nСброс всех настроек: /reset_settings")
    await c.answer()
    await c.message.answer("\n".join(lines))


@router.message(Command("set"))
async def cmd_set_setting(m: Message, command: CommandObject) -> None:
    if not _check_admin(m.from_user.id):
        return
    try:
        key, raw_val = (command.args or "").split(maxsplit=1)
        if key not in SETTING_META:
            return await m.answer(f"Неизвестный ключ: {key}. Смотри /sancho -> Настройки.")
        parsed = settings_repo.set_setting(key, raw_val)
        await m.answer(f"✅ {SETTING_META[key][0]} ({key}) = {parsed}")
    except Exception as exc:
        await m.answer(f"Ошибка: {exc}\nПример: /set pack_price 250")


@router.message(Command("reset_settings"))
async def cmd_reset_settings(m: Message) -> None:
    if not _check_admin(m.from_user.id):
        return
    settings_repo.reset_settings()
    await m.answer("♻️ Все настройки сброшены к значениям по умолчанию.")


@router.callback_query(F.data == "adm:toggle_maint")
async def cb_toggle_maint(c: CallbackQuery) -> None:
    if not _check_admin(c.from_user.id):
        return await c.answer("Нет доступа", show_alert=True)
    cur = int(settings_repo.get_setting("maintenance_mode", 0))
    nxt = 0 if cur else 1
    settings_repo.set_setting("maintenance_mode", nxt)
    await c.answer(f"Техработы: {'ВКЛ' if nxt else 'ВЫКЛ'}", show_alert=True)


@router.callback_query(F.data == "adm:toggle_ai")
async def cb_toggle_ai(c: CallbackQuery) -> None:
    if not _check_admin(c.from_user.id):
        return await c.answer("Нет доступа", show_alert=True)
    cur = int(settings_repo.get_setting("ai_auto_develop_enabled", 1))
    nxt = 0 if cur else 1
    settings_repo.set_setting("ai_auto_develop_enabled", nxt)
    await c.answer(f"Развитие ИИ: {'ВКЛ' if nxt else 'ВЫКЛ'}", show_alert=True)


@router.callback_query(F.data == "adm:users")
async def cb_adm_users(c: CallbackQuery) -> None:
    if not _check_admin(c.from_user.id):
        return await c.answer("Нет доступа", show_alert=True)
    users = users_repo.list_users(limit=15)
    lines = ["👥 Топ-15 игроков:"]
    for u in users:
        ban = " ⛔" if u.get("banned") else ""
        lines.append(f"• {u['id']} | {u['name']}{ban} — {u['coins']} монет, {u['points']} очк.")
    lines.append("\nКоманды:\n/give id монеты\n/ban id\n/unban id")
    await c.answer()
    await c.message.answer("\n".join(lines))


@router.message(Command("give"))
async def cmd_give_coins(m: Message, command: CommandObject) -> None:
    if not _check_admin(m.from_user.id):
        return
    try:
        uid, amount = map(int, (command.args or "").split())
    except Exception:
        return await m.answer("Пример: /give 123456789 500")
    u = users_repo.get_user(uid)
    if not u:
        return await m.answer("Пользователь не найден.")
    users_repo.add_coins(uid, amount)
    await m.answer(f"✅ Пользователю {u['name']} ({uid}) начислено {amount:+d} монет.")


@router.message(Command("ban"))
async def cmd_ban(m: Message, command: CommandObject) -> None:
    if not _check_admin(m.from_user.id):
        return
    try:
        uid = int((command.args or "").strip())
    except Exception:
        return await m.answer("Пример: /ban 123456789")
    if users_repo.set_banned(uid, True):
        await m.answer(f"⛔ Пользователь {uid} заблокирован.")
    else:
        await m.answer("Пользователь не найден.")


@router.message(Command("unban"))
async def cmd_unban(m: Message, command: CommandObject) -> None:
    if not _check_admin(m.from_user.id):
        return
    try:
        uid = int((command.args or "").strip())
    except Exception:
        return await m.answer("Пример: /unban 123456789")
    if users_repo.set_banned(uid, False):
        await m.answer(f"✅ Пользователь {uid} разблокирован.")
    else:
        await m.answer("Пользователь не найден.")


@router.callback_query(F.data == "adm:seasons")
async def cb_adm_seasons(c: CallbackQuery) -> None:
    if not _check_admin(c.from_user.id):
        return await c.answer("Нет доступа", show_alert=True)
    seasons = seasons_repo.list_seasons(limit=15)
    if not seasons:
        await c.answer()
        return await c.message.answer("Активных сезонов пока нет.")
    lines = ["🏆 Сезоны:"]
    for s in seasons:
        lines.append(
            f"• chat={s['chat']} [{s['mode']}] {s['round']}/{s['total_rounds']} ({s['diff']}) — игроков: {s['players']}"
        )
    lines.append("\nКоманды:\n/force_gp chat_id\n/del_season chat_id")
    await c.answer()
    await c.message.answer("\n".join(lines))


@router.message(Command("force_gp"))
async def cmd_force_gp(m: Message, command: CommandObject) -> None:
    if not _check_admin(m.from_user.id):
        return
    try:
        chat_id = int((command.args or "").strip())
    except Exception:
        return await m.answer("Пример: /force_gp -100123456789")
    s = seasons_repo.load_season(chat_id)
    if not s:
        return await m.answer("Сезон не найден.")
    status, data = mark_ready_or_simulate(chat_id, int(s["owner"]), force=True)
    await m.answer(data.get("text") or data.get("message", status))


@router.message(Command("del_season"))
async def cmd_del_season(m: Message, command: CommandObject) -> None:
    if not _check_admin(m.from_user.id):
        return
    try:
        chat_id = int((command.args or "").strip())
    except Exception:
        return await m.answer("Пример: /del_season -100123456789")
    ok = seasons_repo.delete_season(chat_id)
    await m.answer("🗑 Сезон удалён." if ok else "Сезон не найден.")


@router.callback_query(F.data == "adm:backup")
async def cb_adm_backup(c: CallbackQuery) -> None:
    if not _check_admin(c.from_user.id):
        return await c.answer("Нет доступа", show_alert=True)
    path = create_backup()
    await c.answer("Бэкап создан!")
    await c.message.answer_document(FSInputFile(path), caption="💾 Резервная копия базы данных F1 Manager")


@router.callback_query(F.data == "adm:broadcast_help")
async def cb_adm_bcast_help(c: CallbackQuery) -> None:
    if not _check_admin(c.from_user.id):
        return await c.answer("Нет доступа", show_alert=True)
    await c.answer()
    await c.message.answer("Для рассылки всем игрокам используй:\n/broadcast Текст объявления")


@router.message(Command("set_points"))
async def cmd_set_points(m: Message, command: CommandObject) -> None:
    """Изменяет очки пилота в текущем сезоне чата и сразу отправляет свежую HD-таблицу."""
    if not _check_admin(m.from_user.id):
        return
    try:
        driver_num, new_pts = map(int, (command.args or "").split())
    except Exception:
        return await m.answer("Пример: /set_points 12 25 (номер болида и очки)")
    s = seasons_repo.load_season(m.chat.id)
    if not s:
        return await m.answer("В этом чате нет активного сезона (/solo или /career).")
    d_idx = next((i for i, d in enumerate(DRIVERS) if d["number"] == driver_num), None)
    if d_idx is None:
        return await m.answer(f"Пилот с номером #{driver_num} не найден.")
    old_pts = int(s["dp"][d_idx])
    s["dp"][d_idx] = max(0, new_pts)
    diff = s["dp"][d_idx] - old_pts
    for t in s["teams"]:
        if d_idx in t["drivers"]:
            t["points"] = max(0, int(t["points"]) + diff)
            break
    seasons_repo.save_season(m.chat.id, s, mode="solo" if s.get("solo") else "chat")
    await send_standings_photo(
        m,
        s,
        caption=f"📸 Очки обновлены: #{driver_num} {DRIVERS[d_idx]['name']} → <b>{s['dp'][d_idx]} очк.</b>",
    )


@router.message(Command("reset_points"))
async def cmd_reset_points(m: Message) -> None:
    """Сбрасывает очки всех 24 пилотов и 11 команд на 0 и сразу отправляет HD-таблицу."""
    if not _check_admin(m.from_user.id):
        return
    s = seasons_repo.load_season(m.chat.id)
    if not s:
        return await m.answer("В этом чате нет активного сезона.")
    s["dp"] = [0] * len(DRIVERS)
    for t in s["teams"]:
        t["points"] = 0
    seasons_repo.save_season(m.chat.id, s, mode="solo" if s.get("solo") else "chat")
    await send_standings_photo(m, s, caption="📸 Все очки сброшены на <b>0</b>!")


@router.message(Command("broadcast"))
async def cmd_broadcast(m: Message, command: CommandObject, bot: Bot) -> None:
    if not _check_admin(m.from_user.id):
        return
    text = (command.args or "").strip()
    if not text:
        return await m.answer("Пример: /broadcast Новый сезон Ф1 уже стартовал!")
    ids = users_repo.list_all_user_ids()
    sent, failed = 0, 0
    for uid in ids:
        try:
            await bot.send_message(uid, f"📢 Объявление:\n\n{text}")
            sent += 1
            await asyncio.sleep(0.05)
        except Exception:
            failed += 1
    await m.answer(f"✅ Рассылка завершена. Доставлено: {sent}, ошибок: {failed}.")
