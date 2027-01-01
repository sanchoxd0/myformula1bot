"""Сервис управления карьерой менеджера (24 пилота, 0 очков на старте, спонсоры, квесты, режим гонок)."""
from typing import Optional

from config.difficulties import get_difficulty
from config.game_data import DRIVERS, RACE_PACES, TEAMS, TRACK_KIND_LABELS, TRACKS
from core.ai_engine import ai_chief_engineer_advice, ai_predict_race, average_car_rating
from core.departments import department_cost, get_dept_summary, rd_success_chance
from core.income import ensure_team_income_state, generate_weekend_quests, set_team_sponsor
from core.simulation import simulate_career_round
from core.standings_image import render_standings_png
from database import log_race_history, seasons_repo, settings_repo


def build_new_season(diff_code: str, owner_id: int, solo: bool = False, pace: str = "standard") -> dict:
    overrides = settings_repo.get_all_settings()
    diff = get_difficulty(diff_code, overrides)
    driver_overrides = settings_repo.get_driver_overrides()
    teams = []
    for i, t in enumerate(TEAMS):
        teams.append(
            {
                "name": t["name"],
                "color": t.get("color", "#64c4ff"),
                "engine": t["engine"],
                "aero": t["aero"],
                "chassis": t["chassis"],
                "rel": t["rel"],
                "pit": 70 + max(0, (10 - i) // 2),
                "factory": 1,
                "sim_lab": 1,
                "marketing": 1,
                "pr": 1,
                "academy": 1,
                "morale": 74,
                "tire": "med",
                "style": "mid",
                "sponsor": "balanced",
                "quests": generate_weekend_quests(),
                "uid": None,
                "boss": "ИИ",
                "money": float(diff["budget"]),
                "fans": 900 - i * 65,
                "points": 0,  # Все команды стартуют строго с 0 очков
                "ready": False,
                "pending": [],
                "drivers": [k for k, d in enumerate(DRIVERS) if d["team"] == t["name"]],
            }
        )
    ratings = [float(driver_overrides.get(i, d["rating"])) for i, d in enumerate(DRIVERS)]
    return {
        "diff": diff_code if diff_code in ("easy", "mid", "hard", "legend") else "mid",
        "owner": owner_id,
        "solo": solo,
        "pace": pace if pace in RACE_PACES else "standard",
        "round": 0,
        "total_rounds": len(TRACKS),
        "teams": teams,
        "rating": ratings,
        "dp": [0] * len(DRIVERS),  # Все 24 пилота стартуют строго с 0 очков
        "last_race": None,
    }


def create_season(season_key: int, diff_code: str, owner_id: int, solo: bool = False, pace: str = "standard") -> dict:
    season = build_new_season(diff_code, owner_id, solo=solo, pace=pace)
    seasons_repo.save_season(season_key, season, mode="solo" if solo else "chat")
    return season


def get_player_team(season: dict, user_id: int) -> Optional[dict]:
    team = next((t for t in season["teams"] if t.get("uid") == user_id), None)
    if team:
        ensure_team_income_state(team)
    return team


def set_season_pace(season_key: int, pace: str) -> tuple[bool, str]:
    if pace not in RACE_PACES:
        return False, "Неверный режим гонки"
    season = seasons_repo.load_season(season_key)
    if not season:
        return False, "Сезон не найден"
    season["pace"] = pace
    seasons_repo.save_season(season_key, season, mode="solo" if season.get("solo") else "chat")
    return True, f"Режим прохода гонки: {RACE_PACES[pace]['label']}"


def choose_team_sponsor(season_key: int, user_id: int, sponsor_key: str) -> tuple[bool, str]:
    season = seasons_repo.load_season(season_key)
    if not season:
        return False, "Сезон не найден"
    team = get_player_team(season, user_id)
    if not team:
        return False, "У тебя нет команды"
    ok, msg = set_team_sponsor(team, sponsor_key)
    if ok:
        seasons_repo.save_season(season_key, season, mode="solo" if season.get("solo") else "chat")
    return ok, msg


def get_standings_image_bytes(season: dict | None = None, title_round: str | None = None) -> bytes:
    return render_standings_png(season=season, title_round=title_round)


def assign_team(season_key: int, team_idx: int, user_id: int, boss_name: str) -> tuple[bool, str, Optional[dict]]:
    season = seasons_repo.load_season(season_key)
    if not season:
        return False, "Сезон не найден", None
    if get_player_team(season, user_id):
        return False, "У тебя уже есть команда в этом сезоне", season
    if team_idx < 0 or team_idx >= len(season["teams"]):
        return False, "Неверная команда", season
    team = season["teams"][team_idx]
    if team.get("uid"):
        return False, "Эта команда уже занята", season
    team["uid"] = user_id
    team["boss"] = boss_name or f"Boss {user_id}"
    ensure_team_income_state(team)
    seasons_repo.save_season(season_key, season, mode="solo" if season.get("solo") else "chat")
    return True, f"{team['boss']} возглавляет {team['name']}!", season


def start_department_upgrade(
    season_key: int,
    user_id: int,
    dept_key: str,
    rd_mode: str = "normal",
) -> tuple[bool, str]:
    season = seasons_repo.load_season(season_key)
    if not season:
        return False, "Сезон не найден"
    if season["round"] >= len(TRACKS):
        return False, "Сезон завершён"
    team = get_player_team(season, user_id)
    if not team:
        return False, "У тебя нет команды"
    overrides = settings_repo.get_all_settings()
    if rd_mode not in ("safe", "normal", "risky"):
        rd_mode = "normal"

    pending_keys = [p["key"] if isinstance(p, dict) else p for p in team.get("pending", [])]
    if dept_key in pending_keys:
        return False, "Этот отдел уже в работе и ждёт следующей гонки"

    price = department_cost(team, dept_key, season["diff"], overrides, rd_mode=rd_mode)
    if float(team.get("money", 0)) < price:
        return False, f"Не хватает бюджета: нужно {price} млн"

    team["money"] = round(float(team.get("money", 0)) - price, 2)
    team.setdefault("pending", []).append({"key": dept_key, "mode": rd_mode})
    chance = int(rd_success_chance(team, dept_key, season["diff"], overrides, rd_mode) * 100)
    seasons_repo.save_season(season_key, season, mode="solo" if season.get("solo") else "chat")
    return True, f"Запущено за {price} млн (шанс успеха {chance}%). Итог после гонки!"


def update_race_strategy(season_key: int, user_id: int, tire: Optional[str] = None, style: Optional[str] = None) -> tuple[bool, str]:
    season = seasons_repo.load_season(season_key)
    if not season:
        return False, "Сезон не найден"
    team = get_player_team(season, user_id)
    if not team:
        return False, "У тебя нет команды"
    if tire in ("soft", "med", "hard"):
        team["tire"] = tire
    if style in ("atk", "mid", "safe"):
        team["style"] = style
    seasons_repo.save_season(season_key, season, mode="solo" if season.get("solo") else "chat")
    return True, "Стратегия на Гран-при обновлена"


def mark_ready_or_simulate(season_key: int, user_id: int, force: bool = False) -> tuple[str, dict]:
    """Возвращает ('waiting', {wait: [...]}) или ('simulated', race_result)."""
    season = seasons_repo.load_season(season_key)
    if not season:
        return "error", {"message": "Сезон не найден"}
    if season["round"] >= len(TRACKS):
        return "error", {"message": "Сезон уже завершён"}

    team = get_player_team(season, user_id)
    is_owner = season.get("owner") == user_id
    if not team and not (force and is_owner):
        return "error", {"message": "У тебя нет команды в этом сезоне"}

    if team:
        team["ready"] = True

    waiting = [t["boss"] for t in season["teams"] if t.get("uid") and not t.get("ready")]
    if waiting and not (force and is_owner) and not season.get("solo"):
        seasons_repo.save_season(season_key, season, mode="chat")
        return "waiting", {"waiting": waiting}

    overrides = settings_repo.get_all_settings()
    result = simulate_career_round(season, overrides=overrides, laps=None)
    result["pace"] = season.get("pace", "standard")
    seasons_repo.save_season(season_key, season, mode="solo" if season.get("solo") else "chat")
    log_race_history(season_key, "career", f"Этап {result['round']}: {result['track']}", result["text"])
    return "simulated", result


def format_standings_text(season: dict) -> str:
    teams = sorted(season["teams"], key=lambda t: (-t["points"], -average_car_rating(t)))
    drivers = sorted(range(len(DRIVERS)), key=lambda d: (-season["dp"][d], d))[:10]
    next_track = (
        f"Этап {season['round'] + 1}/{len(TRACKS)}: {TRACKS[season['round']][0]}"
        if season["round"] < len(TRACKS)
        else "Сезон завершён"
    )
    lines = [f"🏆 <b>Кубок конструкторов 2026</b> ({next_track})"]
    for i, t in enumerate(teams, 1):
        boss_tag = f"👤 {t['boss']}" if t.get("uid") else "🤖 ИИ"
        lines.append(f"<b>{i}.</b> {t['name']} ({boss_tag}) — <b>{t['points']}</b> очк.")
    lines.append("\n🧑‍✈️ <b>Личный зачёт (Топ-10 из 24)</b>")
    for i, d in enumerate(drivers, 1):
        lines.append(f"<b>{i}.</b> #{DRIVERS[d]['number']} {DRIVERS[d]['name']} — <b>{season['dp'][d]}</b> очк.")
    return "\n".join(lines)


def serialize_season_for_api(season: dict, user_id: int) -> dict:
    overrides = settings_repo.get_all_settings()
    team = get_player_team(season, user_id)
    rnd = int(season.get("round", 0))
    next_track = None
    if rnd < len(TRACKS):
        name, kind = TRACKS[rnd]
        next_track = {"round": rnd + 1, "name": name, "kind": kind, "kind_label": TRACK_KIND_LABELS[kind]}

    teams_sorted = sorted(
        [
            {
                "idx": idx,
                "name": t["name"],
                "color": t.get("color", "#64c4ff"),
                "boss": t["boss"],
                "is_human": bool(t.get("uid")),
                "is_mine": t.get("uid") == user_id,
                "points": int(t["points"]),
                "engine": t["engine"],
                "aero": t["aero"],
                "chassis": t["chassis"],
                "rel": t["rel"],
                "rating": average_car_rating(t),
                "fans": int(t["fans"]),
                "ready": bool(t.get("ready")),
            }
            for idx, t in enumerate(season["teams"])
        ],
        key=lambda x: (-x["points"], -x["rating"]),
    )

    drivers_sorted = [
        {
            "id": d,
            "name": DRIVERS[d]["name"],
            "number": DRIVERS[d]["number"],
            "team": next((t["name"] for t in season["teams"] if d in t["drivers"]), DRIVERS[d]["team"]),
            "rating": round(float(season["rating"][d]), 1),
            "points": int(season["dp"][d]),
        }
        for d in sorted(range(len(DRIVERS)), key=lambda i: (-season["dp"][i], -season["rating"][i]))
    ]

    my_team_data = None
    if team:
        my_team_data = {
            **team,
            "car_rating": average_car_rating(team),
            "driver_objects": [
                {
                    "id": d,
                    "name": DRIVERS[d]["name"],
                    "rating": round(float(season["rating"][d]), 1),
                    "points": int(season["dp"][d]),
                }
                for d in team["drivers"]
            ],
            "departments": get_dept_summary(team, season["diff"], overrides),
            "ai_advice": ai_chief_engineer_advice(season, team, overrides),
        }

    return {
        "diff": season["diff"],
        "diff_label": get_difficulty(season["diff"], overrides)["label"],
        "solo": bool(season.get("solo")),
        "pace": season.get("pace", "standard"),
        "owner": season.get("owner"),
        "round": rnd,
        "total_rounds": len(TRACKS),
        "finished": rnd >= len(TRACKS),
        "next_track": next_track,
        "my_team": my_team_data,
        "standings_teams": teams_sorted,
        "standings_drivers": drivers_sorted,
        "forecast": ai_predict_race(season) if rnd < len(TRACKS) else None,
        "last_race": season.get("last_race"),
    }
