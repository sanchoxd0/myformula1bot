"""Репозиторий пользователей, баланса, карточек и таблицы лидеров."""
import random
import time
from typing import Optional

from config.game_data import DRIVERS
from database.db import _lock, get_db
from database.settings_repo import get_driver_overrides, get_setting


def ensure_user(user_id: int, full_name: str, username: str = "") -> dict:
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    if not row:
        starter_pool = [i for i, d in enumerate(DRIVERS) if d["rating"] < 79] or list(range(len(DRIVERS)))
        starter_driver = random.choice(starter_pool)
        start_coins = int(get_setting("start_coins", 1000))
        with _lock:
            db.execute(
                "INSERT OR IGNORE INTO users(id, name, username, coins, daily, points, active, created_at) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (user_id, full_name or f"Player {user_id}", username or "", start_coins, 0, 0, starter_driver, int(time.time())),
            )
            db.execute(
                "INSERT INTO cards(user, driver, count) VALUES(?,?,1) "
                "ON CONFLICT(user, driver) DO UPDATE SET count = count + 1",
                (user_id, starter_driver),
            )
            db.commit()
    else:
        if (full_name and row["name"] != full_name) or (username and row["username"] != username):
            with _lock:
                db.execute("UPDATE users SET name=?, username=? WHERE id=?", (full_name or row["name"], username or row["username"], user_id))
                db.commit()
    return dict(db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone())


def get_user(user_id: int) -> Optional[dict]:
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    return dict(row) if row else None


def is_banned(user_id: int) -> bool:
    u = get_user(user_id)
    return bool(u and u.get("banned"))


def set_banned(user_id: int, banned: bool) -> bool:
    db = get_db()
    with _lock:
        rc = db.execute("UPDATE users SET banned=? WHERE id=?", (1 if banned else 0, user_id)).rowcount
        db.commit()
    return bool(rc)


def pay_coins(user_id: int, amount: int) -> bool:
    if amount <= 0:
        return True
    db = get_db()
    with _lock:
        ok = db.execute(
            "UPDATE users SET coins = coins - ? WHERE id=? AND coins >= ?",
            (int(amount), user_id, int(amount)),
        ).rowcount
        db.commit()
    return bool(ok)


def add_coins(user_id: int, amount: int) -> None:
    db = get_db()
    with _lock:
        db.execute("UPDATE users SET coins = MAX(0, coins + ?) WHERE id=?", (int(amount), user_id))
        db.commit()


def set_coins(user_id: int, amount: int) -> bool:
    db = get_db()
    with _lock:
        rc = db.execute("UPDATE users SET coins=? WHERE id=?", (max(0, int(amount)), user_id)).rowcount
        db.commit()
    return bool(rc)


def add_race_reward(user_id: int, coins: int, points: int, won: bool = False) -> None:
    db = get_db()
    with _lock:
        db.execute(
            "UPDATE users SET coins = coins + ?, points = points + ?, races = races + 1, wins = wins + ? WHERE id=?",
            (int(coins), int(points), 1 if won else 0, user_id),
        )
        db.commit()


def claim_daily(user_id: int, bonus: int) -> tuple[bool, int]:
    now = int(time.time())
    db = get_db()
    with _lock:
        ok = db.execute(
            "UPDATE users SET coins = coins + ?, daily = ? WHERE id=? AND daily <= ?",
            (int(bonus), now, user_id, now - 86400),
        ).rowcount
        db.commit()
    if ok:
        return True, 0
    row = db.execute("SELECT daily FROM users WHERE id=?", (user_id,)).fetchone()
    remaining = max(0, (row["daily"] + 86400) - now) if row else 0
    return False, remaining


def add_card(user_id: int, driver_id: int) -> int:
    db = get_db()
    with _lock:
        db.execute(
            "INSERT INTO cards(user, driver, count) VALUES(?,?,1) "
            "ON CONFLICT(user, driver) DO UPDATE SET count = count + 1",
            (user_id, int(driver_id)),
        )
        db.commit()
    row = db.execute("SELECT count FROM cards WHERE user=? AND driver=?", (user_id, int(driver_id))).fetchone()
    return int(row["count"]) if row else 1


def get_cards(user_id: int) -> list[dict]:
    db = get_db()
    rows = db.execute("SELECT driver, count FROM cards WHERE user=?", (user_id,)).fetchall()
    return [{"driver": int(r["driver"]), "count": int(r["count"])} for r in rows]


def set_active_driver(user_id: int, driver_id: int) -> bool:
    db = get_db()
    owned = db.execute("SELECT 1 FROM cards WHERE user=? AND driver=?", (user_id, int(driver_id))).fetchone()
    if not owned:
        return False
    with _lock:
        db.execute("UPDATE users SET active=? WHERE id=?", (int(driver_id), user_id))
        db.commit()
    return True


def get_card_driver_rating(user_id: int, driver_id: int) -> int:
    db = get_db()
    overrides = get_driver_overrides()
    base = overrides.get(driver_id, DRIVERS[driver_id]["rating"])
    row = db.execute("SELECT count FROM cards WHERE user=? AND driver=?", (user_id, driver_id)).fetchone()
    dup_bonus = min((row["count"] if row else 1) - 1, 5)
    return base + dup_bonus


def get_leaderboard(limit: int = 10) -> list[dict]:
    db = get_db()
    rows = db.execute(
        "SELECT id, name, coins, points, wins, races FROM users WHERE banned=0 "
        "ORDER BY points DESC, wins DESC, coins DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [dict(r) for r in rows]


def list_users(limit: int = 50, search: str = "") -> list[dict]:
    db = get_db()
    if search.strip():
        like = f"%{search.strip()}%"
        rows = db.execute(
            "SELECT * FROM users WHERE name LIKE ? OR username LIKE ? OR CAST(id AS TEXT) LIKE ? "
            "ORDER BY created_at DESC LIMIT ?",
            (like, like, like, limit),
        ).fetchall()
    else:
        rows = db.execute("SELECT * FROM users ORDER BY points DESC, coins DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def list_all_user_ids() -> list[int]:
    db = get_db()
    rows = db.execute("SELECT id FROM users WHERE banned=0").fetchall()
    return [int(r["id"]) for r in rows]


def count_users() -> dict:
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    banned = db.execute("SELECT COUNT(*) FROM users WHERE banned=1").fetchone()[0]
    total_coins = db.execute("SELECT COALESCE(SUM(coins), 0) FROM users").fetchone()[0]
    return {"total": int(total), "banned": int(banned), "total_coins": int(total_coins)}
