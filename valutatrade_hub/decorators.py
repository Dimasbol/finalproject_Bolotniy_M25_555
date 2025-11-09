from __future__ import annotations

import functools
import logging
from typing import Any, Callable, Optional

from .infra.database import DatabaseManager

logger = logging.getLogger(__name__)

def _username_from_user_id(user_id: Optional[int]) -> str:
    if user_id is None:
        return "anonymous"
    db = DatabaseManager()
    users = db.read_json("data/users.json") or []
    for u in users:
        if u.get("user_id") == user_id:
            return u.get("username", f"user#{user_id}")
    return f"user#{user_id}"

def log_action(
    action: str,
    verbose: bool = False,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """
    Декоратор для логирования доменных операций
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            user_id = kwargs.get("user_id")
            username = kwargs.get("username")
            if username is None and (user_id is not None):
                username = _username_from_user_id(user_id)

            try:
                result = func(*args, **kwargs)
                info = {
                    "action": action,
                    "username": username or "anonymous",
                    "result": "OK",
                }
                if verbose and isinstance(result, dict):
                    info["details"] = {k: v for k, v in result.items() if k != "secret"}
                logger.info("%s", info)
                return result
            except Exception as e:
                info = {
                    "action": action,
                    "username": username or "anonymous",
                    "result": "ERROR",
                    "error_type": type(e).__name__,
                    "error_message": str(e),
                }
                logger.error("%s", info)
                raise
        return wrapper
    return decorator
