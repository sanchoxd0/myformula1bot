"""Команды карьеры менеджера: HD-таблица при каждом изменении очков, режимы гонок, спонсоры и задания."""
import asyncio

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from bot.keyboards import make_kb
from config.difficulties import DIFFICULTIES, get_difficulty
from config.game_data import DRIVERS, RACE_PACES, STYLES, TIRES, TRACK_KIND_LABELS, TRACKS
from core.ai_engine import ai_chief_engineer_advice, ai_predict_race, ai_research_simulation, average_car_rating
from core.departments import DEPT_NAMES, RD_MODES, department_cost, get_dept_summary, get_market_candidates, sign_driver
from core.income import SPONSORS, format_income_view
from core.season_service import (
    assign_team,
    choose_team_sponsor,
    create_season,
    format_standings_text,
    get_player_team,
    get_standings_image_bytes,
    mark_ready_or_simulate,
    set_season_pace,
    start_department_upgrade,
    update_race_strategy,
)
from database import seasons_repo, settings_repo

router = Router(name="career")


def _season_key(chat_id: int) -> int:
    return int(chat_id)


def _bar(val: int, total: int = 100, length: int = 8) -> str:
    filled = max(0, min(length, round((val / max(1, total)) * length)))
    return "▰" * filled + "▱" * (length - filled)


async def send_standings_photo(target: Message, season: dict, caption: str | None = None, title_round: str | None = None) -> None:
    """Генерирует и отправляет HD-фотографию турнирной таблицы 2026."""
    png = await asyncio.to_thread(get_standings_image_bytes, season, title_round)
    photo = BufferedInputFile(png, filename="f1_2026_standings.png")
    await target.answer_photo(
        photo=photo,
        caption=(caption or format_standings_text(season))[:1024],
        parse_mode="HTML",
    )


async def _broadcast_race_with_pace(target: Message, result: dict, pace: str) -> None:
    """Проводит трансляцию гонки на полной дистанции кругов согласно режиму (fast / standard / full)."""
    laps = result.get("laps", [])
    total_laps = int(result.get("total_laps") or len(laps))
    weather = "🌧 Дождь" if result.get("rain") else "☀️ Сухо"
    header = f"🏁 <b>Этап {result['round']}: {result['track']}</b> ({total_laps} кругов · {weather})"

    if pace == "fast" or not laps:
        board = await target.answer(f"{header}\n⚡ Быстрый проход гонки (5 сек)...", parse_mode="HTML")
        await asyncio.sleep(5)
        try:
            await board.delete()
        except Exception:
            pass
    elif pace == "standard":
        board = await target.answer(f"{header}\n⏱ Стандартный проход (20 сек)...", parse_mode="HTML")
        steps = 4
        indices = [min(len(laps) - 1, max(0, round((i + 1) * len(laps) / steps) - 1)) for i in range(steps)]
        for idx in indices:
            await asyncio.sleep(5)
            frame = laps[idx]
            lines = [f"{header} · <b>Круг {frame['lap']}/{total_laps}</b>"]
            if frame.get("safety_car"):
                lines.append("🟡 <b>SAFETY CAR!</b>")
            for row in frame["standings"][:10]:
                mark = "💥" if row["out"] else f"<b>{row['pos']}.</b>"
                mine = " 👤" if row["is_human"] else ""
                lines.append(f"{mark} #{row['number']} {row['driver']}{mine} <code>{row['gap']}</code>")
            if frame.get("events"):
                lines.append("\n" + "\n".join(frame["events"][:3]))
            try:
                await board.edit_text("\n".join(lines), parse_mode="HTML")
            except Exception:
                pass
    else:
        # Полный режим: до 14 равномерных ключевых кругов полной дистанции каждые 2 секунды
        board = await target.answer(f"{header}\n🏁 Полная трансляция (каждые 2 сек)...", parse_mode="HTML")
        max_updates = min(len(laps), 14)
        step = max(1, len(laps) / max_updates)
        indices = sorted({min(len(laps) - 1, int(round(i * step))) for i in range(max_updates)} | {len(laps) - 1})
        for idx in indices:
            await asyncio.sleep(2)
            frame = laps[idx]
            lines = [f"{header} · <b>Круг {frame['lap']}/{total_laps}</b>"]
            if frame.get("safety_car"):
                lines.append("🟡 <b>SAFETY CAR!</b> Пелотон сжался.")
            for row in frame["standings"][:10]:
                mark = "💥" if row["out"] else f"<b>{row['pos']}.</b>"
                mine = " 👤" if row["is_human"] else ""
                lines.append(f"{mark} #{row['number']} {row['driver']}{mine} <code>{row['gap']}</code>")
            if frame.get("events"):
                lines.append("\n📰 " + "\n• ".join(frame["events"][:4]))
            try:
                await board.edit_text("\n".join(lines), parse_mode="HTML")
            except Exception:
                pass

    # Итоговый отчёт + Анализ гонки ИИ + свежая HD-фотография таблицы
    await target.answer(result["text"], parse_mode="HTML")
    if result.get("analysis"):
        await target.answer(result["analysis"], parse_mode="HTML")
    updated_season = seasons_repo.load_season(_season_key(target.chat.id))
    if updated_season:
        caption = (
            f"📸 <b>Обновлённая таблица после этапа {result['round']}/24 ({result['track']})</b>\n"
            f"Победитель: <b>{result['results'][0]['driver']}</b> ({result['results'][0]['team']})"
        )
        await send_standings_photo(target, updated_season, caption=caption)


