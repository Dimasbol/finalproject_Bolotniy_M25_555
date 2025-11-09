from __future__ import annotations

import os
from typing import Any, Optional


class SettingsLoader:
    """
    Singleton настроек приложения.
    Использует __new__ для простоты и читаемости.
    """
    _instance: Optional["SettingsLoader"] = None

    def __new__(cls) -> "SettingsLoader":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self) -> None:
        # Базовые значения по умолчани
        self._settings = {
            "DATA_DIR": "data",
            "USERS_PATH": "data/users.json",
            "PORTFOLIOS_PATH": "data/portfolios.json",
            "RATES_PATH": "data/rates.json",
            "EXCHANGE_HISTORY_PATH": "data/exchange_rates.json",
            "RATES_TTL_SECONDS": 300,  # 5 минут
            "DEFAULT_BASE": "USD",
            "LOG_LEVEL": "INFO",
        }
        pyproject = "pyproject.toml"
        if os.path.exists(pyproject):
            try:
                import tomllib
                with open(pyproject, "rb") as f:
                    content = tomllib.load(f)
                val = content.get("tool", {}).get("valutatrade", {})
                if isinstance(val, dict):
                    self._settings.update(val)
            except Exception:
                pass

        # ENV-переопределения
        for key in list(self._settings.keys()):
            env_val = os.getenv(f"VTH_{key}")
            if env_val is not None:
                # Попытка интерпретации чисел/булей
                if env_val.isdigit():
                    self._settings[key] = int(env_val)
                elif env_val.lower() in {"true", "false"}:
                    self._settings[key] = env_val.lower() == "true"
                else:
                    self._settings[key] = env_val

    def get(self, key: str, default: Any = None) -> Any:
        return self._settings.get(key, default)

    def reload(self) -> None:
        """Перезагрузка настроек (по желанию можно расширить)."""
        self._init()
