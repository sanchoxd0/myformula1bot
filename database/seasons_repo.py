"""Репозиторий сезонов карьеры (общие сезоны чатов и соло-карьера против ИИ)."""
import json
import time
from typing import Optional

from config.game_data import DRIVERS, LEGACY_TEAM_MAP, TEAMS
from database.db import _lock, get_db

_TEAM_META = {t["name"]: t for t in TEAMS}


def _migrate_season_data(data: dict) -> dict:
    """Автомиграция старых сезонов: настоящие названия команд и 24 пилота."""
    dp = list(data.get("dp", []))
    while len(dp) < len(DRIVERS):
        dp.append(0)
    data["dp"] = dp[: len(DRIVERS)]

    rating = list(data.get("rating", []))
    for idx in range(len(rating), len(DRIVERS)):
        rating.append(float(DRIVERS[idx]["rating"]))
    data["rating"] = rating[: len(DRIVERS)]

    assigned = set()
    for t in data.get("teams", []):
        real_name = LEGACY_TEAM_MAP.get(t.get("name", ""), t.get("name", ""))
        t["name"] = real_name
        if real_name in _TEAM_META:
            t["color"] = _TEAM_META[real_name]["color"]
        # Оставляем только валидные индексы из актуальных 22 боевых пилотов
        t["drivers"] = [d for d in t.get("drivers", []) if 0 <= int(d) < len(DRIVERS)]
        assigned.update(t["drivers"])

    # Если у команды не хватает пилотов — прикрепляем её настоящих пилотов 2026
    for d_idx, drv in enumerate(DRIVERS):
        if d_idx not in assigned:
            target = next((t for t in data.get("teams", []) if t["name"] == drv["team"]), None)
            if target:
                target.setdefault("drivers", []).append(d_idx)
                assigned.add(d_idx)
    return data


def load_season(season_key: int) -> Optional[dict]:
    db = get_db()
    row = db.execute("SELECT data FROM seasons WHERE chat=?", (int(season_key),)).fetchone()
    if not row:
        return None
    return _migrate_season_data(json.loads(row["data"]))


def save_season(season_key: int, data: dict, mode: str = "chat") -> None:
    db = get_db()
    payload = json.dumps(data, ensure_ascii=False)
    with _lock:
        db.execute(
            "INSERT INTO seasons(chat, data, mode, updated_at) VALUES(?,?,?,?) "
            "ON CONFLICT(chat) DO UPDATE SET data=excluded.data, mode=excluded.mode, updated_at=excluded.updated_at",
            (int(season_key), payload, mode, int(time.time())),
        )
        db.commit()


def delete_season(season_key: int) -> bool:
    db = get_db()
    with _lock:
        rc = db.execute("DELETE FROM seasons WHERE chat=?", (int(season_key),)).rowcount
        db.commit()
    return bool(rc)


def list_seasons(limit: int = 50) -> list[dict]:
    db = get_db()
    rows = db.execute(
        "SELECT chat, mode, updated_at, data FROM seasons ORDER BY updated_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    result = []
    for row in rows:
        data = json.loads(row["data"])
        human_teams = [t for t in data.get("teams", []) if t.get("uid")]
        result.append(
            {
                "chat": int(row["chat"]),
                "mode": row["mode"] or ("solo" if data.get("solo") else "chat"),
                "updated_at": int(row["updated_at"] or 0),
                "round": int(data.get("round", 0)),
                "total_rounds": int(data.get("total_rounds", 24)),
                "diff": data.get("diff", "mid"),
                "owner": data.get("owner"),
                "players": len(human_teams),
                "bosses": [f"{t['boss']} ({t['name']})" for t in human_teams],
            }
        )
    return result


def count_seasons() -> int:
    db = get_db()
    return int(db.execute("SELECT COUNT(*) FROM seasons").fetchone()[0])
