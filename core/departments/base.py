"""Реестр отделов команды, расчёт стоимости и шанса успешной разработки."""
from config.difficulties import get_difficulty

# Все отделы команды с группировкой и описанием
DEPARTMENTS = {
    "engine": {
        "name": "Мотор",
        "icon": "⚡",
        "category": "car",
        "desc": "Силовая установка: максимальная скорость и разгон на прямых.",
    },
    "aero": {
        "name": "Аэродинамика",
        "icon": "🌬",
        "category": "car",
        "desc": "Прижимная сила в быстрых поворотах и эффективность DRS.",
    },
    "chassis": {
        "name": "Шасси",
        "icon": "🛞",
        "category": "car",
        "desc": "Баланс, работа с шинами и скорость в техничных секторах.",
    },
    "rel": {
        "name": "Надёжность",
        "icon": "🛡",
        "category": "car",
        "desc": "Снижает риск механических сходов и потери темпа.",
    },
    "pit": {
        "name": "Пит-команда",
        "icon": "⏱",
        "category": "ops",
        "desc": "Ускоряет пит-стопы и снижает вероятность ошибок механиков.",
    },
    "factory": {
        "name": "Завод",
        "icon": "🏭",
        "category": "ops",
        "desc": "Повышает шанс успеха R&D и снижает стоимость разработок болида.",
    },
    "sim_lab": {
        "name": "ИИ-лаборатория",
        "icon": "🧠",
        "category": "ops",
        "desc": "Аэротруба и симулятор ИИ: ускоряют исследования и дают бонус к темпу.",
    },
    "market": {
        "name": "Маркетинг",
        "icon": "📣",
        "category": "comm",
        "desc": "Спонсоры и медиа: сильно растит базу фанатов и доход команды.",
    },
    "fans": {
        "name": "Публика / PR",
        "icon": "👥",
        "category": "comm",
        "desc": "Доступное развитие репутации, фан-клубов и морали команды.",
    },
    "train": {
        "name": "Тренировки пилотов",
        "icon": "🏎",
        "category": "drivers",
        "desc": "Симулятор, физическая подготовка и рост рейтинга обоих пилотов.",
    },
    "academy": {
        "name": "Академия",
        "icon": "🎓",
        "category": "drivers",
        "desc": "Долгосрочный рост формы и раскрытие молодых пилотов команды.",
    },
}

DEPT_NAMES = {k: v["name"] for k, v in DEPARTMENTS.items()}
CATEGORY_LABELS = {
    "car": "Инженерия болида",
    "ops": "База и операции",
    "comm": "Коммерция и публика",
    "drivers": "Пилоты и академия",
}

RD_MODES = {
    "safe": {"label": "Осторожно", "cost_mult": 0.9, "chance_delta": 0.14, "gain": (1, 1)},
    "normal": {"label": "Стандарт", "cost_mult": 1.0, "chance_delta": 0.0, "gain": (1, 3)},
    "risky": {"label": "Агрессивно", "cost_mult": 1.2, "chance_delta": -0.14, "gain": (2, 4)},
}


def department_cost(team: dict, dept_key: str, diff_code: str = "mid", overrides: dict | None = None, rd_mode: str = "normal") -> int:
    diff = get_difficulty(diff_code, overrides)
    cost_mult = float(diff.get("cost_mult", 1.0))
    factory_discount = max(0.75, 1.0 - (team.get("factory", 1) - 1) * 0.05)

    if dept_key == "market":
        base = 8 + (team.get("marketing", 1) - 1) * 3
    elif dept_key == "fans":
        base = 4 + (team.get("pr", 1) - 1) * 1.5
    elif dept_key == "factory":
        base = 18 * team.get("factory", 1)
    elif dept_key == "sim_lab":
        base = 16 * team.get("sim_lab", 1)
    elif dept_key == "train":
        base = 10
    elif dept_key == "academy":
        base = 12 + (team.get("academy", 1) - 1) * 4
    else:
        val = int(team.get(dept_key, 70))
        base = (8 + max(0, val - 65) // 2) * factory_discount
        base *= RD_MODES.get(rd_mode, RD_MODES["normal"])["cost_mult"]

    return max(3, int(round(base * cost_mult)))


def rd_success_chance(team: dict, dept_key: str, diff_code: str = "mid", overrides: dict | None = None, rd_mode: str = "normal") -> float:
    if dept_key in ("market", "fans", "factory", "sim_lab", "train", "academy"):
        return 1.0
    base = float((overrides or {}).get("rd_base_success", 0.68))
    diff = get_difficulty(diff_code, overrides)
    factory_bonus = 0.06 * (team.get("factory", 1) - 1)
    sim_bonus = 0.04 * (team.get("sim_lab", 1) - 1)
    mode_delta = RD_MODES.get(rd_mode, RD_MODES["normal"])["chance_delta"]
    high_stat_penalty = max(0, team.get(dept_key, 70) - 88) * 0.012
    chance = base + diff.get("rd_bonus", 0.0) + factory_bonus + sim_bonus + mode_delta - high_stat_penalty
    return round(min(0.97, max(0.30, chance)), 2)


def get_dept_summary(team: dict, diff_code: str = "mid", overrides: dict | None = None) -> list[dict]:
    items = []
    for key, meta in DEPARTMENTS.items():
        if key in ("engine", "aero", "chassis", "rel", "pit"):
            level = int(team.get(key, 70))
        elif key == "factory":
            level = int(team.get("factory", 1))
        elif key == "sim_lab":
            level = int(team.get("sim_lab", 1))
        elif key == "market":
            level = int(team.get("marketing", 1))
        elif key == "fans":
            level = int(team.get("pr", 1))
        elif key == "academy":
            level = int(team.get("academy", 1))
        else:
            level = int(team.get("morale", 70))

        items.append(
            {
                "key": key,
                "name": meta["name"],
                "icon": meta["icon"],
                "category": meta["category"],
                "category_label": CATEGORY_LABELS[meta["category"]],
                "desc": meta["desc"],
                "level": level,
                "cost": department_cost(team, key, diff_code, overrides),
                "chance": int(round(rd_success_chance(team, key, diff_code, overrides) * 100)),
                "pending": any(p == key or (isinstance(p, dict) and p.get("key") == key) for p in team.get("pending", [])),
            }
        )
    return items
