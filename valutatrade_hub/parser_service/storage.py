from __future__ import annotations

from typing import Dict, List, Tuple

from ..infra.database import DatabaseManager
from ..infra.settings import SettingsLoader


def _now_iso() -> str:
    import datetime as _dt
    return _dt.datetime.utcnow().replace(tzinfo=_dt.timezone.utc).isoformat()

def read_rates_cache() -> dict:
    path = SettingsLoader().get("RATES_PATH")
    return DatabaseManager().read_json(path) or {"pairs": {}, "last_refresh": None}

def write_rates_cache(pairs: Dict[str, Dict[str, str | float]], last_refresh: str) -> None:
    path = SettingsLoader().get("RATES_PATH")
    data = {"pairs": pairs, "last_refresh": last_refresh}
    DatabaseManager().write_json(path, data)

def append_history(records: List[dict]) -> None:
    path = SettingsLoader().get("EXCHANGE_HISTORY_PATH")
    existing = DatabaseManager().read_json(path) or []
    existing.extend(records)
    DatabaseManager().write_json(path, existing)

def merge_into_cache(new_rates: Dict[str, float], source: str) -> Tuple[int, dict]:
    """
    Объединяет новые пары в кэш. Возвращает (count, merged_cache).
    """
    cache = read_rates_cache()
    pairs = cache.get("pairs", {})
    updated = 0
    ts = _now_iso()
    for pair, rate in new_rates.items():
        prev = pairs.get(pair)
        if prev is None or ts >= prev.get("updated_at", ""):
            pairs[pair] = {"rate": float(rate), "updated_at": ts, "source": source}
            updated += 1
    cache["pairs"] = pairs
    cache["last_refresh"] = ts
    write_rates_cache(pairs, ts)
    return updated, cache
