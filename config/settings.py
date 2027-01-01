"""Конфигурация приложения: загрузка .env, токен, админы, Mini App и runtime-настройки."""
import os
from dataclasses import dataclass, field
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # Необязательная зависимость: поддерживается ручной разбор .env
    _env_path = Path(".env")
    if _env_path.exists():
        for _line in _env_path.read_text(encoding="utf-8").splitlines():
            _line = _line.strip()
            if not _line or _line.startswith("#") or "=" not in _line:
                continue
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))

BASE_DIR = Path(__file__).resolve().parent.parent


def _parse_int_set(raw: str) -> set[int]:
    result: set[int] = set()
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if part.lstrip("-").isdigit():
            result.add(int(part))
    return result


def _parse_bool(raw: str, default: bool = False) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on", "да"}


@dataclass
class AppConfig:
    bot_token: str = field(default_factory=lambda: os.getenv("BOT_TOKEN", ""))
    admin_ids: set[int] = field(default_factory=lambda: _parse_int_set(os.getenv("ADMIN_IDS", "")))
    db_path: str = field(default_factory=lambda: os.getenv("DB_PATH", str(BASE_DIR / "f1.db")))
    webapp_enabled: bool = field(default_factory=lambda: _parse_bool(os.getenv("WEBAPP_ENABLED", "true"), True))
    webapp_host: str = field(default_factory=lambda: os.getenv("WEBAPP_HOST", "0.0.0.0"))
    webapp_port: int = field(default_factory=lambda: int(os.getenv("WEBAPP_PORT", "8080")))
    webapp_url: str = field(default_factory=lambda: os.getenv("WEBAPP_URL", "").rstrip("/"))
    webapp_dev_mode: bool = field(default_factory=lambda: _parse_bool(os.getenv("WEBAPP_DEV_MODE", "false"), False))
    race_join_seconds: int = field(default_factory=lambda: int(os.getenv("RACE_JOIN_SECONDS", "30")))
    race_bet_seconds: int = field(default_factory=lambda: int(os.getenv("RACE_BET_SECONDS", "30")))
    race_lap_seconds: float = field(default_factory=lambda: float(os.getenv("RACE_LAP_SECONDS", "3")))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))

    def is_admin(self, user_id: int) -> bool:
        return int(user_id) in self.admin_ids


CONFIG = AppConfig()
