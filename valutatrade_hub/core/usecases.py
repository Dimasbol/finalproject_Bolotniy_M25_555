from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Dict, Optional, Tuple

from prettytable import PrettyTable

from ..decorators import log_action
from ..infra.database import DatabaseManager
from ..infra.settings import SettingsLoader
from .currencies import get_currency
from .exceptions import ApiRequestError, InsufficientFundsError
from .utils import (
    get_cached_rate,
    is_rates_fresh,
    load_rates,
    validate_amount,
    validate_currency_code,
)


def _load_all_users() -> list:
    path = SettingsLoader().get("USERS_PATH")
    return DatabaseManager().read_json(path) or []

def _save_all_users(users: list) -> None:
    path = SettingsLoader().get("USERS_PATH")
    DatabaseManager().write_json(path, users)

def _load_all_portfolios() -> list:
    path = SettingsLoader().get("PORTFOLIOS_PATH")
    return DatabaseManager().read_json(path) or []

def _save_all_portfolios(items: list) -> None:
    path = SettingsLoader().get("PORTFOLIOS_PATH")
    DatabaseManager().write_json(path, items)

def _find_user_by_username(username: str) -> Optional[dict]:
    for u in _load_all_users():
        if u.get("username") == username:
            return u
    return None

def _find_portfolio_by_user_id(user_id: int) -> Optional[dict]:
    for p in _load_all_portfolios():
        if p.get("user_id") == user_id:
            return p
    return None


@log_action("REGISTER")
def register(username: str, password: str) -> Dict:
    username = (username or "").strip()
    if not username:
        raise ValueError("Имя пользователя не может быть пустым")
    if _find_user_by_username(username):
        raise ValueError(f"Имя пользователя '{username}' уже занято")
    if not isinstance(password, str) or len(password) < 4:
        raise ValueError("Пароль должен быть не короче 4 символов")

    users = _load_all_users()
    user_id = (max([u.get("user_id", 0) for u in users]) + 1) if users else 1

    import hashlib
    salt = os.urandom(4).hex()
    hashed = hashlib.sha256((password + salt).encode("utf-8")).hexdigest()

    user = {
        "user_id": user_id,
        "username": username,
        "hashed_password": hashed,
        "salt": salt,
        "registration_date": datetime.now(timezone.utc).isoformat(),
    }
    users.append(user)
    _save_all_users(users)

    # создать пустой портфель
    portfolios = _load_all_portfolios()
    portfolios.append({"user_id": user_id, "wallets": {}})
    _save_all_portfolios(portfolios)

    return {"user_id": user_id, "username": username}

@log_action("LOGIN")
def login(username: str, password: str) -> Dict:
    user = _find_user_by_username((username or "").strip())
    if not user:
        raise ValueError(f"Пользователь '{username}' не найден")
    import hashlib
    hashed = hashlib.sha256((password + user["salt"]).encode("utf-8")).hexdigest()
    if hashed != user["hashed_password"]:
        raise ValueError("Неверный пароль")
    return {"user_id": user["user_id"], "username": user["username"]}

def _ensure_portfolio(user_id: int) -> dict:
    p = _find_portfolio_by_user_id(user_id)
    if p is None:
        portfolios = _load_all_portfolios()
        p = {"user_id": user_id, "wallets": {}}
        portfolios.append(p)
        _save_all_portfolios(portfolios)
    return p

def _persist_portfolio(p: dict) -> None:
    portfolios = _load_all_portfolios()
    for i, it in enumerate(portfolios):
        if it["user_id"] == p["user_id"]:
            portfolios[i] = p
            break
    else:
        portfolios.append(p)
    _save_all_portfolios(portfolios)

def _get_rate_or_raise(from_code: str, to_code: str) -> Tuple[float, str]:
    try:
        rate, updated_at = get_cached_rate(from_code, to_code)
    except KeyError:
        raise ApiRequestError(f"Курс {from_code}→{to_code} недоступен. Выполните 'update-rates'.")
    if not is_rates_fresh(updated_at):
        raise ApiRequestError(
            f"Курс {from_code}→{to_code} устарел. Обновите кэш: 'update-rates'."
        )
    return rate, updated_at

