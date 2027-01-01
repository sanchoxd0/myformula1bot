"""Источники дохода команды: спонсорские контракты, задания уик-энда, бонусы по силе команды."""
import random

# 3 уровня спонсорских контрактов — игрок сам выбирает риск/награду
SPONSORS = {
    "safe": {
        "name": "Apex Safe Media",
        "desc": "Стабильная выплата каждый этап, если хотя бы один болид финиширует.",
        "base": 4.0,
        "goal_type": "finish_one",
        "goal_label": "1 финиш без схода",
        "bonus": 3.0,
    },
    "balanced": {
        "name": "VoltTech Global",
        "desc": "Средний оклад + хороший бонус за попадание в очковую зону (Топ-10).",
        "base": 3.0,
        "goal_type": "top10",
        "goal_label": "Финиш в Топ-10",
        "bonus": 7.0,
    },
    "premium": {
        "name": "Crown Luxury Partner",
        "desc": "Риск для топов: малая база, но огромный бонус за подиум (Топ-3).",
        "base": 2.0,
        "goal_type": "podium",
        "goal_label": "Финиш на подиуме (Топ-3)",
        "bonus": 15.0,
    },
}

# Шаблоны заданий (квестов) на гоночный уик-энд
QUEST_POOL = [
    {"id": "points_8", "label": "Набрать 8+ очков за этап", "reward": 6.0},
    {"id": "points_15", "label": "Набрать 15+ очков за этап", "reward": 11.0},
    {"id": "both_finish", "label": "Оба пилота доехали до финиша", "reward": 5.0},
    {"id": "top10", "label": "Попасть хотя бы одним пилотом в Топ-10", "reward": 5.5},
    {"id": "top5", "label": "Попасть хотя бы одним пилотом в Топ-5", "reward": 9.0},
    {"id": "podium", "label": "Занять место на подиуме (Топ-3)", "reward": 14.0},
    {"id": "upgrade_any", "label": "Запустить улучшение любого отдела", "reward": 4.5},
]


def ensure_team_income_state(team: dict) -> None:
    if team.get("sponsor") not in SPONSORS:
        team["sponsor"] = "balanced"
    if not team.get("quests"):
        team["quests"] = generate_weekend_quests()


def generate_weekend_quests(count: int = 2) -> list[dict]:
    chosen = random.sample(QUEST_POOL, k=min(count, len(QUEST_POOL)))
    return [dict(q, done=False) for q in chosen]


def set_team_sponsor(team: dict, sponsor_key: str) -> tuple[bool, str]:
    if sponsor_key not in SPONSORS:
        return False, "Неизвестный спонсор."
    team["sponsor"] = sponsor_key
    meta = SPONSORS[sponsor_key]
    return True, f"Контракт подписан: {meta['name']} (база {meta['base']}м, бонус +{meta['bonus']}м за «{meta['goal_label']}»)."


def check_team_strength_payout(team: dict) -> float:
    """Коммерческая выплата, зависящая от силы команды (чем сильнее болид, тем дороже эфирное время и бренд)."""
    car_avg = team["engine"] * 0.30 + team["aero"] * 0.30 + team["chassis"] * 0.25 + team["rel"] * 0.15
    # От ~2.0 млн у слабой команды до ~8.5 млн у топ-команды
    return round(max(1.5, (car_avg - 62.0) * 0.28), 2)


def evaluate_sponsor_and_quests(
    team: dict,
    team_results: list[dict],
    points_earned: int,
    had_upgrade: bool,
) -> dict:
    """Проверяет выполнение цели спонсора и заданий уик-энда."""
    ensure_team_income_state(team)
    sp = SPONSORS[team["sponsor"]]

    finished = [r for r in team_results if not r["out"]]
    best_pos = min((r["pos"] for r in finished), default=99)
    both_finished = len(finished) >= len(team_results) and len(team_results) > 0

    goal_met = False
    if sp["goal_type"] == "finish_one":
        goal_met = len(finished) >= 1
    elif sp["goal_type"] == "top10":
        goal_met = best_pos <= 10
    elif sp["goal_type"] == "podium":
        goal_met = best_pos <= 3

    sponsor_total = round(sp["base"] + (sp["bonus"] if goal_met else 0.0), 2)

    quests_completed = []
    quest_reward = 0.0
    for q in team.get("quests", []):
        qid = q["id"]
        ok = False
        if qid == "points_8":
            ok = points_earned >= 8
        elif qid == "points_15":
            ok = points_earned >= 15
        elif qid == "both_finish":
            ok = both_finished
        elif qid == "top10":
            ok = best_pos <= 10
        elif qid == "top5":
            ok = best_pos <= 5
        elif qid == "podium":
            ok = best_pos <= 3
        elif qid == "upgrade_any":
            ok = had_upgrade
        if ok:
            q["done"] = True
            quest_reward += float(q["reward"])
            quests_completed.append(f"{q['label']} (+{q['reward']}м)")

    # Обновляем задания на следующий этап
    team["quests"] = generate_weekend_quests()

    return {
        "sponsor_name": sp["name"],
        "sponsor_base": sp["base"],
        "sponsor_bonus": sp["bonus"] if goal_met else 0.0,
        "sponsor_goal_met": goal_met,
        "sponsor_total": sponsor_total,
        "quest_reward": round(quest_reward, 2),
        "quests_completed": quests_completed,
        "strength_payout": check_team_strength_payout(team),
    }


def format_income_view(team: dict) -> str:
    ensure_team_income_state(team)
    sp = SPONSORS[team["sponsor"]]
    strength_pay = check_team_strength_payout(team)
    fan_pay = round(team.get("fans", 500) / 140.0 + team.get("marketing", 1) * 0.6, 2)
    lines = [
        f"💰 <b>Финансы и источники дохода — {team['name']}</b>",
        f"Баланс: <b>{team['money']:.1f} млн</b>",
        "",
        f"🤝 <b>Активный спонсор:</b> {sp['name']}",
        f"• База за этап: <b>+{sp['base']} млн</b>",
        f"• Цель: {sp['goal_label']} → <b>+{sp['bonus']} млн</b>",
        "",
        f"🏟 <b>Выплата за силу болида:</b> ~<b>+{strength_pay} млн</b> / этап",
        f"📣 <b>Мерч и фанаты ({team['fans']}к):</b> ~<b>+{fan_pay} млн</b> / этап",
        "",
        "🎯 <b>Задания на ближайший этап:</b>",
    ]
    for q in team["quests"]:
        lines.append(f"• {q['label']} — <b>+{q['reward']} млн</b>")
    return "\n".join(lines)
