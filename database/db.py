"""Подключение к SQLite, инициализация схемы и резервное копирование."""
import shutil
import sqlite3
import threading
import time
from pathlib import Path
from typing import Optional

from config.settings import CONFIG

_lock = threading.RLock()
_conn: Optional[sqlite3.Connection] = None


def get_db() -> sqlite3.Connection:
    global _conn
    with _lock:
        if _conn is None:
            Path(CONFIG.db_path).parent.mkdir(parents=True, exist_ok=True)
            _conn = sqlite3.connect(CONFIG.db_path, check_same_thread=False)
            _conn.row_factory = sqlite3.Row
            _conn.execute("PRAGMA journal_mode=WAL;")
            _conn.execute("PRAGMA foreign_keys=ON;")
            init_schema(_conn)
        return _conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            username TEXT DEFAULT '',
            coins INTEGER DEFAULT 1000,
            daily INTEGER DEFAULT 0,
            points INTEGER DEFAULT 0,
            active INTEGER DEFAULT 0,
            banned INTEGER DEFAULT 0,
            wins INTEGER DEFAULT 0,
            races INTEGER DEFAULT 0,
            created_at INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS cards (
            user INTEGER NOT NULL,
            driver INTEGER NOT NULL,
            count INTEGER DEFAULT 1,
            PRIMARY KEY (user, driver)
        );

        CREATE TABLE IF NOT EXISTS bets (
            chat INTEGER NOT NULL,
            user INTEGER NOT NULL,
            slot INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            odds REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS seasons (
            chat INTEGER PRIMARY KEY,
            data TEXT NOT NULL,
            mode TEXT DEFAULT 'chat',
            updated_at INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS race_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat INTEGER NOT NULL,
            kind TEXT NOT NULL,
            title TEXT NOT NULL,
            summary TEXT NOT NULL,
            created_at INTEGER NOT NULL
        );
        """
    )
    # Мягкая миграция старой f1.db, если бот запускается поверх прежней базы
    existing_cols = {row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
    migrations = {
        "username": "ALTER TABLE users ADD COLUMN username TEXT DEFAULT ''",
        "banned": "ALTER TABLE users ADD COLUMN banned INTEGER DEFAULT 0",
        "wins": "ALTER TABLE users ADD COLUMN wins INTEGER DEFAULT 0",
        "races": "ALTER TABLE users ADD COLUMN races INTEGER DEFAULT 0",
        "created_at": "ALTER TABLE users ADD COLUMN created_at INTEGER DEFAULT 0",
    }
    for col, sql in migrations.items():
        if col not in existing_cols:
            conn.execute(sql)

    season_cols = {row[1] for row in conn.execute("PRAGMA table_info(seasons)").fetchall()}
    if "mode" not in season_cols:
        conn.execute("ALTER TABLE seasons ADD COLUMN mode TEXT DEFAULT 'chat'")
    if "updated_at" not in season_cols:
        conn.execute("ALTER TABLE seasons ADD COLUMN updated_at INTEGER DEFAULT 0")

    # Возврат незавершённых ставок после перезапуска бота
    conn.execute(
        "UPDATE users SET coins = coins + COALESCE("
        "(SELECT SUM(amount) FROM bets WHERE bets.user = users.id), 0)"
    )
    conn.execute("DELETE FROM bets")
    conn.commit()


def create_backup(target_dir: Optional[str] = None) -> str:
    """Создаёт безопасную резервную копию SQLite через online backup API."""
    db = get_db()
    out_dir = Path(target_dir or Path(CONFIG.db_path).parent / "backups")
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    backup_path = out_dir / f"f1_backup_{ts}.db"
    with _lock:
        dest = sqlite3.connect(str(backup_path))
        try:
            db.backup(dest)
        finally:
            dest.close()
    if not backup_path.exists():
        shutil.copy2(CONFIG.db_path, backup_path)
    return str(backup_path)


def log_race_history(chat_id: int, kind: str, title: str, summary: str) -> None:
    db = get_db()
    with _lock:
        db.execute(
            "INSERT INTO race_history(chat, kind, title, summary, created_at) VALUES(?,?,?,?,?)",
            (chat_id, kind, title, summary[:4000], int(time.time())),
        )
        db.commit()


def get_recent_history(chat_id: Optional[int] = None, limit: int = 10) -> list[dict]:
    db = get_db()
    if chat_id is None:
        rows = db.execute(
            "SELECT id, chat, kind, title, summary, created_at FROM race_history ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT id, chat, kind, title, summary, created_at FROM race_history WHERE chat=? ORDER BY id DESC LIMIT ?",
            (chat_id, limit),
        ).fetchall()
    return [dict(r) for r in rows]
