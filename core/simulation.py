"""Движок симуляции гонок: навыки пилотов (темп, борьба, дождь, стабильность), ИИ и финансы."""
import random

from config.game_data import CHAMPIONSHIP_POINTS, DRIVERS, STYLES, TIRES, TRACK_KIND_LABELS, TRACK_LAPS, TRACKS
from core.ai_engine import ai_manage_rival_teams, car_performance
from core.departments import calculate_round_finances, process_pending_departments


# ---------- Быстрая чат-гонка (карты и ставки) ----------

def quick_lap(grid: list[dict]) -> None:
    for entry in grid:
        if entry["out"]:
            continue
        _, bonus, risk = STYLES.get(entry["style"], STYLES["mid"])
        if random.random() < risk / 5.0:
            entry["out"] = True
        else:
            entry["score"] += entry["rating"] + bonus + random.gauss(0, 12)


def quick_order(grid: list[dict]) -> list[dict]:
    return sorted(grid, key=lambda e: (e["out"], -e["score"]))


def calculate_odds(grid: list[dict], runs: int = 1200) -> list[float]:
    wins = [0] * len(grid)
    for _ in range(runs):
        copy = [dict(e, score=0.0, out=False) for e in grid]
        for _ in range(5):
            quick_lap(copy)
        winner = quick_order(copy)[0]
        wins[winner["slot"]] += 1
    return [round(min(15.0, max(1.05, 0.9 * runs / max(w, 1))), 2) for w in wins]


# ---------- Глубокая покруговая симуляция Гран-при карьеры ----------

def _driver_skills(season: dict, d_id: int) -> dict:
    """Возвращает актуальные навыки пилота с учётом тренировок сезона."""
    base = DRIVERS[d_id]
    cur_rating = float(season["rating"][d_id])
    delta = cur_rating - float(base["rating"])
    return {
        "pace": min(99.0, float(base.get("pace", base["rating"])) + delta),
        "racecraft": min(99.0, float(base.get("racecraft", base["rating"])) + delta),
        "wet": min(99.0, float(base.get("wet", base["rating"])) + delta),
        "consistency": min(99.0, float(base.get("consistency", base["rating"])) + delta),
    }


