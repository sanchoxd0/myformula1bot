"""Отдел пилотов: тренировки, академия, рыночная цена и трансферы."""
import random

from config.game_data import DRIVERS

DRIVER_DEPARTMENTS = ("train", "academy")


def driver_price(season: dict, driver_id: int) -> int:
    rating = float(season["rating"][driver_id])
    return int(max(5, round((rating - 64) * 3.0)))


def apply_driver_upgrade(season: dict, team: dict, dept_key: str, log: list[str]) -> bool:
    if dept_key == "train":
        gains = []
        for d in team["drivers"]:
            inc = round(random.uniform(0.4, 1.3), 1)
            season["rating"][d] = round(min(97.0, float(season["rating"][d]) + inc), 1)
            gains.append(f"{DRIVERS[d]['name'].split()[-1]} +{inc}")
        team["morale"] = min(100, team.get("morale", 70) + 3)
        if team.get("uid"):
            log.append(f"🏎 {team['name']}: Тренировки ({', '.join(gains)})")
        return True

    if dept_key == "academy":
        team["academy"] = min(5, int(team.get("academy", 1)) + 1)
        young = min(team["drivers"], key=lambda d: season["rating"][d])
        boost = round(random.uniform(0.8, 1.8), 1)
        season["rating"][young] = round(min(96.0, float(season["rating"][young]) + boost), 1)
        log.append(f"🎓 {team['name']}: Академия ур. {team['academy']} — {DRIVERS[young]['name']} +{boost}")
        return True

    return False


def get_market_candidates(season: dict, team: dict, limit: int = 12) -> list[dict]:
    """Свободные для выкупа пилоты у команд ИИ."""
    candidates = []
    for other in season["teams"]:
        if other.get("uid"):
            continue
        for d in other["drivers"]:
            candidates.append(
                {
                    "driver_id": d,
                    "name": DRIVERS[d]["name"],
                    "from_team": other["name"],
                    "rating": round(float(season["rating"][d]), 1),
                    "price": driver_price(season, d),
                }
            )
    candidates.sort(key=lambda x: -x["rating"])
    return candidates[:limit]


def sign_driver(season: dict, buyer_team: dict, driver_id: int) -> tuple[bool, str]:
    if driver_id < 0 or driver_id >= len(DRIVERS):
        return False, "Пилот не найден"
    if driver_id in buyer_team["drivers"]:
        return False, "Этот пилот уже в вашей команде"
    seller = next((t for t in season["teams"] if not t.get("uid") and driver_id in t["drivers"]), None)
    if not seller:
        return False, "Пилот недоступен (контракт с другим игроком)"
    price = driver_price(season, driver_id)
    if float(buyer_team.get("money", 0)) < price:
        return False, f"Не хватает бюджета: нужно {price} млн"

    buyer_team["money"] = round(float(buyer_team["money"]) - price, 2)
    seller["money"] = round(float(seller.get("money", 0)) + price * 0.7, 2)
    weak = min(buyer_team["drivers"], key=lambda d: season["rating"][d])
    buyer_team["drivers"][buyer_team["drivers"].index(weak)] = driver_id
    seller["drivers"][seller["drivers"].index(driver_id)] = weak
    buyer_team["morale"] = min(100, buyer_team.get("morale", 70) + 4)
    return True, f"Подписан {DRIVERS[driver_id]['name']} (вместо {DRIVERS[weak]['name']}) за {price} млн"