def _hq_view(season: dict, team: dict):
    overrides = settings_repo.get_all_settings()
    rnd = min(len(TRACKS) - 1, season["round"])
    t_name, t_kind = TRACKS[rnd]
    pace_label = RACE_PACES.get(season.get("pace", "standard"), RACE_PACES["standard"])["label"]

    drivers_lines = []
    for k in team["drivers"]:
        d = DRIVERS[k]
        drivers_lines.append(
            f"• <b>#{d['number']} {d['name']}</b> — рейт. <b>{season['rating'][k]:.1f}</b> "
            f"(темп {d['pace']} · борьба {d['racecraft']} · дождь {d['wet']} · стаб. {d['consistency']})"
        )

    pending_names = [
        DEPT_NAMES.get(p["key"] if isinstance(p, dict) else p, str(p)) for p in team.get("pending", [])
    ]
    text = (
        f"🏢 <b>{team['name']}</b> · Этап {season['round'] + 1}/{len(TRACKS)} ({t_name}, {TRACK_KIND_LABELS[t_kind]})\n"
        f"⚙️ Сложность: <b>{get_difficulty(season['diff'], overrides)['label']}</b> · Режим гонок: <b>{pace_label}</b>\n"
        f"💰 Бюджет: <b>{team['money']:.1f} млн</b> · 👥 Фанаты: <b>{team['fans']}к</b> · 😊 Мораль: <b>{team.get('morale', 70)}%</b>\n"
        f"\n🏎 <b>Болид (рейт. {average_car_rating(team)}):</b>\n"
        f"⚡ Мотор: <code>{_bar(team['engine'])}</code> {team['engine']}\n"
        f"🌬 Аэро:  <code>{_bar(team['aero'])}</code> {team['aero']}\n"
        f"🛞 Шасси: <code>{_bar(team['chassis'])}</code> {team['chassis']}\n"
        f"🛡 Надёж.:<code>{_bar(team['rel'])}</code> {team['rel']}\n"
        f"⏱ Пит: {team.get('pit', 70)} · 🏭 Завод ур.{team.get('factory', 1)} · 🧠 ИИ-лаб ур.{team.get('sim_lab', 1)}\n"
        f"📣 Маркетинг ур.{team.get('marketing', 1)} · 👥 PR ур.{team.get('pr', 1)} · 🎓 Академия ур.{team.get('academy', 1)}\n"
        f"\n🧑‍✈️ <b>Пилоты:</b>\n" + "\n".join(drivers_lines) + "\n"
        f"\n🎯 Шины: <b>{TIRES[team.get('tire', 'med')]['label']}</b> · Темп: <b>{STYLES[team.get('style', 'mid')][0]}</b>\n"
        f"⏳ В производстве: {', '.join(pending_names) or 'ничего'}"
    )
    depts = get_dept_summary(team, season["diff"], overrides)
    rows = []
    pair: list[tuple[str, str]] = []
    for d in depts:
        mark = "⏳ " if d["pending"] else f"{d['icon']} "
        pair.append((f"{mark}{d['name']} {d['cost']}м", f"buy:{d['key']}"))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)

    rows.append([("💰 Доходы / Спонсоры", "inc:view"), ("⏱ Темп гонки", "pace:menu")])
    rows.append([("🔁 Рынок пилотов", "mkt:list"), ("🎯 Стратегия", "strat:menu")])
    rows.append([("🤖 Совет ИИ", "menu:ai"), ("🔬 Исследование ИИ", "ai:lab")])
    rows.append([("🏁 Готов к гонке", "race:ready"), ("📸 Таблица HD", "tbl:show")])
    return text, make_kb(rows)


