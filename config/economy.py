"""Экономика бота и карьеры: паки, бонусы, ставки, призовые и контракты."""

DEFAULT_ECONOMY_SETTINGS = {
    # Общая экономика карточек и быстрых гонок
    "start_coins": 1000,
    "pack_price": 300,
    "daily_bonus": 500,
    "bet_min": 10,
    "bet_max": 1000,
    "quick_race_prize_scale": 0.5,  # 0.5 -> PRIZES[p] // 2
    # Симуляция и карьера
    "rain_chance": 0.16,
    "safety_car_chance": 0.18,
    "rd_base_success": 0.68,
    "maintenance_mode": 0,  # 0 = выкл, 1 = техработы (кроме админов)
    "ai_auto_develop_enabled": 1,
    # Переопределение бюджетов и роста ИИ по сложностям
    "diff_easy_budget": 150,
    "diff_mid_budget": 100,
    "diff_hard_budget": 70,
    "diff_legend_budget": 50,
    "diff_easy_ai_growth": 0.28,
    "diff_mid_ai_growth": 0.48,
    "diff_hard_ai_growth": 0.72,
    "diff_legend_ai_growth": 0.92,
    # Параметры призовых и доходов карьеры
    "career_prize_per_point": 0.35,
    "career_base_income": 3.5,
    "career_fan_divisor": 140.0,
    "career_salary_factor": 0.05,
}

# Человекочитаемые подписи и типы для админ-панели
SETTING_META = {
    "start_coins": ("Стартовые монеты", "int", 0, 1000000),
    "pack_price": ("Цена пака карт", "int", 10, 100000),
    "daily_bonus": ("Ежедневный бонус", "int", 0, 100000),
    "bet_min": ("Мин. ставка", "int", 1, 100000),
    "bet_max": ("Макс. ставка", "int", 10, 1000000),
    "quick_race_prize_scale": ("Множитель приза гонки", "float", 0.1, 10.0),
    "rain_chance": ("Шанс дождя (0..1)", "float", 0.0, 1.0),
    "safety_car_chance": ("Шанс Safety Car (0..1)", "float", 0.0, 1.0),
    "rd_base_success": ("Базовый шанс R&D (0..1)", "float", 0.1, 1.0),
    "maintenance_mode": ("Техработы (0/1)", "int", 0, 1),
    "ai_auto_develop_enabled": ("Развитие ИИ (0/1)", "int", 0, 1),
    "diff_easy_budget": ("Бюджет: Лёгкая", "int", 10, 2000),
    "diff_mid_budget": ("Бюджет: Средняя", "int", 10, 2000),
    "diff_hard_budget": ("Бюджет: Тяжёлая", "int", 10, 2000),
    "diff_legend_budget": ("Бюджет: Легенда", "int", 10, 2000),
    "diff_easy_ai_growth": ("Темп ИИ: Лёгкая", "float", 0.0, 2.0),
    "diff_mid_ai_growth": ("Темп ИИ: Средняя", "float", 0.0, 2.0),
    "diff_hard_ai_growth": ("Темп ИИ: Тяжёлая", "float", 0.0, 2.0),
    "diff_legend_ai_growth": ("Темп ИИ: Легенда", "float", 0.0, 2.0),
    "career_prize_per_point": ("Призовые за очко (млн)", "float", 0.0, 5.0),
    "career_base_income": ("Базовый доход этапа (млн)", "float", 0.0, 50.0),
    "career_fan_divisor": ("Делитель дохода с фанатов", "float", 10.0, 1000.0),
    "career_salary_factor": ("Коэфф. зарплаты пилотов", "float", 0.0, 1.0),
}

QUICK_RACE_PRIZES = [300, 200, 150, 100, 80, 60, 50, 40, 30, 20]

# Веса выпадения карточек по рейтингу пилота
CARD_WEIGHTS = {
    "legend": (86, 3, "🟨 легенда"),
    "epic": (79, 10, "🟪 эпик"),
    "rare": (72, 30, "🟦 редкая"),
    "common": (0, 57, "⬜ обычная"),
}
