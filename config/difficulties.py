"""Настройки сложности карьеры: стартовый бюджет, темп развития ИИ, риск и доходы."""

DIFFICULTIES = {
    "easy": {
        "label": "Лёгкая",
        "budget": 150,
        "ai_growth": 0.28,
        "cost_mult": 0.90,
        "income_mult": 1.20,
        "rd_bonus": 0.08,
        "description": "Щедрый бюджет, спокойный ИИ, выше шанс успеха разработок.",
    },
    "mid": {
        "label": "Средняя",
        "budget": 100,
        "ai_growth": 0.48,
        "cost_mult": 1.00,
        "income_mult": 1.00,
        "rd_bonus": 0.00,
        "description": "Сбалансированная карьера с конкурентным ИИ.",
    },
    "hard": {
        "label": "Тяжёлая",
        "budget": 70,
        "ai_growth": 0.72,
        "cost_mult": 1.15,
        "income_mult": 0.85,
        "rd_bonus": -0.05,
        "description": "Жёсткий бюджет и агрессивные соперники под управлением ИИ.",
    },
    "legend": {
        "label": "Легенда",
        "budget": 50,
        "ai_growth": 0.92,
        "cost_mult": 1.25,
        "income_mult": 0.75,
        "rd_bonus": -0.08,
        "description": "Испытание для настоящих руководителей команд Ф1.",
    },
}


def get_difficulty(code: str, overrides: dict | None = None) -> dict:
    base = dict(DIFFICULTIES.get(code, DIFFICULTIES["mid"]))
    if overrides:
        budget_key = f"diff_{code}_budget"
        ai_key = f"diff_{code}_ai_growth"
        if budget_key in overrides:
            base["budget"] = float(overrides[budget_key])
        if ai_key in overrides:
            base["ai_growth"] = float(overrides[ai_key])
    return base
