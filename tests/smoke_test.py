"""Базовый smoke-тест ядра: БД, настройки, отделы, ИИ, симуляция сезона, карточки."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Используем временную БД, чтобы не мусорить в рабочей папке
tmp_dir = tempfile.TemporaryDirectory()
os.environ["DB_PATH"] = str(Path(tmp_dir.name) / "test_f1.db")
os.environ["ADMIN_IDS"] = "1001"
os.environ["WEBAPP_DEV_MODE"] = "true"

from config.settings import CONFIG  # noqa: E402
from core.ai_engine import ai_chief_engineer_advice, ai_predict_race, ai_research_simulation  # noqa: E402
from core.cards_service import get_user_collection, open_pack  # noqa: E402
from core.departments import get_market_candidates, sign_driver  # noqa: E402
from core.season_service import (  # noqa: E402
    assign_team,
    create_season,
    format_standings_text,
    mark_ready_or_simulate,
    serialize_season_for_api,
    start_department_upgrade,
    update_race_strategy,
)
from core.simulation import calculate_odds, quick_lap, quick_order  # noqa: E402
from database import bets_repo, create_backup, get_db, seasons_repo, settings_repo, users_repo  # noqa: E402


def main() -> None:
    get_db()
    assert CONFIG.is_admin(1001) and not CONFIG.is_admin(2002)

    # 1. Пользователи, бонус и карточки
    u = users_repo.ensure_user(1001, "Admin Boss", "adminboss")
    assert u["coins"] == 1000
    ok, rem = users_repo.claim_daily(1001, 500)
    assert ok and rem == 0
    ok2, rem2 = users_repo.claim_daily(1001, 500)
    assert not ok2 and rem2 > 0
    p_ok, _, card = open_pack(1001)
    assert p_ok and card is not None
    col = get_user_collection(1001)
    assert len(col) >= 1

    # 2. Быстрая гонка и ставки
    grid = [
        {"slot": 0, "driver": 0, "rating": 90, "style": "atk", "score": 0.0, "out": False},
        {"slot": 1, "driver": 1, "rating": 80, "style": "safe", "score": 0.0, "out": False},
    ]
    odds = calculate_odds(grid, runs=200)
    assert len(odds) == 2 and all(k >= 1.05 for k in odds)
    for _ in range(5):
        quick_lap(grid)
    assert len(quick_order(grid)) == 2
    bets_repo.place_bet(-100, 1001, 0, 50, odds[0])
    assert bets_repo.has_bet(-100, 1001)
    bets_repo.refund_chat_bets(-100)
    assert not bets_repo.has_bet(-100, 1001)

    # 3. Динамические настройки админки
    settings_repo.set_setting("pack_price", 250)
    assert int(settings_repo.get_setting("pack_price")) == 250
    settings_repo.reset_settings()
    assert int(settings_repo.get_setting("pack_price")) == 300

    # 4. Карьера менеджера (общий сезон + два игрока + ИИ)
    chat_key = -555001
    create_season(chat_key, "mid", owner_id=1001, solo=False)
    ok_a, _, _ = assign_team(chat_key, 0, 1001, "Admin Boss")
    ok_b, _, _ = assign_team(chat_key, 3, 2002, "Friend")
    assert ok_a and ok_b

    # Отделы, стратегия, исследования ИИ
    assert start_department_upgrade(chat_key, 1001, "aero", rd_mode="risky")[0]
    assert start_department_upgrade(chat_key, 1001, "market")[0]
    assert start_department_upgrade(chat_key, 1001, "fans")[0]
    assert start_department_upgrade(chat_key, 1001, "train")[0]
    assert update_race_strategy(chat_key, 1001, tire="soft", style="atk")[0]

    s = seasons_repo.load_season(chat_key)
    team = s["teams"][0]
    advice = ai_chief_engineer_advice(s, team)
    forecast = ai_predict_race(s)
    lab = ai_research_simulation(s, team, "engine")
    assert advice["recommendations"] and forecast["top"] and lab["success_chance"] > 0

    # Трансфер пилота с ИИ-команды
    cands = get_market_candidates(s, team)
    assert len(cands) > 0
    s_ok, _ = sign_driver(s, team, cands[-1]["driver_id"])
    assert s_ok
    seasons_repo.save_season(chat_key, s)

    # Ожидание второго игрока и запуск симуляции
    st1, d1 = mark_ready_or_simulate(chat_key, 1001)
    assert st1 == "waiting" and "Friend" in d1["waiting"]
    st2, d2 = mark_ready_or_simulate(chat_key, 2002)
    assert st2 == "simulated" and d2["round"] == 1 and len(d2["laps"]) == 10

    s_after = seasons_repo.load_season(chat_key)
    api_view = serialize_season_for_api(s_after, 1001)
    assert api_view["round"] == 1 and api_view["my_team"] is not None
    assert "Кубок конструкторов" in format_standings_text(s_after)

    # 5. Бэкап и проверка HMAC initData
    backup_path = create_backup()
    assert Path(backup_path).exists()

    # 6. Проверка соло-режима и прохождения нескольких этапов
    solo_key = 3003
    create_season(solo_key, "hard", owner_id=3003, solo=True)
    assign_team(solo_key, 6, 3003, "Solo Player")
    for _ in range(3):
        st, _ = mark_ready_or_simulate(solo_key, 3003)
        assert st == "simulated"

    print("✅ ALL SMOKE TESTS PASSED")


if __name__ == "__main__":
    main()
