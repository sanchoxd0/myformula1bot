"""Встроенный ИИ-движок: управление командами-соперниками, исследования, прогнозы и аналитик."""
import math
import random

from config.difficulties import get_difficulty
from config.game_data import DRIVERS, TRACK_KIND_LABELS, TRACK_WEIGHTS, TRACKS
from core.departments.base import DEPARTMENTS, department_cost, rd_success_chance


def car_performance(team: dict, track_kind: str) -> float:
    """Вычисляет итоговую силу болида на конкретном типе трассы."""
    we, wa, wc = TRACK_WEIGHTS.get(track_kind, TRACK_WEIGHTS["bal"])
    sim_bonus = (team.get("sim_lab", 1) - 1) * 0.65
    return team["engine"] * we + team["aero"] * wa + team["chassis"] * wc + sim_bonus


def average_car_rating(team: dict) -> float:
    return round(
        team["engine"] * 0.30 + team["aero"] * 0.30 + team["chassis"] * 0.25 + team["rel"] * 0.15,
        1,
    )


def ai_manage_rival_teams(season: dict, overrides: dict | None = None) -> list[str]:
    """ИИ принимает решения за команды без человека: бюджет, слабые места, профиль трасс."""
    if overrides and int(overrides.get("ai_auto_develop_enabled", 1)) == 0:
        return []

    diff = get_difficulty(season.get("diff", "mid"), overrides)
    aggressiveness = float(diff.get("ai_growth", 0.45))
    next_idx = min(len(TRACKS) - 1, int(season.get("round", 0)))
    _, next_kind = TRACKS[next_idx]
    we, wa, wc = TRACK_WEIGHTS[next_kind]
    notes: list[str] = []

    for team in season["teams"]:
        if team.get("uid"):
            continue
        if random.random() > min(0.95, 0.30 + aggressiveness * 0.65):
            continue

        # Выбираем приоритетное направление развития
        candidates = {
            "engine": (95 - team["engine"]) * we * 1.4,
            "aero": (95 - team["aero"]) * wa * 1.4,
            "chassis": (95 - team["chassis"]) * wc * 1.4,
            "rel": max(0, 86 - team["rel"]) * 0.65,
            "pit": max(0, 84 - team.get("pit", 70)) * 0.30,
            "market": 12 if team.get("money", 0) < 25 else 3,
            "train": 7 if any(season["rating"][d] < 82 for d in team["drivers"]) else 2,
        }
        chosen = max(candidates, key=lambda k: candidates[k] + random.uniform(0, 6))
        price = department_cost(team, chosen, season.get("diff", "mid"), overrides)

        pending_keys = {p["key"] if isinstance(p, dict) else p for p in team.get("pending", [])}
        if float(team.get("money", 0)) >= price and chosen not in pending_keys:
            team["money"] = round(float(team["money"]) - price, 2)
            team.setdefault("pending", []).append({"key": chosen, "mode": "normal"})
            if chosen in ("engine", "aero", "chassis") and random.random() < 0.25:
                notes.append(f"🕵️ ИИ-разведка: {team['name']} готовит пакет «{DEPARTMENTS[chosen]['name']}».")
        elif random.random() < aggressiveness * 0.35:
            # Фоновый микропрогресс ИИ, чтобы соперники не отставали на высоких сложностях
            stat = random.choice(["engine", "aero", "chassis", "rel"])
            team[stat] = min(99, int(team.get(stat, 70)) + 1)

    return notes


