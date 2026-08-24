from __future__ import annotations

from threading import Lock
from typing import Any


class CacheService:
    def __init__(self):
        self._store: dict[str, Any] = {}
        self._lock = Lock()

    def get(self, key: str):
        with self._lock:
            return self._store.get(key)

    def set(self, key: str, value: Any):
        with self._lock:
            self._store[key] = value

    def clear(self):
        with self._lock:
            self._store.clear()

    def get_or_set(self, key: str, factory):
        cached = self.get(key)
        if cached is not None:
            return cached
        value = factory()
        self.set(key, value)
        return value
