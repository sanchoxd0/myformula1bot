"""Модуль конфигурации."""
from config.settings import CONFIG, AppConfig
from config.game_data import DRIVERS, TEAMS, TRACKS, TRACK_WEIGHTS, CHAMPIONSHIP_POINTS, STYLES, TIRES
from config.difficulties import DIFFICULTIES, get_difficulty
from config.economy import DEFAULT_ECONOMY_SETTINGS, SETTING_META, QUICK_RACE_PRIZES

__all__ = [
    "CONFIG",
    "AppConfig",
    "DRIVERS",
    "TEAMS",
    "TRACKS",
    "TRACK_WEIGHTS",
    "CHAMPIONSHIP_POINTS",
    "STYLES",
    "TIRES",
    "DIFFICULTIES",
    "get_difficulty",
    "DEFAULT_ECONOMY_SETTINGS",
    "SETTING_META",
    "QUICK_RACE_PRIZES",
]
