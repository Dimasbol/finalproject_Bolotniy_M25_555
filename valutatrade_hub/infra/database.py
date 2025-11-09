from __future__ import annotations

import json
import os
import tempfile
from typing import Any, Optional


class DatabaseManager:
    """
    Простейшая абстракция над JSON-хранилищем с атомарной записью.
    Singleton через __new__ для единообразной конфигурации/кэша.
    """
    _instance: Optional["DatabaseManager"] = None

    def __new__(cls) -> "DatabaseManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @staticmethod
    def _ensure_dir(path: str) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    def read_json(self, path: str) -> Any:
        self._ensure_dir(path)
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return None

    def write_json(self, path: str, data: Any) -> None:
        self._ensure_dir(path)
        dirpath = os.path.dirname(os.path.abspath(path))
        fd, tmp_path = tempfile.mkstemp(prefix=".tmp_", dir=dirpath)
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            json.dump(data, tmp_file, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
