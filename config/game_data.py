"""Базовые игровые данные 2026: 24 пилота (оригинальные имена + навыки), 11 команд, трассы и режимы гонки."""

# Официальная стартовая решётка F1 2026: ровно 22 боевых пилота (11 команд × 2)
DRIVERS = [
    {"number": 12, "name": "Kimi Antonelli", "country": "ITA", "team": "Mercedes", "rating": 91, "pace": 92, "racecraft": 89, "wet": 90, "consistency": 88},
    {"number": 3, "name": "Max Verstappen", "country": "NED", "team": "Red Bull", "rating": 94, "pace": 95, "racecraft": 94, "wet": 96, "consistency": 93},
    {"number": 63, "name": "George Russell", "country": "GBR", "team": "Mercedes", "rating": 90, "pace": 91, "racecraft": 88, "wet": 89, "consistency": 90},
    {"number": 1, "name": "Lando Norris", "country": "GBR", "team": "McLaren", "rating": 92, "pace": 93, "racecraft": 90, "wet": 90, "consistency": 91},
    {"number": 44, "name": "Lewis Hamilton", "country": "GBR", "team": "Ferrari", "rating": 91, "pace": 90, "racecraft": 93, "wet": 94, "consistency": 91},
    {"number": 16, "name": "Charles Leclerc", "country": "MON", "team": "Ferrari", "rating": 91, "pace": 93, "racecraft": 90, "wet": 89, "consistency": 89},
    {"number": 81, "name": "Oscar Piastri", "country": "AUS", "team": "McLaren", "rating": 89, "pace": 89, "racecraft": 88, "wet": 86, "consistency": 92},
    {"number": 6, "name": "Isack Hadjar", "country": "FRA", "team": "Red Bull", "rating": 84, "pace": 85, "racecraft": 83, "wet": 82, "consistency": 81},
    {"number": 30, "name": "Liam Lawson", "country": "NZL", "team": "Racing Bulls", "rating": 81, "pace": 81, "racecraft": 82, "wet": 80, "consistency": 80},
    {"number": 10, "name": "Pierre Gasly", "country": "FRA", "team": "Alpine", "rating": 84, "pace": 84, "racecraft": 83, "wet": 85, "consistency": 83},
    {"number": 41, "name": "Arvid Lindblad", "country": "GBR", "team": "Racing Bulls", "rating": 78, "pace": 80, "racecraft": 77, "wet": 76, "consistency": 76},
    {"number": 43, "name": "Franco Colapinto", "country": "ARG", "team": "Alpine", "rating": 79, "pace": 80, "racecraft": 79, "wet": 77, "consistency": 76},
    {"number": 87, "name": "Oliver Bearman", "country": "GBR", "team": "Haas", "rating": 80, "pace": 81, "racecraft": 79, "wet": 78, "consistency": 79},
    {"number": 5, "name": "Gabriel Bortoleto", "country": "BRA", "team": "Audi", "rating": 78, "pace": 79, "racecraft": 77, "wet": 76, "consistency": 79},
    {"number": 27, "name": "Nico Hülkenberg", "country": "GER", "team": "Audi", "rating": 82, "pace": 83, "racecraft": 81, "wet": 83, "consistency": 82},
    {"number": 55, "name": "Carlos Sainz", "country": "ESP", "team": "Williams", "rating": 86, "pace": 86, "racecraft": 85, "wet": 84, "consistency": 88},
    {"number": 31, "name": "Esteban Ocon", "country": "FRA", "team": "Haas", "rating": 81, "pace": 80, "racecraft": 82, "wet": 83, "consistency": 80},
    {"number": 14, "name": "Fernando Alonso", "country": "ESP", "team": "Aston Martin", "rating": 87, "pace": 85, "racecraft": 92, "wet": 91, "consistency": 90},
    {"number": 23, "name": "Alexander Albon", "country": "THA", "team": "Williams", "rating": 83, "pace": 83, "racecraft": 82, "wet": 82, "consistency": 84},
    {"number": 18, "name": "Lance Stroll", "country": "CAN", "team": "Aston Martin", "rating": 77, "pace": 77, "racecraft": 76, "wet": 81, "consistency": 73},
    {"number": 77, "name": "Valtteri Bottas", "country": "FIN", "team": "Cadillac", "rating": 80, "pace": 81, "racecraft": 78, "wet": 79, "consistency": 83},
    {"number": 11, "name": "Sergio Pérez", "country": "MEX", "team": "Cadillac", "rating": 80, "pace": 79, "racecraft": 83, "wet": 81, "consistency": 78},
]

