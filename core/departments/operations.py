"""Отдел базы и операций: пит-команда, завод, ИИ-лаборатория/симулятор."""
import random

OPS_DEPARTMENTS = ("pit", "factory", "sim_lab")


def apply_ops_upgrade(season: dict, team: dict, dept_key: str, log: list[str]) -> bool:
    if dept_key == "pit":
        gain = random.randint(2, 4)
        team["pit"] = min(99, int(team.get("pit", 70)) + gain)
        if team.get("uid"):
            log.append(f"⏱ {team['name']}: Пит-команда +{gain} (теперь {team['pit']})")
        return True

    if dept_key == "factory":
        team["factory"] = min(6, int(team.get("factory", 1)) + 1)
        log.append(f"🏭 {team['name']}: Завод модернизирован до ур. {team['factory']}")
        return True

    if dept_key == "sim_lab":
        team["sim_lab"] = min(5, int(team.get("sim_lab", 1)) + 1)
        log.append(f"🧠 {team['name']}: ИИ-лаборатория улучшена до ур. {team['sim_lab']}")
        return True

    return False
