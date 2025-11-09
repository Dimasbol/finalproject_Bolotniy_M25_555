from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict

from .exceptions import CurrencyNotFoundError

# Простой реестр валют
_FIAT: Dict[str, "FiatCurrency"] = {}
_CRYPTO: Dict[str, "CryptoCurrency"] = {}

@dataclass
class Currency(ABC):
    name: str
    code: str

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Currency.name must be a non-empty string")
        if not isinstance(self.code, str):
            raise ValueError("Currency.code must be a string")
        self.code = self.code.upper().strip()
        if not (2 <= len(self.code) <= 5) or " " in self.code:
            raise ValueError("Currency.code must be 2–5 uppercase characters without spaces")

    @abstractmethod
    def get_display_info(self) -> str:
        ...

@dataclass
class FiatCurrency(Currency):
    issuing_country: str

    def get_display_info(self) -> str:
        return f"[FIAT] {self.code} — {self.name} (Issuing: {self.issuing_country})"

@dataclass
class CryptoCurrency(Currency):
    algorithm: str
    market_cap: float

    def get_display_info(self) -> str:
        return (
    f"[CRYPTO] {self.code} — {self.name} "
    f"(Algo: {self.algorithm}, MCAP: {self.market_cap:.2e})")

# Инициализируем базовый набор
def _bootstrap_registry() -> None:
    if _FIAT or _CRYPTO:
        return
    _FIAT.update({
        "USD": FiatCurrency(name="US Dollar", code="USD", issuing_country="United States"),
        "EUR": FiatCurrency(name="Euro", code="EUR", issuing_country="Eurozone"),
        "GBP": FiatCurrency(name="Pound Sterling", code="GBP", issuing_country="United Kingdom"),
        "RUB": FiatCurrency(name="Russian Ruble", code="RUB", issuing_country="Russia"),
    })
    _CRYPTO.update({
        "BTC": CryptoCurrency(name="Bitcoin", code="BTC", algorithm="SHA-256", market_cap=1.12e12),
        "ETH": CryptoCurrency(name="Ethereum", code="ETH", algorithm="Ethash", market_cap=4.45e11),
        "SOL": CryptoCurrency(name="Solana", code="SOL", algorithm="Proof-of-History",
        market_cap=8.0e10),
    })

_bootstrap_registry()

def get_currency(code: str) -> Currency:
    code = (code or "").upper().strip()
    if code in _FIAT:
        return _FIAT[code]
    if code in _CRYPTO:
        return _CRYPTO[code]
    raise CurrencyNotFoundError(code)
