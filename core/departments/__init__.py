"""Диспетчер отделов команды."""
from core.departments.base import (
    CATEGORY_LABELS,
    DEPARTMENTS,
    DEPT_NAMES,
    RD_MODES,
    department_cost,
    get_dept_summary,
    rd_success_chance,
)
from core.departments.car import CAR_DEPARTMENTS, apply_car_upgrade
from core.departments.commercial import COMMERCIAL_DEPARTMENTS, apply_commercial_upgrade, calculate_round_finances
from core.departments.drivers import DRIVER_DEPARTMENTS, apply_driver_upgrade, driver_price, get_market_candidates, sign_driver
from core.departments.operations import OPS_DEPARTMENTS, apply_ops_upgrade


def process_pending_departments(season: dict, team: dict, log: list[str], overrides: dict | None = None) -> None:
    pending = list(team.get("pending", []))
    if not pending:
        return
    for item in pending:
        if isinstance(item, dict):
            key = item.get("key", "")
            mode = item.get("mode", "normal")
        else:
            key = str(item)
            mode = "normal"

        if key in CAR_DEPARTMENTS:
            apply_car_upgrade(season, team, key, log, overrides, rd_mode=mode)
        elif key in OPS_DEPARTMENTS:
            apply_ops_upgrade(season, team, key, log)
        elif key in COMMERCIAL_DEPARTMENTS:
            apply_commercial_upgrade(team, key, log)
        elif key in DRIVER_DEPARTMENTS:
            apply_driver_upgrade(season, team, key, log)
    team["pending"] = []


__all__ = [
    "DEPARTMENTS",
    "DEPT_NAMES",
    "CATEGORY_LABELS",
    "RD_MODES",
    "department_cost",
    "rd_success_chance",
    "get_dept_summary",
    "process_pending_departments",
    "calculate_round_finances",
    "driver_price",
    "get_market_candidates",
    "sign_driver",
]
