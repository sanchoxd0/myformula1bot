"""Сервис карточек пилотов: редкость, паки и коллекция."""
import random

from config.economy import CARD_WEIGHTS
from config.game_data import DRIVERS
from database import settings_repo, users_repo


def card_rarity(rating: int) -> str:
    for key in ("legend", "epic", "rare", "common"):
        min_r, _, label = CARD_WEIGHTS[key]
        if rating >= min_r:
            return label
    return "⬜ обычная"


def card_weight(rating: int) -> int:
    for key in ("legend", "epic", "rare", "common"):
        min_r, weight, _ = CARD_WEIGHTS[key]
        if rating >= min_r:
            return weight
    return 57


def open_pack(user_id: int) -> tuple[bool, str, dict | None]:
    price = int(settings_repo.get_setting("pack_price", 300))
    if not users_repo.pay_coins(user_id, price):
        return False, f"Не хватает монет (нужно {price}). Попробуй /daily или гонку.", None

    overrides = settings_repo.get_driver_overrides()
    weights = [card_weight(overrides.get(i, d["rating"])) for i, d in enumerate(DRIVERS)]
    driver_id = random.choices(range(len(DRIVERS)), weights=weights, k=1)[0]
    count = users_repo.add_card(user_id, driver_id)
    d = DRIVERS[driver_id]
    base_rating = overrides.get(driver_id, d["rating"])
    eff_rating = users_repo.get_card_driver_rating(user_id, driver_id)
    card = {
        "driver_id": driver_id,
        "name": d["name"],
        "team": d["team"],
        "rarity": card_rarity(base_rating),
        "rating": eff_rating,
        "count": count,
        "price": price,
    }
    return True, "Пак открыт!", card


def get_user_collection(user_id: int) -> list[dict]:
    overrides = settings_repo.get_driver_overrides()
    u = users_repo.get_user(user_id)
    active = int(u["active"]) if u else 0
    rows = users_repo.get_cards(user_id)
    items = []
    for row in rows:
        d_id = row["driver"]
        d = DRIVERS[d_id]
        base = overrides.get(d_id, d["rating"])
        items.append(
            {
                "driver_id": d_id,
                "name": d["name"],
                "team": d["team"],
                "rarity": card_rarity(base),
                "rating": base + min(row["count"] - 1, 5),
                "base_rating": base,
                "count": row["count"],
                "active": d_id == active,
            }
        )
    items.sort(key=lambda x: (-x["rating"], -x["count"]))
    return items