@router.message(Command("career"))
async def cmd_career(m: Message) -> None:
    s = seasons_repo.load_season(_season_key(m.chat.id))
    if s and s["round"] < len(TRACKS) and s.get("owner") != m.from_user.id and m.chat.type != "private":
        return await m.answer(
            "Сезон уже идёт. Свободную команду можно взять: /join. Начать заново может только создатель."
        )
    overrides = settings_repo.get_all_settings()
    buttons = [
        [(f"{v['label']} ({int(get_difficulty(k, overrides)['budget'])} млн)", f"new:{k}:{m.from_user.id}:chat")]
        for k, v in DIFFICULTIES.items()
    ]
    await m.answer(
        "🏁 <b>Новый общий сезон 2026 (24 пилота, все с 0 очков)</b>\nВыбери сложность:",
        reply_markup=make_kb(buttons),
        parse_mode="HTML",
    )


@router.message(Command("solo"))
async def cmd_solo(m: Message) -> None:
    overrides = settings_repo.get_all_settings()
    buttons = [
        [(f"{v['label']} ({int(get_difficulty(k, overrides)['budget'])} млн)", f"new:{k}:{m.from_user.id}:solo")]
        for k, v in DIFFICULTIES.items()
    ]
    await m.answer(
        "🤖 <b>Соло-карьера 2026 против ИИ (24 пилота, старт с 0 очков)</b>\nВыбери сложность:",
        reply_markup=make_kb(buttons),
        parse_mode="HTML",
    )


@router.message(Command("join"))
async def cmd_career_join(m: Message) -> None:
    s = seasons_repo.load_season(_season_key(m.chat.id))
    if not s:
        return await m.answer("Сначала запусти сезон: /career или /solo")
    free = [[(f"{t['name']} (рейт. {average_car_rating(t)})", f"team:{i}")] for i, t in enumerate(s["teams"]) if not t.get("uid")]
    if not free:
        return await m.answer("Свободных команд не осталось.")
    await m.answer("Выбери команду:", reply_markup=make_kb(free))


