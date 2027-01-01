"""Коммерческий отдел: маркетинг, спонсоры, публика, выплаты по силе команды и квесты."""
import random

from config.difficulties import get_difficulty
from core.income import evaluate_sponsor_and_quests

COMMERCIAL_DEPARTMENTS = ("market", "fans")


def apply_commercial_upgrade(team: dict, dept_key: str, log: list[str]) -> bool:
    if dept_key == "market":
        team["marketing"] = min(8, int(team.get("marketing", 1)) + 1)
        fan_gain = random.randint(45, 95) + team["marketing"] * 8
        sponsor_bonus = random.randint(2, 5)
        team["fans"] = int(team.get("fans", 500)) + fan_gain
        team["money"] = round(float(team.get("money", 0)) + sponsor_bonus, 1)
        team["morale"] = min(100, team.get("morale", 70) + 3)
        if team.get("uid"):
            log.append(f"📣 {team['name']}: Маркетинг +{fan_gain}к фанатов, бонус +{sponsor_bonus} млн")
        return True

    if dept_key == "fans":
        team["pr"] = min(10, int(team.get("pr", 1)) + 1)
        fan_gain = random.randint(20, 50)
        team["fans"] = int(team.get("fans", 500)) + fan_gain
        team["morale"] = min(100, team.get("morale", 70) + 4)
        if team.get("uid"):
            log.append(f"👥 {team['name']}: Публика/PR +{fan_gain}к фанатов, мораль команды ↑")
        return True

    return False


def calculate_round_finances(
    team: dict,
    season: dict,
    points_earned: int,
    overrides: dict | None = None,
    team_results: list[dict] | None = None,
    had_upgrade: bool = False,
) -> dict:
    overrides = overrides or {}
    diff = get_difficulty(season.get("diff", "mid"), overrides)
    income_mult = float(diff.get("income_mult", 1.0))

    prize_per_point = float(overrides.get("career_prize_per_point", 0.35))
    fan_divisor = max(10.0, float(overrides.get("career_fan_divisor", 140.0)))
    salary_factor = float(overrides.get("career_salary_factor", 0.05))

    prize = points_earned * prize_per_point
    fan_income = (team.get("fans", 500) / fan_divisor + team.get("marketing", 1) * 0.6) * income_mult

    # Спонсор, задания уик-энда и выплата за силу команды
    inc = evaluate_sponsor_and_quests(team, team_results or [], points_earned, had_upgrade)
    sponsor_total = inc["sponsor_total"] * income_mult
    strength_payout = inc["strength_payout"] * income_mult
    quest_reward = inc["quest_reward"] * income_mult

    salary = sum(max(0.0, season["rating"][d] - 60.0) for d in team["drivers"]) * salary_factor
    net = round(prize + fan_income + sponsor_total + strength_payout + quest_reward - salary, 2)
    team["money"] = round(max(0.0, float(team.get("money", 0)) + net), 2)
    return {
        "prize": round(prize, 2),
        "fan_income": round(fan_income, 2),
        "sponsor_name": inc["sponsor_name"],
        "sponsor_total": round(sponsor_total, 2),
        "sponsor_goal_met": inc["sponsor_goal_met"],
        "strength_payout": round(strength_payout, 2),
        "quest_reward": round(quest_reward, 2),
        "quests_completed": inc["quests_completed"],
        "salary": round(salary, 2),
        "net": net,
    }
