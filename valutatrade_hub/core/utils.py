from __future__ import annotations

import time
from typing import Tuple

from ..infra.database import DatabaseManager
from ..infra.settings import SettingsLoader


def validate_currency_code(code: str) -> str:
    c = (code or "").strip().upper()
    if not c or any(ch.isspace() for ch in c) or not (2 <= len(c) <= 5):
        raise ValueError("Некорректный код валюты")
    return c

def validate_amount(amount: float) -> float:
    try:
        a = float(amount)
    except Exception:
        raise ValueError("'amount' должен быть положительным числом")
    if a <= 0:
        raise ValueError("'amount' должен быть положительным числом")
    return a

def load_rates() -> dict:
    cfg = SettingsLoader()
    path = cfg.get("RATES_PATH")
    rates = DatabaseManager().read_json(path) or {"pairs": {}, "last_refresh": None}
    return rates

def save_rates(rates: dict) -> None:
    cfg = SettingsLoader()
    path = cfg.get("RATES_PATH")
    DatabaseManager().write_json(path, rates)

def get_cached_rate(from_code: str, to_code: str) -> Tuple[float, str]:
    """
    Возвращает кэшированный курс и метку времени.
    Если прямой пары нет, пытается взять обратную (и инвертирует).
    """
    rates = load_rates()
    pairs = rates.get("pairs", {})
    key = f"{from_code}_{to_code}"
    robj = pairs.get(key)
    if robj:
        return float(robj["rate"]), robj.get("updated_at", "")
    # Обратная пара
    rkey = f"{to_code}_{from_code}"
    robj = pairs.get(rkey)
    if robj and float(robj["rate"]) != 0:
        return 1.0 / float(robj["rate"]), robj.get("updated_at", "")
    raise KeyError("Курс не найден")

def is_rates_fresh(updated_at_iso: str) -> bool:
    if not updated_at_iso:
        return False
    try:
        import datetime as _dt
        # Простой парсинг ISO (без TZ)
        updated_ts = _dt.datetime.fromisoformat(updated_at_iso.replace("Z", "+00:00")).timestamp()
    except Exception:
        return False
    ttl = SettingsLoader().get("RATES_TTL_SECONDS", 300)
    return (time.time() - updated_ts) <= ttl
