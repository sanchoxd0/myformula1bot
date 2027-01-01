"""Быстрые гонки в чате со ставками и выбором режима прохода (быстрый / стандарт / полный)."""
import asyncio
import random

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from config.economy import QUICK_RACE_PRIZES
from config.game_data import DRIVERS, RACE_PACES, STYLES
from config.settings import CONFIG
from core.simulation import calculate_odds, quick_lap, quick_order
from database import bets_repo, log_race_history, settings_repo, users_repo

router = Router(name="races")
active_races: dict[int, dict] = {}


@router.message(Command("race"))
async def cmd_race(m: Message, command: CommandObject) -> None:
    chat = m.chat.id
    if chat in active_races:
        return await m.answer("Гонка уже идёт в этом чате.")

    arg = (command.args or "").strip().lower()
    pace = "fast" if arg in ("fast", "быстрый") else "full" if arg in ("full", "полный") else "standard"
    r = active_races[chat] = {"phase": "join", "players": {}, "grid": [], "odds": [], "pace": pace}
    join_sec = CONFIG.race_join_seconds
    bet_sec = CONFIG.race_bet_seconds
    prize_scale = float(settings_repo.get_setting("quick_race_prize_scale", 0.5))

    try:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text=v[0], callback_data=f"racejoin:{k}") for k, v in STYLES.items()],
                [InlineKeyboardButton(text=meta["short"], callback_data=f"racepace:{k}") for k, meta in RACE_PACES.items()],
            ]
        )
        await m.answer(
            f"🚦 <b>Регистрация {join_sec} секунд</b>\n"
            f"Выбери тактику (атака быстрее, но чаще сходы) и режим гонки:\n"
            f"Текущий режим: <b>{RACE_PACES[pace]['label']}</b>",
            reply_markup=kb,
            parse_mode="HTML",
        )
        await asyncio.sleep(join_sec)

        entries = [
            {
                "uid": uid,
                "name": name,
                "driver": d,
                "rating": users_repo.get_card_driver_rating(uid, d),
                "style": s,
            }
            for uid, (name, d, s) in r["players"].items()
        ]
        used_drivers = {e["driver"] for e in entries}
        free = [i for i in range(len(DRIVERS)) if i not in used_drivers]
        for d in random.sample(free, max(0, 10 - len(entries))):
            entries.append(
                {
                    "uid": None,
                    "name": "ИИ",
                    "driver": d,
                    "rating": DRIVERS[d]["rating"],
                    "style": random.choice(["atk", "mid", "mid", "safe"]),
                }
            )

        r["grid"] = [dict(e, slot=i, score=0.0, out=False) for i, e in enumerate(entries)]
        r["odds"] = calculate_odds(r["grid"])
        r["phase"] = "bet"

        lines = [
            f"<b>{e['slot'] + 1}.</b> #{DRIVERS[e['driver']]['number']} {DRIVERS[e['driver']]['name']} ({e['name']}) — <code>×{r['odds'][e['slot']]}</code>"
            for e in r["grid"]
        ]
        await m.answer(
            "📋 <b>Стартовое поле:</b>\n" + "\n".join(lines) + f"\n\nСтавки {bet_sec} секунд: <code>/bet номер сумма</code>",
            parse_mode="HTML",
        )
        await asyncio.sleep(bet_sec)

        r["phase"] = "run"
        pace = r["pace"]
        board = await m.answer(f"🏁 <b>Старт!</b> ({RACE_PACES[pace]['label']})", parse_mode="HTML")

        if pace == "fast":
            for _ in range(5):
                quick_lap(r["grid"])
            await asyncio.sleep(5)
        elif pace == "standard":
            for n in range(1, 5):
                await asyncio.sleep(5)
                quick_lap(r["grid"])
                text = "\n".join(
                    f"<b>{p}.</b> {DRIVERS[e['driver']]['name']} ({e['name']})" + (" 💥 сход" if e["out"] else "")
                    for p, e in enumerate(quick_order(r["grid"]), 1)
                )
                try:
                    await board.edit_text(f"⏱ <b>Отрезок {n}/4</b>\n{text}", parse_mode="HTML")
                except Exception:
                    pass
        else:
            # Полный: 10 кругов каждые 2 секунды
            for n in range(1, 11):
                await asyncio.sleep(2)
                quick_lap(r["grid"])
                text = "\n".join(
                    f"<b>{p}.</b> {DRIVERS[e['driver']]['name']} ({e['name']})" + (" 💥 сход" if e["out"] else "")
                    for p, e in enumerate(quick_order(r["grid"]), 1)
                )
                try:
                    await board.edit_text(f"🏁 <b>Круг {n}/10</b>\n{text}", parse_mode="HTML")
                except Exception:
                    pass

        result = quick_order(r["grid"])
        report = [f"🏆 <b>Победил {DRIVERS[result[0]['driver']]['name']}</b> ({result[0]['name']})"]
        for p, e in enumerate(result[:10]):
            if e["uid"] and not e["out"]:
                reward = int(QUICK_RACE_PRIZES[p] * prize_scale)
                pts = 10 - p
                users_repo.add_race_reward(e["uid"], reward, pts, won=(p == 0))
                report.append(f"• {e['name']}: место {p + 1}, <b>+{reward}</b> монет, <b>+{pts}</b> очк.")

        winner = None if result[0]["out"] else result[0]["slot"]
        for b in bets_repo.get_bets_for_chat(chat):
            if winner is None or b["slot"] == winner:
                won = b["amount"] if winner is None else int(b["amount"] * b["odds"])
                users_repo.add_coins(b["user"], won)
                report.append(f"🎰 Ставка сыграла: <b>+{won}</b>" if winner is not None else f"↩️ Возврат ставки: {won}")

        bets_repo.clear_bets_for_chat(chat)
        report_text = "\n".join(report)
        log_race_history(chat, "quick", "Быстрая гонка", report_text)
        await m.answer(report_text, parse_mode="HTML")
    except Exception:
        bets_repo.refund_chat_bets(chat)
        raise
    finally:
        active_races.pop(chat, None)