@router.callback_query(F.data.startswith("new:"))
async def cb_new_season(c: CallbackQuery) -> None:
    parts = c.data.split(":")
    diff, owner = parts[1], int(parts[2])
    mode = parts[3] if len(parts) > 3 else "chat"
    if c.from_user.id != owner:
        return await c.answer("Это выбор создателя сезона", show_alert=True)
    solo = mode == "solo"
    s = create_season(_season_key(c.message.chat.id), diff, c.from_user.id, solo=solo, pace="standard")
    overrides = settings_repo.get_all_settings()
    d_info = get_difficulty(diff, overrides)
    title = "Соло-сезон 2026 против ИИ" if solo else "Общий сезон 2026"
    await c.message.edit_text(
        f"✅ <b>{title} создан!</b>\n"
        f"Сложность: <b>{d_info['label']}</b> · Бюджет: <b>{int(d_info['budget'])} млн</b> · Этапов: <b>{len(TRACKS)}</b>\n"
        f"Все 24 пилота и 11 команд стартуют с <b>0 очков</b>!\n\nВыбери команду:",
        reply_markup=make_kb([[(f"{t['name']} (рейт. {average_car_rating(t)})", f"team:{i}")] for i, t in enumerate(s["teams"])]),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("team:"))
async def cb_pick_team(c: CallbackQuery) -> None:
    idx = int(c.data.split(":")[1])
    ok, msg, _ = assign_team(_season_key(c.message.chat.id), idx, c.from_user.id, c.from_user.first_name)
    if not ok:
        return await c.answer(msg, show_alert=True)
    await c.answer(msg)
    await c.message.answer(
        f"🏁 <b>{msg}</b>\n\n"
        f"Управление: /hq · Доходы и спонсоры: /income · Темп гонки: /pace · Совет ИИ: /ai · Старт: /ready",
        parse_mode="HTML",
    )


@router.message(Command("pace"))
async def cmd_pace(m: Message) -> None:
    s = seasons_repo.load_season(_season_key(m.chat.id))
    cur = s.get("pace", "standard") if s else "standard"
    rows = [
        [(f"{'✅ ' if cur == k else ''}{meta['label']}", f"pace:set:{k}")]
        for k, meta in RACE_PACES.items()
    ]
    await m.answer(
        "⏱ <b>Выбери режим прохода гонок:</b>\n"
        "• <b>Быстрый</b> — сводка через 5 секунд\n"
        "• <b>Стандарт</b> — 4 обновления за 20 секунд\n"
        "• <b>Полный</b> — события каждого круга каждые 2 секунды",
        reply_markup=make_kb(rows),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "pace:menu")
async def cb_pace_menu(c: CallbackQuery) -> None:
    await c.answer()
    await cmd_pace(c.message)


@router.callback_query(F.data.startswith("pace:set:"))
async def cb_pace_set(c: CallbackQuery) -> None:
    pace = c.data.split(":")[2]
    ok, msg = set_season_pace(_season_key(c.message.chat.id), pace)
    await c.answer(msg, show_alert=True)
    if ok:
        await c.message.answer(f"✅ {msg}\n{RACE_PACES[pace]['desc']}")


@router.message(Command("income", "sponsors"))
async def cmd_income(m: Message) -> None:
    s = seasons_repo.load_season(_season_key(m.chat.id))
    t = s and get_player_team(s, m.from_user.id)
    if not t:
        return await m.answer("У тебя нет команды: /career или /solo")
    rows = [
        [(f"{'✅ ' if t.get('sponsor') == k else ''}{meta['name']} (база {meta['base']}м / +{meta['bonus']}м)", f"sp:{k}")]
        for k, meta in SPONSORS.items()
    ]
    await m.answer(format_income_view(t), reply_markup=make_kb(rows), parse_mode="HTML")


@router.callback_query(F.data == "inc:view")
async def cb_income_view(c: CallbackQuery) -> None:
    s = seasons_repo.load_season(_season_key(c.message.chat.id))
    t = s and get_player_team(s, c.from_user.id)
    if not t:
        return await c.answer("Нет команды", show_alert=True)
    rows = [
        [(f"{'✅ ' if t.get('sponsor') == k else ''}{meta['name']} (база {meta['base']}м / +{meta['bonus']}м)", f"sp:{k}")]
        for k, meta in SPONSORS.items()
    ]
    await c.answer()
    await c.message.answer(format_income_view(t), reply_markup=make_kb(rows), parse_mode="HTML")