@log_action("BUY", verbose=True)
def buy(user_id: int, currency_code: str, amount: float) -> Dict:
    code = validate_currency_code(currency_code)
    get_currency(code)  # может кинуть CurrencyNotFoundError
    amt = validate_amount(amount)

    p = _ensure_portfolio(user_id)
    wallets: Dict[str, dict] = p.setdefault("wallets", {})

    # Автосоздание кошелька для покупаемой валюты
    wallets.setdefault(code, {"balance": 0.0})
    # Логика списания из USD
    usd_wallet = wallets.setdefault("USD", {"balance": 0.0})
    rate, _ = _get_rate_or_raise(code, "USD")  # 1 code -> X USD
    usd_cost = amt * rate
    if usd_cost > float(usd_wallet["balance"]):
        raise InsufficientFundsError(available=float(usd_wallet["balance"]),
                                     required=usd_cost, code="USD")

    # Обновляем балансы
    before = float(wallets[code]["balance"])
    wallets[code]["balance"] = before + amt
    usd_wallet["balance"] = float(usd_wallet["balance"]) - usd_cost

    _persist_portfolio(p)
    return {
        "message": f"Покупка выполнена: {amt:.4f} {code} по курсу {rate:.2f} USD/{code}",
        "currency": code,
        "amount": amt,
        "rate": rate,
        "usd_cost": usd_cost,
        "balance_before": before,
        "balance_after": float(wallets[code]["balance"]),
    }

@log_action("SELL", verbose=True)
def sell(user_id: int, currency_code: str, amount: float) -> Dict:
    code = validate_currency_code(currency_code)
    get_currency(code)
    amt = validate_amount(amount)

    p = _ensure_portfolio(user_id)
    wallets: Dict[str, dict] = p.setdefault("wallets", {})
    if code not in wallets:
        raise ValueError(
    f"У вас нет кошелька '{code}'. Добавьте валюту: "
    f"она создаётся автоматически при первой покупке.")
    if amt > float(wallets[code]["balance"]):
        raise InsufficientFundsError(available=float(wallets[code]["balance"]),
                                     required=amt, code=code)

    rate, _ = _get_rate_or_raise(code, "USD")
    usd_revenue = amt * rate

    before = float(wallets[code]["balance"])
    wallets[code]["balance"] = before - amt
    usd_wallet = wallets.setdefault("USD", {"balance": 0.0})
    usd_wallet["balance"] = float(usd_wallet["balance"]) + usd_revenue

    _persist_portfolio(p)
    return {
        "message": f"Продажа выполнена: {amt:.4f} {code} по курсу {rate:.2f} USD/{code}",
        "currency": code,
        "amount": amt,
        "rate": rate,
        "usd_revenue": usd_revenue,
        "balance_before": before,
        "balance_after": float(wallets[code]["balance"]),
    }

def get_rate(from_code: str, to_code: str) -> Dict:
    from_code = validate_currency_code(from_code)
    to_code = validate_currency_code(to_code)
    # валидация известных кодов через currencies
    get_currency(from_code)
    get_currency(to_code)

    try:
        rate, updated_at = get_cached_rate(from_code, to_code)
    except KeyError:
        raise ApiRequestError(f"Курс {from_code}→{to_code} недоступен. Выполните 'update-rates'.")
    fresh = is_rates_fresh(updated_at)
    return {"from": from_code, "to": to_code, "rate": rate,
            "updated_at": updated_at, "fresh": fresh}

def show_portfolio(user_id: int, base: str = "USD") -> Tuple[str, float]:
    base = validate_currency_code(base)
    # валидировать базовую валюту
    get_currency(base)

    p = _ensure_portfolio(user_id)
    wallets: Dict[str, dict] = p.get("wallets", {})
    if not wallets:
        return ("Портфель пуст", 0.0)

    rates = load_rates()
    table = PrettyTable(["Currency", "Balance", f"→ {base}"])
    total = 0.0
    for code, w in wallets.items():
        bal = float(w.get("balance", 0.0))
        if code == base:
            conv = bal
        else:
            # попробуем взять курс (если нет — 0.0)
            pair = f"{code}_{base}"
            robj = rates.get("pairs", {}).get(pair)
            if robj:
                conv = bal * float(robj["rate"])
            else:
                # попытка обратного
                rpair = f"{base}_{code}"
                robj = rates.get("pairs", {}).get(rpair)
                if robj and float(robj["rate"]) != 0:
                    conv = bal / float(robj["rate"])
                else:
                    conv = 0.0
        total += conv
        table.add_row([code, f"{bal:.4f}", f"{conv:.2f} {base}"])

    return (f"{table}", total)