@router.callback_query(F.data.startswith("racejoin:"))
async def cb_race_join(c: CallbackQuery) -> None:
    r = active_races.get(c.message.chat.id)
    if not r or r["phase"] != "join":
        return await c.answer("Регистрация закрыта", show_alert=True)
    if c.from_user.id not in r["players"] and len(r["players"]) >= 10:
        return await c.answer("Мест нет", show_alert=True)
    u = users_repo.ensure_user(c.from_user.id, c.from_user.full_name, c.from_user.username or "")
    a = int(u["active"])
    style = c.data.split(":")[1]
    r["players"][c.from_user.id] = (c.from_user.first_name, a, style)
    await c.answer(f"Ты на старте: {DRIVERS[a]['name']} ({STYLES[style][0]})")


@router.callback_query(F.data.startswith("racepace:"))
async def cb_race_pace(c: CallbackQuery) -> None:
    r = active_races.get(c.message.chat.id)
    if not r or r["phase"] != "join":
        return await c.answer("Регистрация уже закрыта", show_alert=True)
    pace = c.data.split(":")[1]
    if pace in RACE_PACES:
        r["pace"] = pace
        await c.answer(f"Режим гонки: {RACE_PACES[pace]['label']}")


@router.message(Command("bet"))
async def cmd_bet(m: Message, command: CommandObject) -> None:
    r = active_races.get(m.chat.id)
    if not r or r["phase"] != "bet":
        return await m.answer("Сейчас ставки не принимаются.")
    bet_min = int(settings_repo.get_setting("bet_min", 10))
    bet_max = int(settings_repo.get_setting("bet_max", 1000))
    try:
        slot, amount = map(int, (command.args or "").split())
        slot -= 1
        assert 0 <= slot < len(r["grid"]) and bet_min <= amount <= bet_max
    except Exception:
        return await m.answer(f"Пример: /bet 3 100 (от {bet_min} до {bet_max})")
    if bets_repo.has_bet(m.chat.id, m.from_user.id):
        return await m.answer("Одна ставка на гонку.")
    if not users_repo.pay_coins(m.from_user.id, amount):
        return await m.answer("Не хватает монет.")
    bets_repo.place_bet(m.chat.id, m.from_user.id, slot, amount, r["odds"][slot])
    await m.answer(f"✅ Принято: <b>{amount}</b> на №{slot + 1} (<code>×{r['odds'][slot]}</code>)", parse_mode="HTML")
