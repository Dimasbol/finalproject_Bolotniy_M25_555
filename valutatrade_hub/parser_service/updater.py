from __future__ import annotations

from typing import List, Tuple

from ..decorators import log_action
from .api_clients import CoinGeckoClient, ExchangeRateApiClient
from .config import ParserConfig
from .storage import append_history, merge_into_cache


@log_action("UPDATE_RATES")
def run_rates_update(source: str = "all") -> Tuple[int, str, List[str]]:
    """
    Возвращает: (обновлено_пар, last_refresh, ошибки[]).
    """
    cfg = ParserConfig()
    errors: List[str] = []
    total_updated = 0
    last_refresh = ""

    if source in ("all", "coingecko"):
        try:
            cg = CoinGeckoClient(cfg.COINGECKO_URL,
                                 cfg.CRYPTO_ID_MAP,
                                 base_currency=cfg.BASE_CURRENCY,
                                 timeout=cfg.REQUEST_TIMEOUT)
            rates = cg.fetch_rates()
            updated, cache = merge_into_cache(rates, source="CoinGecko")
            total_updated += updated
            last_refresh = cache.get("last_refresh", last_refresh)
            # История
            history = []
            for pair, rate in rates.items():
                history.append({
                    "id": f"{pair}_{last_refresh}",
                    "from_currency": pair.split("_")[0],
                    "to_currency": pair.split("_")[1],
                    "rate": rate,
                    "timestamp": last_refresh,
                    "source": "CoinGecko",
                    "meta": {"raw_id": cfg.CRYPTO_ID_MAP.get(pair.split('_')[0], ""),
                             "status_code": 200},
                })
            if history:
                append_history(history)
        except Exception as e:
            errors.append(str(e))

    if source in ("all", "exchangerate"):
        try:
            ex = ExchangeRateApiClient(cfg.EXCHANGERATE_API_URL,
                                       cfg.EXCHANGERATE_API_KEY,
                                       base_currency=cfg.BASE_CURRENCY,
                                       track=cfg.FIAT_CURRENCIES,
                                       timeout=cfg.REQUEST_TIMEOUT)
            rates = ex.fetch_rates()
            updated, cache = merge_into_cache(rates, source="ExchangeRate-API")
            total_updated += updated
            last_refresh = cache.get("last_refresh", last_refresh)
            history = []
            for pair, rate in rates.items():
                history.append({
                    "id": f"{pair}_{last_refresh}",
                    "from_currency": pair.split("_")[0],
                    "to_currency": pair.split("_")[1],
                    "rate": rate,
                    "timestamp": last_refresh,
                    "source": "ExchangeRate-API",
                    "meta": {"status_code": 200},
                })
            if history:
                append_history(history)
        except Exception as e:
            errors.append(str(e))

    return total_updated, last_refresh, errors