# 11 оригинальных команд 2026 с реальными директорами
TEAMS = [
    {"name": "Mercedes", "principal": "Toto Wolff", "engine_badge": "Mercedes", "country": "GER", "engine": 93, "aero": 92, "chassis": 93, "rel": 92, "color": "#00d2be", "card_bg": "#e4f2f2"},
    {"name": "Ferrari", "principal": "Frédéric Vasseur", "engine_badge": "Ferrari", "country": "ITA", "engine": 91, "aero": 91, "chassis": 92, "rel": 89, "color": "#e10600", "card_bg": "#f7e3e3"},
    {"name": "Red Bull", "principal": "Laurent Mekies", "engine_badge": "Ford", "country": "AUT", "engine": 89, "aero": 90, "chassis": 91, "rel": 88, "color": "#3671c6", "card_bg": "#e2e9f7"},
    {"name": "McLaren", "principal": "Andrea Stella", "engine_badge": "Mercedes", "country": "GBR", "engine": 91, "aero": 92, "chassis": 90, "rel": 90, "color": "#ff8000", "card_bg": "#faecdf"},
    {"name": "Racing Bulls", "principal": "Alan Permane", "engine_badge": "Ford", "country": "ITA", "engine": 82, "aero": 80, "chassis": 81, "rel": 80, "color": "#6692ff", "card_bg": "#e5ebfa"},
    {"name": "Alpine", "principal": "Steve Nielsen", "engine_badge": "Mercedes", "country": "FRA", "engine": 83, "aero": 81, "chassis": 80, "rel": 80, "color": "#ff87bc", "card_bg": "#f5e6f2"},
    {"name": "Haas", "principal": "Ayao Komatsu", "engine_badge": "Ferrari", "country": "USA", "engine": 79, "aero": 77, "chassis": 78, "rel": 77, "color": "#525866", "card_bg": "#ebedf0"},
    {"name": "Audi", "principal": "Mattia Binotto", "engine_badge": "Audi", "country": "GER", "engine": 78, "aero": 77, "chassis": 76, "rel": 75, "color": "#dc2626", "card_bg": "#f3e8e8"},
    {"name": "Williams", "principal": "James Vowles", "engine_badge": "Mercedes", "country": "GBR", "engine": 82, "aero": 79, "chassis": 79, "rel": 81, "color": "#2563eb", "card_bg": "#e3eefa"},
    {"name": "Aston Martin", "principal": "Adrian Newey", "engine_badge": "Honda", "country": "GBR", "engine": 77, "aero": 76, "chassis": 76, "rel": 76, "color": "#059669", "card_bg": "#e1f1eb"},
    {"name": "Cadillac", "principal": "Marcin Budkowski", "engine_badge": "Ferrari", "country": "USA", "engine": 72, "aero": 71, "chassis": 72, "rel": 72, "color": "#64748b", "card_bg": "#e9edf2"},
]

TRACK_NAMES = [
    "Мельбурн", "Шанхай", "Судзука", "Сахир", "Джидда", "Майами",
    "Монреаль", "Монако", "Барселона", "Шпильберг", "Сильверстоун", "Спа",
    "Будапешт", "Зандворт", "Монца", "Мадрид", "Баку", "Сингапур",
    "Остин", "Мехико", "Сан-Паулу", "Лас-Вегас", "Лусаил", "Абу-Даби",
]

