from __future__ import annotations

import time
from typing import Callable

from .updater import run_rates_update


def run_scheduler(
    interval_seconds: int = 300,
    stop_condition: Callable[[], bool] | None = None,
) -> None:
    """
    Простейший планировщик: раз в interval_seconds обновляет курсы.
    stop_condition() -> True для остановки (опционально).
    """
    print(f"[scheduler] starting, every {interval_seconds} seconds... (Ctrl+C to stop)")
    try:
        while True:
            count, last, errors = run_rates_update("all")
            if errors:
                print(f"[scheduler] update completed with errors: {errors}")
            else:
                print(f"[scheduler] updated {count} pairs at {last}")
            if stop_condition and stop_condition():
                print("[scheduler] stop condition triggered, exiting.")
                break
            time.sleep(interval_seconds)
    except KeyboardInterrupt:
        print("\n[scheduler] stopped.")