@router.callback_query(F.data.startswith("sp:"))
async def cb_choose_sponsor(c: CallbackQuery) -> None:
    sp_key = c.data.split(":")[1]
    ok, msg = choose_team_sponsor(_season_key(c.message.chat.id), c.from_user.id, sp_key)
    await c.answer(msg, show_alert=True)
    if ok:
        s = seasons_repo.load_season(_season_key(c.message.chat.id))
        t = s and get_player_team(s, c.from_user.id)
        if t:
            rows = [
                [(f"{'✅ ' if t.get('sponsor') == k else ''}{meta['name']} (база {meta['base']}м / +{meta['bonus']}м)", f"sp:{k}")]
                for k, meta in SPONSORS.items()
            ]
            try:
                await c.message.edit_text(format_income_view(t), reply_markup=make_kb(rows), parse_mode="HTML")
            except Exception:
                pass


@router.message(Command("hq"))
async def cmd_hq(m: Message) -> None:
    s = seasons_repo.load_season(_season_key(m.chat.id))
    t = s and get_player_team(s, m.from_user.id)
    if not t:
        return await m.answer("У тебя нет команды: /career, /solo или /join")
    text, markup = _hq_view(s, t)
    await m.answer(text, reply_markup=markup, parse_mode="HTML")


@router.callback_query(F.data == "menu:hq")
async def cb_menu_hq(c: CallbackQuery) -> None:
    s = seasons_repo.load_season(_season_key(c.message.chat.id))
    t = s and get_player_team(s, c.from_user.id)
    if not t:
        return await c.answer("Сначала создай сезон /career или /solo", show_alert=True)
    text, markup = _hq_view(s, t)
    await c.answer()
    await c.message.answer(text, reply_markup=markup, parse_mode="HTML")


@router.callback_query(F.data.startswith("buy:"))
async def cb_buy_dept(c: CallbackQuery) -> None:
    dept_key = c.data.split(":")[1]
    if dept_key in ("engine", "aero", "chassis", "rel"):
        s = seasons_repo.load_season(_season_key(c.message.chat.id))
        t = s and get_player_team(s, c.from_user.id)
        if not t:
            return await c.answer("Нет команды", show_alert=True)
        overrides = settings_repo.get_all_settings()
        rows = [
            [
                (
                    f"{meta['label']} ({department_cost(t, dept_key, s['diff'], overrides, mode)}м)",
                    f"rdmode:{dept_key}:{mode}",
                )
            ]
            for mode, meta in RD_MODES.items()
        ]
        await c.answer()
        return await c.message.answer(
            f"🔬 <b>Режим разработки: {DEPT_NAMES.get(dept_key, dept_key)}</b>\n"
            f"• Осторожно — выше шанс, меньше прирост.\n"
            f"• Агрессивно — выше риск и больше прирост.",
            reply_markup=make_kb(rows),
            parse_mode="HTML",
        )

    ok, msg = start_department_upgrade(_season_key(c.message.chat.id), c.from_user.id, dept_key)
    await c.answer(msg, show_alert=not ok)
    if ok:
        s = seasons_repo.load_season(_season_key(c.message.chat.id))
        t = s and get_player_team(s, c.from_user.id)
        if t:
            text, markup = _hq_view(s, t)
            try:
                await c.message.edit_text(text, reply_markup=markup, parse_mode="HTML")
            except Exception:
                pass


@router.callback_query(F.data.startswith("rdmode:"))
async def cb_buy_rdmode(c: CallbackQuery) -> None:
    _, dept_key, mode = c.data.split(":")
    ok, msg = start_department_upgrade(_season_key(c.message.chat.id), c.from_user.id, dept_key, rd_mode=mode)
    await c.answer(f"{DEPT_NAMES.get(dept_key, dept_key)}: {msg}", show_alert=True)