def ai_predict_race(season: dict, track_idx: int | None = None) -> dict:
    """Аналитический прогноз ИИ на предстоящий этап."""
    idx = season["round"] if track_idx is None else track_idx
    idx = max(0, min(len(TRACKS) - 1, idx))
    track_name, kind = TRACKS[idx]
    scores = []
    for team in season["teams"]:
        perf = car_performance(team, kind)
        rel_factor = 0.85 + 0.15 * (team["rel"] / 100.0)
        for d in team["drivers"]:
            expected = (perf * 0.70 + season["rating"][d] * 0.30) * rel_factor
            scores.append(
                {
                    "driver_id": d,
                    "driver": DRIVERS[d]["name"],
                    "team": team["name"],
                    "boss": team["boss"],
                    "is_human": bool(team.get("uid")),
                    "expected": expected,
                    "car": round(perf, 1),
                    "rel": team["rel"],
                }
            )
    scores.sort(key=lambda x: -x["expected"])
    max_s = scores[0]["expected"] if scores else 1.0
    exp_weights = [math.exp((x["expected"] - max_s) * 0.45) for x in scores]
    total_w = sum(exp_weights) or 1.0

    predictions = []
    for item, w in zip(scores[:10], exp_weights[:10]):
        prob = round(100.0 * w / total_w, 1)
        predictions.append(
            {
                "driver": item["driver"],
                "team": item["team"],
                "boss": item["boss"],
                "is_human": item["is_human"],
                "win_prob": prob,
                "car": item["car"],
            }
        )

    return {
        "round": idx + 1,
        "track": track_name,
        "kind": kind,
        "kind_label": TRACK_KIND_LABELS.get(kind, kind),
        "favorite": predictions[0] if predictions else None,
        "top": predictions,
    }


def ai_chief_engineer_advice(season: dict, team: dict, overrides: dict | None = None) -> dict:
    """Персональные рекомендации встроенного ИИ-инженера для команды игрока."""
    idx = min(len(TRACKS) - 1, int(season.get("round", 0)))
    track_name, kind = TRACKS[idx]
    we, wa, wc = TRACK_WEIGHTS[kind]

    # Сравнение со средним по пелотону
    avg_eng = sum(t["engine"] for t in season["teams"]) / len(season["teams"])
    avg_aero = sum(t["aero"] for t in season["teams"]) / len(season["teams"])
    avg_cha = sum(t["chassis"] for t in season["teams"]) / len(season["teams"])
    avg_rel = sum(t["rel"] for t in season["teams"]) / len(season["teams"])

    gaps = [
        ("engine", "Мотор", team["engine"] - avg_eng, we),
        ("aero", "Аэродинамика", team["aero"] - avg_aero, wa),
        ("chassis", "Шасси", team["chassis"] - avg_cha, wc),
        ("rel", "Надёжность", team["rel"] - avg_rel, 0.32),
    ]
    gaps.sort(key=lambda g: g[2] * g[3])
    weakest_key, weakest_name, weakest_gap, _ = gaps[0]

    recommendations = []
    money = float(team.get("money", 0))
    pending_keys = {p["key"] if isinstance(p, dict) else p for p in team.get("pending", [])}

    if weakest_key not in pending_keys:
        c = department_cost(team, weakest_key, season.get("diff", "mid"), overrides)
        chance = int(rd_success_chance(team, weakest_key, season.get("diff", "mid"), overrides) * 100)
        recommendations.append(
            {
                "action": f"Усилить {weakest_name}",
                "dept": weakest_key,
                "reason": f"Отставание от среднего по пелотону: {weakest_gap:+.1f}. Важно для {track_name} ({TRACK_KIND_LABELS[kind]}). Шанс успеха: {chance}%.",
                "cost": c,
                "affordable": money >= c,
            }
        )

    if team.get("rel", 70) < 76 and "rel" not in pending_keys and weakest_key != "rel":
        c = department_cost(team, "rel", season.get("diff", "mid"), overrides)
        recommendations.append(
            {
                "action": "Поднять надёжность",
                "dept": "rel",
                "reason": "Риск схода выше нормы. Каждый сход стоит дорогих очков и призовых.",
                "cost": c,
                "affordable": money >= c,
            }
        )

    if money < 22 and "market" not in pending_keys:
        c = department_cost(team, "market", season.get("diff", "mid"), overrides)
        recommendations.append(
            {
                "action": "Инвестировать в маркетинг",
                "dept": "market",
                "reason": "Бюджет проседает — рост фан-базы и спонсоров стабилизирует экономику.",
                "cost": c,
                "affordable": money >= c,
            }
        )

    if team.get("factory", 1) < 3 and money >= department_cost(team, "factory", season.get("diff", "mid"), overrides):
        c = department_cost(team, "factory", season.get("diff", "mid"), overrides)
        recommendations.append(
            {
                "action": "Расширить завод",
                "dept": "factory",
                "reason": "Постоянно снижает цену улучшений болида и повышает шанс успеха R&D.",
                "cost": c,
                "affordable": True,
            }
        )

    # Совет по стратегии шин и темпа
    if kind == "pow":
        strat_tip = "Трасса моторная — агрессивная атака с шинами Soft/Medium даст максимум темпа."
        recommended_tire = "soft"
    elif kind == "cha":
        strat_tip = "Техничная трасса с высоким износом — лучше Medium или Hard и сбалансированный темп."
        recommended_tire = "med"
    else:
        strat_tip = "Универсальный автодром — Medium даёт лучший баланс скорости и стабильности."
        recommended_tire = "med"

    # Ожидаемый ранг команды
    forecast = ai_predict_race(season)
    human_drivers = [p for p in forecast["top"] if p["team"] == team["name"]]
    headline = (
        f"Прогноз на {track_name}: {team['name']} борется за топ-10 ({human_drivers[0]['win_prob']}% на победу)."
        if human_drivers
        else f"Прогноз на {track_name}: нужно прибавить в темпе, чтобы войти в очковую зону."
    )

    return {
        "track": track_name,
        "kind_label": TRACK_KIND_LABELS[kind],
        "headline": headline,
        "strategy_tip": strat_tip,
        "recommended_tire": recommended_tire,
        "car_rating": average_car_rating(team),
        "weakest_area": weakest_name,
        "recommendations": recommendations[:3],
    }


