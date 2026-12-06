"""Mesures légères de performance CPU pour HORROR ENGINE."""
from __future__ import annotations

from collections import deque
import statistics
import threading
import time
import tracemalloc


class EngineMetrics:
    """Collecteur borné de durées et compteurs, sans dépendance graphique."""

    def __init__(self, capacity: int = 240) -> None:
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 2:
            raise ValueError("capacity doit être un entier supérieur ou égal à 2.")
        self._capacity = capacity
        self._samples = {
            "frame_ms": deque(maxlen=capacity),
            "update_ms": deque(maxlen=capacity),
            "render_ms": deque(maxlen=capacity),
        }
        self._counters: dict[str, int] = {}
        self._gauges: dict[str, float] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _finite_nonnegative(value: float, label: str) -> float:
        result = float(value)
        if result < 0 or result != result or result == float("inf"):
            raise ValueError(f"{label} doit être un nombre fini positif ou nul.")
        return result

    def record(self, name: str, milliseconds: float) -> None:
        if name not in self._samples:
            raise KeyError(f"Métrique inconnue : {name}")
        value = self._finite_nonnegative(milliseconds, name)
        with self._lock:
            self._samples[name].append(value)

    def increment(self, name: str, amount: int = 1) -> None:
        if not name or not isinstance(amount, int) or isinstance(amount, bool) or amount < 0:
            raise ValueError("Le compteur et son incrément doivent être valides.")
        with self._lock:
            self._counters[name] = self._counters.get(name, 0) + amount

    def set_gauge(self, name: str, value: float) -> None:
        if not name:
            raise ValueError("Le nom de jauge est obligatoire.")
        result = self._finite_nonnegative(value, name)
        with self._lock:
            self._gauges[name] = result

    @staticmethod
    def _percentile(values: list[float], percentile: float) -> float:
        if not values:
            return 0.0
        ordered = sorted(values)
        index = max(0, min(len(ordered) - 1, int(round((len(ordered) - 1) * percentile))))
        return ordered[index]

    def snapshot(self) -> dict:
        with self._lock:
            samples = {key: list(values) for key, values in self._samples.items()}
            counters = dict(self._counters)
            gauges = dict(self._gauges)
        result = {}
        for name, values in samples.items():
            result[name] = {
                "samples": len(values),
                "average": statistics.fmean(values) if values else 0.0,
                "median": statistics.median(values) if values else 0.0,
                "p95": self._percentile(values, 0.95),
                "max": max(values, default=0.0),
            }
        result["counters"] = counters
        result["gauges"] = gauges
        result["python_memory_bytes"] = (
            tracemalloc.get_traced_memory()[0] if tracemalloc.is_tracing() else None
        )
        return result

    def reset(self) -> None:
        with self._lock:
            for values in self._samples.values():
                values.clear()
            self._counters.clear()
            self._gauges.clear()
