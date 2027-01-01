"""Репозиторий ставок на быстрые чат-гонки."""
from database.db import _lock, get_db


def has_bet(chat_id: int, user_id: int) -> bool:
    db = get_db()
    return bool(db.execute("SELECT 1 FROM bets WHERE chat=? AND user=?", (chat_id, user_id)).fetchone())


def place_bet(chat_id: int, user_id: int, slot: int, amount: int, odds: float) -> None:
    db = get_db()
    with _lock:
        db.execute(
            "INSERT INTO bets(chat, user, slot, amount, odds) VALUES(?,?,?,?,?)",
            (chat_id, user_id, int(slot), int(amount), float(odds)),
        )
        db.commit()


def get_bets_for_chat(chat_id: int) -> list[dict]:
    db = get_db()
    rows = db.execute("SELECT user, slot, amount, odds FROM bets WHERE chat=?", (chat_id,)).fetchall()
    return [dict(r) for r in rows]


def clear_bets_for_chat(chat_id: int) -> None:
    db = get_db()
    with _lock:
        db.execute("DELETE FROM bets WHERE chat=?", (chat_id,))
        db.commit()


def refund_chat_bets(chat_id: int) -> list[tuple[int, int]]:
    db = get_db()
    rows = db.execute("SELECT user, amount FROM bets WHERE chat=?", (chat_id,)).fetchall()
    refunded = [(int(r["user"]), int(r["amount"])) for r in rows]
    with _lock:
        for uid, amount in refunded:
            db.execute("UPDATE users SET coins = coins + ? WHERE id=?", (amount, uid))
        db.execute("DELETE FROM bets WHERE chat=?", (chat_id,))
        db.commit()
    return refunded