TRACK_DATES = [
    "8 Mar", "15 Mar", "29 Mar", "12 Apr", "19 Apr", "3 May",
    "24 May", "7 Jun", "14 Jun", "28 Jun", "5 Jul", "19 Jul",
    "26 Jul", "23 Aug", "6 Sep", "13 Sep", "26 Sep", "4 Oct",
    "11 Oct", "25 Oct", "1 Nov", "21 Nov", "29 Nov", "6 Dec",
]

# Полное реальное количество кругов на каждой из 24 трасс
TRACK_LAPS = [
    58, 56, 53, 57, 50, 57,
    70, 78, 66, 71, 52, 44,
    70, 72, 53, 57, 51, 62,
    56, 71, 71, 50, 57, 58,
]

# Соответствие старых вымышленных названий команд реальным названиям 2026 (для автомиграции f1.db)
LEGACY_TEAM_MAP = {
    "Scuderia Rosso Corsa": "Ferrari",
    "Argentum Petrolux Racing Team": "Mercedes",
    "Raging Ox Racing": "Red Bull",
    "MacAllister Racing": "McLaren",
    "Ashgrove Helio Racing": "Aston Martin",
    "Alpenrose Racing": "Alpine",
    "Wexford Racing": "Williams",
    "Anvil Racing USA": "Haas",
    "Ox Cadet Racing": "Racing Bulls",
    "Nordlicht Racing": "Audi",
    "Cadence Motor Racing": "Cadillac",
}

TRACK_KINDS = [
    "bal", "bal", "aero", "pow", "pow", "bal",
    "pow", "cha", "aero", "pow", "aero", "pow",
    "cha", "aero", "pow", "bal", "pow", "cha",
    "bal", "aero", "bal", "pow", "aero", "bal",
]

TRACKS = list(zip(TRACK_NAMES, TRACK_KINDS))

TRACK_KIND_LABELS = {
    "pow": "Моторная",
    "aero": "Аэродинамическая",
    "cha": "Техничная (шасси)",
    "bal": "Сбалансированная",
}

TRACK_WEIGHTS = {
    "pow": (0.50, 0.25, 0.25),
    "aero": (0.25, 0.50, 0.25),
    "cha": (0.15, 0.40, 0.45),
    "bal": (0.34, 0.36, 0.30),
}

CHAMPIONSHIP_POINTS = [25, 18, 15, 12, 10, 8, 6, 4, 2, 1]

STYLES = {
    "atk": ("Атака", 4.0, 0.14),
    "mid": ("Баланс", 1.5, 0.07),
    "safe": ("Осторожно", 0.0, 0.03),
}

TIRES = {
    "soft": {"label": "Soft (Мягкие)", "pace": 2.4, "wear_penalty": 0.9, "risk": 0.025},
    "med": {"label": "Medium (Средние)", "pace": 1.0, "wear_penalty": 0.3, "risk": 0.010},
    "hard": {"label": "Hard (Жёсткие)", "pace": 0.0, "wear_penalty": 0.0, "risk": 0.004},
}

# Режимы прохода гонки (по запросу пользователя)
RACE_PACES = {
    "fast": {
        "label": "⚡ Быстрый (5 сек)",
        "short": "Быстрый",
        "desc": "Короткая сводка и итоги через 5 секунд.",
        "total_seconds": 5,
        "interval_seconds": 5.0,
        "steps": 1,
    },
    "standard": {
        "label": "⏱ Стандарт (20 сек)",
        "short": "Стандарт",
        "desc": "4 ключевых обновления по ходу гонки (каждые 5 сек).",
        "total_seconds": 20,
        "interval_seconds": 5.0,
        "steps": 4,
    },
    "full": {
        "label": "🏁 Полный (полная дистанция / 2 сек)",
        "short": "Полный",
        "desc": "Трансляция полной дистанции кругов трассы с обновлениями каждые 2 секунды.",
        "total_seconds": 28,
        "interval_seconds": 2.0,
        "steps": 14,
    },
}
