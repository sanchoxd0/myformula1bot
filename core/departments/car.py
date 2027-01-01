"""Отдел инженерии болида: мотор, аэродинамика, шасси, надёжность."""
import random

from core.departments.base import DEPARTMENTS, RD_MODES, rd_success_chance

CAR_DEPARTMENTS = ("engine", "aero", "chassis", "rel")


def apply_car_upgrade(
    season: dict,
    team: dict,
    dept_key: str,
    log: list[str],
    overrides: dict | None = None,
    rd_mode: str = "normal",
) -> bool:
    if dept_key not in CAR_DEPARTMENTS:
        return False

    chance = rd_success_chance(team, dept_key, season.get("diff", "mid"), overrides, rd_mode)
    gain_min, gain_max = RD_MODES.get(rd_mode, RD_MODES["normal"])["gain"]
    sim_bonus = 1 if team.get("sim_lab", 1) >= 3 and random.random() < 0.35 else 0
    meta = DEPARTMENTS[dept_key]

    if random.random() < chance:
        gain = random.randint(gain_min, gain_max) + sim_bonus
        old = int(team.get(dept_key, 70))
        team[dept_key] = min(99, old + gain)
        actual = team[dept_key] - old
        if team.get("uid"):
            log.append(f"{meta['icon']} {team['name']}: {meta['name']} +{actual} (теперь {team[dept_key]})")
        team["morale"] = min(100, team.get("morale", 70) + 2)
        return True

    log.append(f"🔧 {team['name']}: провал разработки ({meta['name']})")
    team["morale"] = max(35, team.get("morale", 70) - 2)
    return False
