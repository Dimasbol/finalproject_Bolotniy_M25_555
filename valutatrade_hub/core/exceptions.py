class InsufficientFundsError(Exception):
    def __init__(self, available: float, required: float, code: str) -> None:
        super().__init__(
                f"Недостаточно средств: доступно {available:.4f} {code}, "
                f"требуется {required:.4f} {code}"
        )
        self.available = available
        self.required = required
        self.code = code

class CurrencyNotFoundError(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(f"Неизвестная валюта '{code}'")
        self.code = code

class ApiRequestError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(f"Ошибка при обращении к внешнему API: {reason}")
        self.reason = reason