@router.callback_query(F.data == "mkt:list")
async def cb_market(c: CallbackQuery) -> None:
    s = seasons_repo.load_season(_season_key(c.message.chat.id))
    t = s and get_player_team(s, c.from_user.id)
    if not t:
        return await c.answer("Нет команды", show_alert=True)
    cands = get_market_candidates(s, t, limit=12)
    await c.answer()
    await c.message.answer(
        "🔁 <b>Рынок пилотов</b> (новый пилот заменит твоего слабейшего):",
        reply_markup=make_kb(
            [[(f"{x['name']} {x['rating']} · {x['price']}м ({x['from_team']})", f"sign:{x['driver_id']}")] for x in cands]
        ),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("sign:"))
async def cb_sign(c: CallbackQuery) -> None:
    d_id = int(c.data.split(":")[1])
    s = seasons_repo.load_season(_season_key(c.message.chat.id))
    t = s and get_player_team(s, c.from_user.id)
    if not t:
        return await c.answer("Нет команды", show_alert=True)
    ok, msg = sign_driver(s, t, d_id)
    if ok:
        seasons_repo.save_season(_season_key(c.message.chat.id), s, mode="solo" if s.get("solo") else "chat")
    await c.answer(msg, show_alert=True)


@router.callback_query(F.data == "strat:menu")
async def cb_strat_menu(c: CallbackQuery) -> None:
    rows = [
        [(f"🛞 {meta['label']}", f"strat:tire:{k}") for k, meta in TIRES.items()],
        [(f"⚡ {meta[0]}", f"strat:style:{k}") for k, meta in STYLES.items()],
    ]
    await c.answer()
    await c.message.answer("🎯 <b>Выбери стратегию на следующий Гран-при:</b>", reply_markup=make_kb(rows), parse_mode="HTML")


@router.callback_query(F.data.startswith("strat:"))
async def cb_strat_set(c: CallbackQuery) -> None:
    _, kind, val = c.data.split(":")
    ok, msg = update_race_strategy(
        _season_key(c.message.chat.id),
        c.from_user.id,
        tire=val if kind == "tire" else None,
        style=val if kind == "style" else None,
    )
    await c.answer(msg, show_alert=not ok)


async def _send_ai_report(target_message: Message, chat_id: int, user_id: int) -> None:
    s = seasons_repo.load_season(_season_key(chat_id))
    if not s:
        await target_message.answer("Сначала запусти сезон: /career или /solo")
        return
    t = get_player_team(s, user_id)
    forecast = ai_predict_race(s)
    lines = [
        f"🤖 <b>Аналитика ИИ — Этап {forecast['round']}: {forecast['track']}</b> ({forecast['kind_label']})",
    ]
    if forecast["favorite"]:
        lines.append(f"Фаворит: <b>{forecast['favorite']['driver']}</b> ({forecast['favorite']['win_prob']}%)")
    lines.append("\n<b>Топ-5 шансов на победу:</b>")
    for i, p in enumerate(forecast["top"][:5], 1):
        lines.append(f"{i}. {p['driver']} (<i>{p['team']}</i>) — <b>{p['win_prob']}%</b>")

    if t:
        advice = ai_chief_engineer_advice(s, t, settings_repo.get_all_settings())
        lines.append(f"\n🧠 <b>Совет инженера для {t['name']}:</b>")
        lines.append(advice["strategy_tip"])
        for rec in advice["recommendations"]:
            lines.append(f"• <b>{rec['action']}</b> ({rec['cost']}м): {rec['reason']}")
    await target_message.answer("\n".join(lines), parse_mode="HTML")


@router.message(Command("ai"))
async def cmd_ai(m: Message) -> None:
    await _send_ai_report(m, m.chat.id, m.from_user.id)


@router.callback_query(F.data == "menu:ai")
async def cb_menu_ai(c: CallbackQuery) -> None:
    await c.answer()
    await _send_ai_report(c.message, c.message.chat.id, c.from_user.id)


