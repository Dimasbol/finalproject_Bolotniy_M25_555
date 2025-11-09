from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Optional

from .exceptions import InsufficientFundsError


def _hash_password(password: str, salt: str) -> str:
    return hashlib.sha256((password + salt).encode("utf-8")).hexdigest()

@dataclass
class User:
    _user_id: int
    _username: str
    _hashed_password: str
    _salt: str
    _registration_date: datetime

    # getters/setters
    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def username(self) -> str:
        return self._username

    @username.setter
    def username(self, value: str) -> None:
        if not value or not isinstance(value, str):
            raise ValueError("Имя пользователя не может быть пустым")
        self._username = value

    @property
    def registration_date(self) -> datetime:
        return self._registration_date

    def verify_password(self, password: str) -> bool:
        return self._hashed_password == _hash_password(password, self._salt)

    def change_password(self, new_password: str) -> None:
        if not isinstance(new_password, str) or len(new_password) < 4:
            raise ValueError("Пароль должен быть не короче 4 символов")
        self._salt = os.urandom(4).hex()
        self._hashed_password = _hash_password(new_password, self._salt)

    def get_user_info(self) -> dict:
        return {
            "user_id": self._user_id,
            "username": self._username,
            "registration_date": self._registration_date.isoformat(),
        }

@dataclass
class Wallet:
    currency_code: str
    _balance: float = field(default=0.0)

    @property
    def balance(self) -> float:
        return float(self._balance)

    @balance.setter
    def balance(self, value: float) -> None:
        if not isinstance(value, (int, float)):
            raise ValueError("Баланс должен быть числом")
        if value < 0:
            raise ValueError("Баланс не может быть отрицательным")
        self._balance = float(value)

    def deposit(self, amount: float) -> None:
        if not isinstance(amount, (int, float)) or amount <= 0:
            raise ValueError("'amount' должен быть положительным числом")
        self._balance += float(amount)

    def withdraw(self, amount: float) -> None:
        if not isinstance(amount, (int, float)) or amount <= 0:
            raise ValueError("'amount' должен быть положительным числом")
        if amount > self._balance:
            raise InsufficientFundsError(available=self._balance, required=amount,
            code=self.currency_code)
        self._balance -= float(amount)

    def get_balance_info(self) -> str:
        return f"{self.currency_code}: {self._balance:.4f}"

@dataclass
class Portfolio:
    _user_id: int
    _wallets: Dict[str, Wallet]  # code -> Wallet

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def wallets(self) -> Dict[str, Wallet]:
        return dict(self._wallets)

    def get_wallet(self, currency_code: str) -> Optional[Wallet]:
        return self._wallets.get(currency_code.upper())

    def add_currency(self, currency_code: str) -> Wallet:
        code = currency_code.upper()
        if code in self._wallets:
            return self._wallets[code]
        wal = Wallet(currency_code=code, _balance=0.0)
        self._wallets[code] = wal
        return wal

    def get_total_value(self, exchange_rates: dict, base_currency: str = "USD") -> float:
        base = base_currency.upper()
        total = 0.0
        for code, wallet in self._wallets.items():
            if code == base:
                total += wallet.balance
                continue
            pair = f"{code}_{base}"
            rate_obj = exchange_rates.get("pairs", {}).get(pair)
            if not rate_obj:
                continue
            rate = float(rate_obj.get("rate", 0.0))
            total += wallet.balance * rate
        return total
