from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict

import requests

from ..core.exceptions import ApiRequestError


class BaseApiClient(ABC):
    @abstractmethod
    def fetch_rates(self) -> Dict[str, float]:
        """Возвращает словарь {"BTC_USD": 59337.21, ...}"""
        raise NotImplementedError

class CoinGeckoClient(BaseApiClient):
    def __init__(
    self,
    base_url: str,
    crypto_map: Dict[str, str],
    base_currency: str = "USD",
    timeout: int = 10,
) -> None:
        self.base_url = base_url
        self.crypto_map = crypto_map
        self.base = base_currency.lower()
        self.timeout = timeout

    def fetch_rates(self) -> Dict[str, float]:
        if not self.crypto_map:
            return {}
        ids = ",".join(self.crypto_map.values())
        params = {"ids": ids, "vs_currencies": self.base}
        try:
            r = requests.get(self.base_url, params=params, timeout=self.timeout)
            if r.status_code != 200:
                raise ApiRequestError(f"CoinGecko HTTP {r.status_code}")
            data = r.json()
            out: Dict[str, float] = {}
            for code, cid in self.crypto_map.items():
                price = data.get(cid, {}).get(self.base)
                if price is not None:
                    out[f"{code}_USD"] = float(price)
            return out
        except requests.exceptions.RequestException as e:
            raise ApiRequestError(f"CoinGecko network error: {e}") from e

class ExchangeRateApiClient(BaseApiClient):
    def __init__(
    self,
    base_url: str,
    api_key: str,
    base_currency: str = "USD",
    track: tuple[str, ...] = (),
    timeout: int = 10,
) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.base = base_currency.upper()
        self.track = tuple(x.upper() for x in track)
        self.timeout = timeout

    def fetch_rates(self) -> Dict[str, float]:
        if not self.api_key:
            return {}
        url = f"{self.base_url}/{self.api_key}/latest/{self.base}"
        try:
            r = requests.get(url, timeout=self.timeout)
            if r.status_code != 200:
                raise ApiRequestError(f"ExchangeRate-API HTTP {r.status_code}")
            data = r.json()
            if data.get("result") != "success":
                raise ApiRequestError(
    f"ExchangeRate-API error: {data.get('error-type', 'unknown')}")
            rates = data.get("rates", {})
            out: Dict[str, float] = {}
            for code in self.track:
                val = rates.get(code)
                if val is not None:
                    out[f"{code}_{self.base}"] = float(val)
            return out
        except requests.exceptions.RequestException as e:
            raise ApiRequestError(f"ExchangeRate-API network error: {e}") from e