def simulate_career_round(season: dict, overrides: dict | None = None, laps: int | None = None) -> dict:
    """Проводит полный этап чемпионата на полной реальной дистанции кругов с ИИ-анализом после финиша."""
    overrides = overrides or {}
    rnd = int(season.get("round", 0))
    if rnd >= len(TRACKS):
        return {"finished": True, "text": "Сезон уже завершён!", "results": [], "laps": [], "total_laps": 0}

    track_name, kind = TRACKS[rnd]
    total_laps = int(laps) if laps else int(TRACK_LAPS[rnd])
    laps = total_laps
    rain_chance = float(overrides.get("rain_chance", 0.16))
    sc_chance = float(overrides.get("safety_car_chance", 0.18))
    rain = random.random() < rain_chance

    log_events: list[str] = []
    # Запоминаем, какие команды запускали улучшения перед этим этапом (для заданий!)
    had_upgrade_by_team = {i: bool(t.get("pending")) for i, t in enumerate(season["teams"])}

    # 1. ИИ принимает решения за команды соперников
    ai_notes = ai_manage_rival_teams(season, overrides)
    log_events.extend(ai_notes[:3])

    # 2. Обработка всех разработок в производстве
    for team in season["teams"]:
        process_pending_departments(season, team, log_events, overrides)

    # 3. Формирование стартовой решётки (квалификация: болид + чистый темп пилота + дождь)
    grid = []
    for t_idx, team in enumerate(season["teams"]):
        car = car_performance(team, kind)
        morale_bonus = (team.get("morale", 70) - 70) * 0.04
        tire_key = team.get("tire", "med")
        style_key = team.get("style", "mid")
        for d_id in team["drivers"]:
            sk = _driver_skills(season, d_id)
            quali_skill = sk["wet"] if rain else sk["pace"]
            quali = car * 0.62 + quali_skill * 0.38 + random.gauss(0, 2.0)
            grid.append(
                {
                    "team_idx": t_idx,
                    "team": team["name"],
                    "color": team.get("color", "#64c4ff"),
                    "boss": team["boss"],
                    "is_human": bool(team.get("uid")),
                    "driver_id": d_id,
                    "driver": DRIVERS[d_id]["name"],
                    "number": DRIVERS[d_id]["number"],
                    "car": round(car, 1),
                    "driver_rating": round(float(season["rating"][d_id]), 1),
                    "skills": sk,
                    "rel": int(team.get("rel", 75)),
                    "pit": int(team.get("pit", 70)),
                    "morale": morale_bonus,
                    "tire": tire_key,
                    "style": style_key,
                    "quali": quali,
                    "score": 0.0,
                    "out": False,
                    "dnf_reason": "",
                    "pitted": False,
                    "pit_lap": random.randint(max(2, laps // 3), max(3, (laps * 2) // 3)),
                    "best_lap": 999.0,
                }
            )

    grid.sort(key=lambda e: -e["quali"])
    for pos, e in enumerate(grid):
        e["start_pos"] = pos + 1
        e["score"] = (len(grid) - pos) * 0.35

    # 4. Покруговая симуляция
    lap_frames: list[dict] = []
    safety_car_lap = random.randint(3, max(4, laps - 2)) if random.random() < sc_chance else -1
    dnf_reasons = ["отказ мотора", "гидравлика", "перегрев тормозов", "контакт", "ошибка и вылет"]

    for lap in range(1, laps + 1):
        lap_events = []
        is_sc = lap == safety_car_lap
        if is_sc:
            lap_events.append(f"🟡 Safety Car! Пелотон сжался.")
            log_events.append(f"🟡 Круг {lap}: Safety Car на трассе!")

        for e in grid:
            if e["out"]:
                continue
            sk = e["skills"]
            tire = TIRES.get(e["tire"], TIRES["med"])
            _, style_bonus, style_risk = STYLES.get(e["style"], STYLES["mid"])
            style_pace = style_bonus * 0.35

            # Риск схода зависит от надёжности болида И стабильности пилота (consistency)
            mistake_factor = max(0.0, (95.0 - sk["consistency"]) / 650.0) / laps
            dnf_prob = max(
                0.0005,
                ((100 - e["rel"]) / 260.0) / laps
                + (style_risk * 0.035) / laps
                + mistake_factor
                + (0.004 if rain else 0.0) / max(1, laps / 10.0),
            )
            if random.random() < dnf_prob:
                e["out"] = True
                e["dnf_reason"] = random.choice(dnf_reasons)
                lap_events.append(f"💥 {e['driver']} ({e['team']}) — {e['dnf_reason']}")
                log_events.append(f"💥 Круг {lap}: {e['driver']} ({e['team']}) — {e['dnf_reason']}")
                continue

            # Пит-стоп
            pit_penalty = 0.0
            if not e["pitted"] and lap == e["pit_lap"]:
                e["pitted"] = True
                if random.random() < max(0.04, (100 - e["pit"]) / 190.0):
                    pit_penalty = 2.6
                    lap_events.append(f"🛞 Заминка на пит-стопе: {e['driver']} ({e['team']})")
                    if e["is_human"]:
                        log_events.append(f"🛞 {e['team']}: медленный пит-стоп у {e['driver']}")

            # Износ шин: масштабируется под полную дистанцию трассы
            progress = lap / max(1, laps)
            wear = max(0.0, (progress - 0.25) * 8.0) * tire["wear_penalty"] * (0.35 if e["pitted"] else 0.70)
            # Разброс меньше у стабильных пилотов
            sigma = (1.8 if rain else 1.2) * (1.2 - min(0.35, (sk["consistency"] - 65) * 0.008))
            if rain:
                driver_perf = sk["wet"] * 0.65 + sk["racecraft"] * 0.35
                driver_weight = 0.45
            else:
                driver_perf = sk["pace"] * 0.55 + sk["racecraft"] * 0.45
                driver_weight = 0.34
            car_weight = 1.0 - driver_weight
            lap_perf = (
                e["car"] * car_weight
                + driver_perf * driver_weight
                + e["morale"]
                + tire["pace"] * 0.45
                + style_pace
                - wear * 0.35
                - pit_penalty
                + random.gauss(0, sigma)
            )
            e["score"] += lap_perf
            est_time = round(max(72.0, 108.0 - lap_perf * 0.28 + (5.5 if rain else 0.0) + (18.0 if is_sc else 0.0)), 3)
            if est_time < e["best_lap"]:
                e["best_lap"] = est_time

        if is_sc:
            alive = [e for e in grid if not e["out"]]
            if alive:
                top_score = max(e["score"] for e in alive)
                for e in alive:
                    e["score"] = top_score - (top_score - e["score"]) * 0.35

        ordered = sorted(grid, key=lambda x: (x["out"], -x["score"]))
        leader_score = ordered[0]["score"] if ordered and not ordered[0]["out"] else 0.0
        lap_frames.append(
            {
                "lap": lap,
                "safety_car": is_sc,
                "events": lap_events,
                "standings": [
                    {
                        "pos": pos + 1,
                        "driver": e["driver"],
                        "number": e["number"],
                        "team": e["team"],
                        "color": e["color"],
                        "is_human": e["is_human"],
                        "out": e["out"],
                        "gap": "DNF" if e["out"] else ("LEADER" if pos == 0 else f"+{(leader_score - e['score']) * 0.35:.1f}s"),
                    }
                    for pos, e in enumerate(ordered)
                ],
            }
        )

    # 5. Итоги гонки и начисление очков
    final_order = sorted(grid, key=lambda x: (x["out"], -x["score"]))
    fastest = min((e for e in final_order if not e["out"]), key=lambda x: x["best_lap"], default=None)

    team_points_gained: dict[int, int] = {i: 0 for i in range(len(season["teams"]))}
    team_results_map: dict[int, list[dict]] = {i: [] for i in range(len(season["teams"]))}
    results_data = []

    for pos, e in enumerate(final_order):
        pts = CHAMPIONSHIP_POINTS[pos] if pos < 10 and not e["out"] else 0
        fl = fastest is not None and e["driver_id"] == fastest["driver_id"]
        if fl and pos < 10:
            pts += 1
        season["dp"][e["driver_id"]] = int(season["dp"][e["driver_id"]]) + pts
        season["teams"][e["team_idx"]]["points"] = int(season["teams"][e["team_idx"]]["points"]) + pts
        team_points_gained[e["team_idx"]] += pts
        row = {
            "pos": pos + 1,
            "driver_id": e["driver_id"],
            "driver": e["driver"],
            "number": e["number"],
            "team": e["team"],
            "color": e["color"],
            "boss": e["boss"],
            "is_human": e["is_human"],
            "out": e["out"],
            "dnf_reason": e["dnf_reason"],
            "points": pts,
            "fastest_lap": fl,
            "best_lap": None if e["out"] else e["best_lap"],
            "car": e["car"],
            "start_pos": e.get("start_pos", pos + 1),
            "pos_gain": e.get("start_pos", pos + 1) - (pos + 1),
        }
        results_data.append(row)
        team_results_map[e["team_idx"]].append(row)

    # 6. Финансы: призовые + сила команды + спонсор + задания + мерч - зарплаты
    finances_summary = {}
    human_finance_lines = []
    for t_idx, team in enumerate(season["teams"]):
        fin = calculate_round_finances(
            team,
            season,
            team_points_gained[t_idx],
            overrides=overrides,
            team_results=team_results_map[t_idx],
            had_upgrade=had_upgrade_by_team[t_idx],
        )
        finances_summary[team["name"]] = fin
        team["ready"] = False
        if team_points_gained[t_idx] >= 12:
            team["morale"] = min(100, team.get("morale", 70) + 4)
        elif team_points_gained[t_idx] == 0:
            team["morale"] = max(40, team.get("morale", 70) - 2)
        if team.get("uid"):
            goal_ico = "✅" if fin["sponsor_goal_met"] else "▫️"
            extra = f" | Квесты: +{fin['quest_reward']}м" if fin["quest_reward"] else ""
            human_finance_lines.append(
                f"💼 <b>{team['name']}</b>: <b>{fin['net']:+.1f} млн</b> "
                f"(приз +{fin['prize']} · сила +{fin['strength_payout']} · спонсор {goal_ico} +{fin['sponsor_total']}{extra} · з/п -{fin['salary']})"
            )

    season["round"] = rnd + 1
    season_finished = season["round"] >= len(TRACKS)
    champion = None
    constructor_champion = None

    if season_finished:
        best_d = max(range(len(DRIVERS)), key=lambda d: season["dp"][d])
        best_t = max(season["teams"], key=lambda t: t["points"])
        champion = {"driver": DRIVERS[best_d]["name"], "points": season["dp"][best_d]}
        constructor_champion = {"team": best_t["name"], "boss": best_t["boss"], "points": best_t["points"]}

    # 7. Красиво оформленный отчёт для Telegram
    weather = "🌧 Дождь" if rain else "☀️ Сухо"
    lines = [
        f"🏁 <b>Этап {rnd + 1}/{len(TRACKS)}: {track_name}</b> ({TRACK_KIND_LABELS[kind]} · {weather})",
    ]
    if fastest:
        lines.append(f"⚡ Быстрый круг: <b>{fastest['driver']}</b> ({fastest['best_lap']:.3f}s)")
    if log_events:
        lines.append("")
        lines.append("📰 <b>События уик-энда:</b>")
        lines.extend(f"• {ev}" for ev in log_events[:6])
    lines.append("")
    lines.append("🏆 <b>Топ-10 на финише:</b>")
    for r in results_data[:10]:
        medal = "🥇" if r["pos"] == 1 else "🥈" if r["pos"] == 2 else "🥉" if r["pos"] == 3 else f"<b>{r['pos']}.</b>"
        mark = "💥" if r["out"] else medal
        pts_txt = f" <b>+{r['points']}</b>" if r["points"] else ""
        fl_txt = " ⚡" if r["fastest_lap"] else ""
        boss_mark = " 👤" if r["is_human"] else ""
        lines.append(f"{mark} #{r['number']} {r['driver']} (<i>{r['team']}</i>){boss_mark}{pts_txt}{fl_txt}")

    dnfs = [r for r in results_data if r["out"]]
    if dnfs:
        lines.append("\n💥 <b>Сходы:</b> " + ", ".join(f"{d['driver']} ({d['dnf_reason']})" for d in dnfs[:5]))

    if human_finance_lines:
        lines.append("")
        lines.append("💰 <b>Доходы менеджеров:</b>")
        lines.extend(human_finance_lines)

    if season_finished and champion and constructor_champion:
        lines.append(
            f"\n👑 <b>ЧЕМПИОН ПИЛОТОВ:</b> {champion['driver']} ({champion['points']} очк.)\n"
            f"🏆 <b>КУБОК КОНСТРУКТОРОВ:</b> {constructor_champion['team']} ({constructor_champion['boss']}, {constructor_champion['points']} очк.)"
        )

    # Пост-гоночный анализ ИИ
    finishers = [r for r in results_data if not r["out"]]
    mvp = max(finishers, key=lambda r: (r["pos_gain"], -r["pos"]), default=None)
    flop = min(finishers, key=lambda r: (r["pos_gain"], -r["pos"]), default=None)
    analysis_lines = [
        f"🧠 <b>Анализ гонки ИИ — {track_name} ({total_laps} кругов)</b>",
        f"• Погода: {'дождь (решали навыки пилотов в дождь — 45% веса)' if rain else 'сухо (ключевым был баланс болида и темпа — 66% / 34%)'}.",
    ]
    if mvp:
        gain_txt = f"+{mvp['pos_gain']} поз." if mvp["pos_gain"] > 0 else "стабильно с поула/лидеров"
        analysis_lines.append(
            f"• 🦸 <b>Герой этапа:</b> #{mvp['number']} {mvp['driver']} (<i>{mvp['team']}</i>) — финиш P{mvp['pos']} ({gain_txt})."
        )
    if flop and flop != mvp and flop["pos_gain"] < 0:
        analysis_lines.append(
            f"• 📉 <b>Потеря темпа:</b> #{flop['number']} {flop['driver']} (<i>{flop['team']}</i>) — P{flop['start_pos']} → P{flop['pos']} ({flop['pos_gain']})."
        )
    if safety_car_lap > 0:
        analysis_lines.append(f"• 🟡 <b>Safety Car</b> на {safety_car_lap}-м круге сжал пелотон и обострил борьбу.")
    if dnfs:
        analysis_lines.append(f"• 🔧 Сходов за гонку: <b>{len(dnfs)}</b>. Высокая надёжность и стабильность пилота критически важны.")
    if rnd + 1 < len(TRACKS):
        nxt_name, nxt_kind = TRACKS[rnd + 1]
        analysis_lines.append(f"• ➡️ <b>Следующий этап:</b> {nxt_name} ({TRACK_KIND_LABELS[nxt_kind]}, {TRACK_LAPS[rnd + 1]} кругов) — готовьте пакет улучшений!")
    analysis_text = "\n".join(analysis_lines)

    report_text = "\n".join(lines)
    season["last_race"] = {
        "round": rnd + 1,
        "track": track_name,
        "total_laps": total_laps,
        "kind": kind,
        "rain": rain,
        "safety_car": safety_car_lap > 0,
        "fastest": fastest["driver"] if fastest else None,
        "results": results_data,
        "events": log_events[:12],
        "text": report_text,
        "analysis": analysis_text,
    }

    return {
        "finished": season_finished,
        "round": rnd + 1,
        "track": track_name,
        "total_laps": total_laps,
        "kind_label": TRACK_KIND_LABELS[kind],
        "rain": rain,
        "safety_car": safety_car_lap > 0,
        "fastest": fastest["driver"] if fastest else None,
        "results": results_data,
        "events": log_events,
        "laps": lap_frames,
        "finances": finances_summary,
        "champion": champion,
        "constructor_champion": constructor_champion,
        "text": report_text,
        "analysis": analysis_text,
    }
