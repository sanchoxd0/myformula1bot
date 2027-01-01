"""Репозиторий динамических настроек (админ-панель)."""
from typing import Any

from config.economy import DEFAULT_ECONOMY_SETTINGS, SETTING_META
from database.db import _lock, get_db


def get_all_settings() -> dict[str, Any]:
    db = get_db()
    data = dict(DEFAULT_ECONOMY_SETTINGS)
    rows = db.execute("SELECT key, value FROM settings").fetchall()
    for row in rows:
        key, raw = row["key"], row["value"]
        if key not in SETTING_META:
            data[key] = raw
            continue
        _, kind, _, _ = SETTING_META[key]
        try:
            data[key] = int(float(raw)) if kind == "int" else float(raw)
        except ValueError:
            pass
    return data


def get_setting(key: str, default: Any = None) -> Any:
    all_cfg = get_all_settings()
    return all_cfg.get(key, default)


def set_setting(key: str, value: Any) -> Any:
    if key in SETTING_META:
        _, kind, low, high = SETTING_META[key]
        parsed = int(float(value)) if kind == "int" else float(value)
        if parsed < low or parsed > high:
            raise ValueError(f"Значение для {key} должно быть в диапазоне [{low}, {high}]")
        store = str(parsed)
    else:
        parsed = value
        store = str(value)

    db = get_db()
    with _lock:
        db.execute(
            "INSERT INTO settings(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, store),
        )
        db.commit()
    return parsed


def reset_settings() -> dict[str, Any]:
    db = get_db()
    with _lock:
        db.execute("DELETE FROM settings")
        db.commit()
    return get_all_settings()


def get_driver_overrides() -> dict[int, int]:
    """Необязательные переопределения базового рейтинга пилотов админом."""
    db = get_db()
    rows = db.execute("SELECT key, value FROM settings WHERE key LIKE 'driver_rating_%'").fetchall()
    out: dict[int, int] = {}
    for row in rows:
        try:
            idx = int(row["key"].replace("driver_rating_", ""))
            out[idx] = int(float(row["value"]))
        except ValueError:
            continue
    return out


def set_driver_override(driver_id: int, rating: int) -> None:
    rating = max(40, min(99, int(rating)))
    set_setting(f"driver_rating_{driver_id}", rating)