def ai_research_simulation(season: dict, team: dict, dept_key: str, overrides: dict | None = None) -> dict:
    """Моделирует 500 прогонов исследования ИИ: ожидаемая прибавка, риск и эффект в очках."""
    if dept_key not in DEPARTMENTS:
        return {"error": "Неизвестный отдел"}
    cost = department_cost(team, dept_key, season.get("diff", "mid"), overrides)
    chance = rd_success_chance(team, dept_key, season.get("diff", "mid"), overrides)
    idx = min(len(TRACKS) - 1, int(season.get("round", 0)))
    track_name, kind = TRACKS[idx]

    if dept_key in ("engine", "aero", "chassis"):
        we, wa, wc = TRACK_WEIGHTS[kind]
        w = {"engine": we, "aero": wa, "chassis": wc}[dept_key]
        gain_est = round(2.0 * chance * w * 1.4, 2)
        effect = f"Ожидаемый рост темпа на {track_name}: +{gain_est} балла ({int(chance*100)}% шанс успеха)."
    elif dept_key == "rel":
        drop_pct = round(2.2 * chance / 2.2, 1)
        effect = f"Снижение вероятности схода примерно на ~{drop_pct}% за этап."
    elif dept_key == "market":
        effect = "Гарантированный приток фанатов (+45..95 тыс.) и постоянный рост дохода со спонсоров."
    elif dept_key == "fans":
        effect = "Рост репутации, фан-базы (+20..50 тыс.) и морали пилотов."
    elif dept_key == "factory":
        effect = "Постоянный бонус +6% к успеху R&D и -5% к стоимости улучшений болида."
    elif dept_key == "sim_lab":
        effect = "Усиливает все разработки ИИ и даёт +0.65 к базовому темпу болида."
    elif dept_key == "pit":
        effect = "Пит-стопы быстрее и реже сбои механиков (меньше потерь по -5 баллов)."
    elif dept_key == "academy":
        effect = "Прокачка самого слабого пилота команды (+0.8..1.8 рейтинга) и рост потенциала."
    else:
        effect = "Оба пилота прибавят +0.4..1.3 рейтинга и улучшат форму."

    return {
        "dept": dept_key,
        "name": DEPARTMENTS[dept_key]["name"],
        "cost": cost,
        "success_chance": int(round(chance * 100)),
        "effect": effect,
        "verdict": "Рекомендуется" if chance >= 0.72 and team.get("money", 0) >= cost else "С осторожностью" if team.get("money", 0) >= cost else "Не хватает бюджета",
    }
