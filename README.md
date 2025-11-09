# ValutaTrade Hub (finalproject_Bolotniy_M25_555)

Полноценное консольное приложение (CLI) + Parser Service для симуляции валютного кошелька.
Сделано под Poetry, с Makefile и раздельными слоями.

## Установка
```bash
cd finalproject_Bolotniy_M25_555
python3 -m pip install --upgrade pip
pip install poetry
make install
```

## Запуск
```bash
make project
# откроется CLI-оболочка с приглашением vth>
# пример сценария:
#   register --username alice --password 1234
#   login --username alice --password 1234
#   show-portfolio
#   update-rates
#   get-rate --from BTC --to USD
#   buy --currency BTC --amount 0.01
#   sell --currency BTC --amount 0.005
#   show-rates --top 2
```

## Ключ для ExchangeRate-API
Создайте переменную окружения:
```bash
export EXCHANGERATE_API_KEY="356556b6df938c44d1b31a8c"
```

## Структура
- `valutatrade_hub/core` — модели, исключения, валюта, usecases
- `valutatrade_hub/infra` — синглтоны SettingsLoader и DatabaseManager
- `valutatrade_hub/parser_service` — конфиг, клиенты API, обновлятор, хранилище, планировщик
- `valutatrade_hub/cli` — командный интерфейс (парсинг строк через `shlex` + `argparse`)
- `data/` — JSON-хранилище пользователи/портфели/курсы

## Логи
- `logs/actions.log` — доменные операции (BUY/SELL/REGISTER/LOGIN), ротация по размеру

## Lint
```bash
make lint
```

## Примечания
- `get-rate` учитывает TTL из настроек. Если кэш устарел — получите понятное сообщение и предложение запустить `update-rates`.
- Parser Service может быть вызван вручную `update-rates`, либо (опционально) запущен планировщиком.
