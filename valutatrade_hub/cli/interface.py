from __future__ import annotations

import argparse
import shlex
from typing import Optional

from ..core.exceptions import ApiRequestError, CurrencyNotFoundError, InsufficientFundsError
from ..core.usecases import buy, get_rate, login, register, sell, show_portfolio
from ..logging_config import setup_logging
from ..parser_service.storage import read_rates_cache
from ..parser_service.updater import run_rates_update


class Session:
    def __init__(self) -> None:
        self.user_id: Optional[int] = None
        self.username: Optional[str] = None

    def is_logged_in(self) -> bool:
        return self.user_id is not None

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="", add_help=False)
    sub = parser.add_subparsers(dest="cmd")

    p_reg = sub.add_parser("register")
    p_reg.add_argument("--username", required=True)
    p_reg.add_argument("--password", required=True)

    p_log = sub.add_parser("login")
    p_log.add_argument("--username", required=True)
    p_log.add_argument("--password", required=True)

    p_show = sub.add_parser("show-portfolio")
    p_show.add_argument("--base", default="USD")

    p_buy = sub.add_parser("buy")
    p_buy.add_argument("--currency", required=True)
    p_buy.add_argument("--amount", required=True, type=float)

    p_sell = sub.add_parser("sell")
    p_sell.add_argument("--currency", required=True)
    p_sell.add_argument("--amount", required=True, type=float)

    p_rate = sub.add_parser("get-rate")
    p_rate.add_argument("--from", dest="from_", required=True)
    p_rate.add_argument("--to", dest="to_", required=True)

    p_update = sub.add_parser("update-rates")
    p_update.add_argument("--source", choices=["coingecko", "exchangerate", "all"], default="all")

    p_showrates = sub.add_parser("show-rates")
    p_showrates.add_argument("--currency", default=None)
    p_showrates.add_argument("--top", type=int, default=None)
    p_showrates.add_argument("--base", default="USD")

    sub.add_parser("help")
    sub.add_parser("exit")
    return parser

def run_cli() -> None:
    setup_logging()
    session = Session()
    parser = _build_parser()
    print("ValutaTrade Hub CLI. Введите команды (help для списка).")
    while True:
        try:
            line = input("vth> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nbye.")
            break
        if not line:
            continue
        try:
            ns = parser.parse_args(shlex.split(line))
        except SystemExit:
            continue
        cmd = getattr(ns, "cmd", None)
        if cmd == "help":
            print(
    "Доступные команды: register, login, show-portfolio, buy, sell, get-rate, "
    "update-rates, show-rates, exit")
            continue
        if cmd == "exit":
            print("bye.")
            break
        try:
            if cmd == "register":
                out = register(ns.username, ns.password)
                print(
    f"Пользователь '{out['username']}' зарегистрирован (id={out['user_id']}). "
    f"Войдите: login --username {out['username']} --password ****")
            elif cmd == "login":
                out = login(ns.username, ns.password)
                session.user_id = out["user_id"]
                session.username = out["username"]
                print(f"Вы вошли как '{session.username}'")
            elif cmd == "show-portfolio":
                if not session.is_logged_in():
                    print("Сначала выполните login")
                else:
                    table, total = show_portfolio(session.user_id, base=ns.base)
                    print(f"Портфель пользователя '{session.username}' (база: {ns.base}):")
                    print(table)
                    print("-"*33)
                    print(f"ИТОГО: {total:,.2f} {ns.base}")
            elif cmd == "buy":
                if not session.is_logged_in():
                    print("Сначала выполните login")
                else:
                    out = buy(user_id=session.user_id, currency_code=ns.currency, amount=ns.amount)
                    print(out["message"])
                    print(
    f"- {ns.currency}: было {out['balance_before']:.4f} "
    f"→ стало {out['balance_after']:.4f}")
                    print(f"Оценочная стоимость покупки: {out['usd_cost']:.2f} USD")
            elif cmd == "sell":
                if not session.is_logged_in():
                    print("Сначала выполните login")
                else:
                    out = sell(user_id=session.user_id, currency_code=ns.currency, amount=ns.amount)
                    print(out["message"])
                    print(
    f"- {ns.currency}: было {out['balance_before']:.4f} "
    f"→ стало {out['balance_after']:.4f}")
                    print(f"Оценочная выручка: {out['usd_revenue']:.2f} USD")
            elif cmd == "get-rate":
                out = get_rate(ns.from_, ns.to_)
                fresh = "свежий" if out["fresh"] else "устарел"
                print(
    f"Курс {out['from']}→{out['to']}: {out['rate']:.8f} "
    f"(обновлено: {out['updated_at'] or 'n/a'}, статус кэша: {fresh})")
                if not out["fresh"]:
                    print("Подсказка: выполните 'update-rates'")
            elif cmd == "update-rates":
                count, last_refresh, errors = run_rates_update(source=ns.source)
                if errors:
                    print(f"Update completed with errors: {errors}")
                print(
    f"Update successful. Total rates updated: {count}. "
    f"Last refresh: {last_refresh}")
            elif cmd == "show-rates":
                cache = read_rates_cache()
                pairs = cache.get("pairs", {})
                if not pairs:
                    print(
    "Локальный кеш курсов пуст. Выполните 'update-rates', "
    "чтобы загрузить данные.")
                    continue
                # Фильтрация
                items = [(k, v["rate"]) for k, v in pairs.items()]
                if ns.currency:
                    code = ns.currency.strip().upper()
                    items = [(k, v) for (k, v) in items if k.startswith(code + "_")]
                    if not items:
                        print(f"Курс для '{code}' не найден в кеше.")
                        continue
                # Сортировка
                items.sort(key=lambda kv: kv[0])
                if ns.top is not None:
                    # взять top по убыванию курса
                    items.sort(key=lambda kv: kv[1], reverse=True)
                    items = items[: ns.top]
                print(f"Rates from cache (updated at {cache.get('last_refresh','n/a')}):")
                for k, v in items:
                    print(f"- {k}: {v}")
            else:
                print("Неизвестная команда. help — для списка команд.")
        except (ValueError, CurrencyNotFoundError, InsufficientFundsError, ApiRequestError) as e:
            print(e)
        except Exception as e:
            print(f"Неожиданная ошибка: {e}")
