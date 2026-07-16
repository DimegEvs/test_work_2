import json
import time
from pathlib import Path

from app.config import settings


class RateLimiter:
    """
    File-based rate limiter.

    Хранит временные метки запросов в JSON-файле по ключу (IP).
    Окно скользящее: считаются только запросы за последние window_seconds.
    """

    def __init__(
        self,
        max_requests: int = settings.rate_limit_max_requests,
        window_seconds: int = settings.rate_limit_window_seconds,
        storage_dir: Path = settings.rate_limit_path,
    ) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._storage_dir = storage_dir
        self._storage_dir.mkdir(parents=True, exist_ok=True)

    def _get_file_path(self, key: str) -> Path:
        safe_key = key.replace(":", "_").replace("/", "_")
        return self._storage_dir / f"{safe_key}.json"

    def check(self, key: str) -> bool:
        """
        Проверка и регистрация запроса по ключу.

        Args:
            key: Идентификатор клиента (обычно IP).

        Returns:
            True если запрос разрешён, False если лимит превышен.
        """
        file_path = self._get_file_path(key)
        now = time.time()
        cutoff = now - self._window_seconds

        timestamps: list[float] = []
        if file_path.exists():
            try:
                timestamps = json.loads(file_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, ValueError):
                timestamps = []

        timestamps = [t for t in timestamps if t > cutoff]

        if len(timestamps) >= self._max_requests:
            return False

        timestamps.append(now)
        file_path.write_text(json.dumps(timestamps), encoding="utf-8")
        return True
