import json
import os
import time
from contextlib import contextmanager
from pathlib import Path

if os.name == "nt":
    import msvcrt

    @contextmanager
    def _file_lock(lock_path: Path):
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with open(lock_path, "a") as f:
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)

else:
    import fcntl

    @contextmanager
    def _file_lock(lock_path: Path):
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with open(lock_path, "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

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
        file_path = self._get_file_path(key)
        lock_path = file_path.with_suffix(file_path.suffix + ".lock")
        now = time.time()
        cutoff = now - self._window_seconds

        with _file_lock(lock_path):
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