@router.callback_query(F.data == "ai:lab")
async def cb_ai_lab(c: CallbackQuery) -> None:
    rows = [
        [(f"🔬 {DEPT_NAMES[k]}", f"ailab:{k}") for k in ("engine", "aero")],
        [(f"🔬 {DEPT_NAMES[k]}", f"ailab:{k}") for k in ("chassis", "rel")],
        [(f"🔬 {DEPT_NAMES[k]}", f"ailab:{k}") for k in ("factory", "market")],
    ]
    await c.answer()
    await c.message.answer("🔬 <b>Симулятор исследований ИИ</b> — выбери отдел:", reply_markup=make_kb(rows), parse_mode="HTML")


@router.callback_query(F.data.startswith("ailab:"))
async def cb_ai_lab_run(c: CallbackQuery) -> None:
    dept_key = c.data.split(":")[1]
    s = seasons_repo.load_season(_season_key(c.message.chat.id))
    t = s and get_player_team(s, c.from_user.id)
    if not t:
        return await c.answer("Нет команды", show_alert=True)
    sim = ai_research_simulation(s, t, dept_key, settings_repo.get_all_settings())
    await c.answer()
    await c.message.answer(
        f"🔬 <b>Отчёт ИИ: {sim['name']}</b>\n"
        f"Цена: <b>{sim['cost']} млн</b> · Шанс успеха: <b>{sim['success_chance']}%</b>\n"
        f"Эффект: {sim['effect']}\n"
        f"Вердикт: <b>{sim['verdict']}</b>",
        parse_mode="HTML",
    )


@router.message(Command("ready", "gp"))
async def cmd_ready(m: Message) -> None:
    force = (m.text or "").startswith("/gp")
    status, data = mark_ready_or_simulate(_season_key(m.chat.id), m.from_user.id, force=force)
    if status == "error":
        return await m.answer(data["message"])
    if status == "waiting":
        return await m.answer("Ждём остальных менеджеров: " + ", ".join(data["waiting"]) + ". Создатель может запустить /gp")
    await _broadcast_race_with_pace(m, data, data.get("pace", "standard"))


@router.callback_query(F.data == "race:ready")
async def cb_ready(c: CallbackQuery) -> None:
    status, data = mark_ready_or_simulate(_season_key(c.message.chat.id), c.from_user.id, force=False)
    await c.answer()
    if status == "error":
        return await c.message.answer(data["message"])
    if status == "waiting":
        return await c.message.answer("Ждём: " + ", ".join(data["waiting"]))
    await _broadcast_race_with_pace(c.message, data, data.get("pace", "standard"))


@router.message(Command("table"))
async def cmd_table(m: Message) -> None:
    s = seasons_repo.load_season(_season_key(m.chat.id))
    if not s:
        # Даже без активного сезона покажем чистую стартовую HD-таблицу 2026 (все по 0)
        return await send_standings_photo(
            m,
            None,
            caption="📸 <b>Таблица F1 2026 (все по 0 очков)</b>\nЧтобы начать сезон: /solo или /career",
        )
    await send_standings_photo(m, s)


@router.callback_query(F.data == "tbl:show")
async def cb_table(c: CallbackQuery) -> None:
    s = seasons_repo.load_season(_season_key(c.message.chat.id))
    await c.answer()
    if not s:
        return await send_standings_photo(c.message, None, caption="📸 <b>Таблица F1 2026 (все по 0 очков)</b>")
    await send_standings_photo(c.message, s)


@router.message(Command("share"))
async def cmd_share(m: Message) -> None:
    s = seasons_repo.load_season(_season_key(m.chat.id))
    if not s or not s.get("last_race"):
        return await m.answer("Пока нет завершённых этапов для публикации.")
    await m.answer("📢 <b>Публикация итогов:</b>\n\n" + s["last_race"]["text"], parse_mode="HTML")
    await send_standings_photo(m, s)
