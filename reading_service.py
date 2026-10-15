import threading
import time
from dataclasses import dataclass
from typing import Optional

from models.errors import TimerStateError, ValidationError

IDLE = "idle"
READING = "reading"
DISTRACTED = "distracted"

WPM_MIN, WPM_MAX = 50, 1000


def estimate_reading_seconds(text, wpm=200):
    if not isinstance(wpm, int) or not WPM_MIN <= wpm <= WPM_MAX:
        raise ValidationError(f"A velocidade de leitura deve ficar entre {WPM_MIN} e {WPM_MAX} palavras por minuto.")
    words = len(str(text or "").split())
    return round(words / wpm * 60)


def count_words(text):
    return len(str(text or "").split())


@dataclass(frozen=True)
class ReadingSummary:
    effective: int
    distraction: int
    efficiency: Optional[float]


class ReadingTracker:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._lock = threading.RLock()
        self._state = IDLE
        self._effective = 0.0
        self._distraction = 0.0
        self._unflushed_eff = 0.0
        self._unflushed_dist = 0.0
        self._last = 0.0

    @property
    def state(self):
        return self._state

    def _accrue(self):
        now = self._clock()
        delta = max(0.0, now - self._last)
        if self._state == READING:
            self._effective += delta
            self._unflushed_eff += delta
        elif self._state == DISTRACTED:
            self._distraction += delta
            self._unflushed_dist += delta
        self._last = now

    def start(self):
        with self._lock:
            if self._state == READING:
                return False
            self._accrue()
            if self._state == IDLE:
                self._effective = self._distraction = 0.0
            self._state = READING
            self._last = self._clock()
            return True

    def distract(self):
        with self._lock:
            if self._state != READING:
                raise TimerStateError("Só é possível registrar distração durante a leitura.")
            self._accrue()
            self._state = DISTRACTED

    def stop(self):
        with self._lock:
            if self._state == IDLE:
                return None
            self._accrue()
            summary = self._summary()
            self._state = IDLE
            return summary

    def _summary(self):
        eff, dist = int(self._effective), int(self._distraction)
        total = eff + dist
        return ReadingSummary(eff, dist, (eff / total) if total else None)

    def snapshot(self):
        with self._lock:
            self._accrue()
            return self._summary()

    def pop_deltas(self):
        with self._lock:
            self._accrue()
            eff, dist = int(self._unflushed_eff), int(self._unflushed_dist)
            self._unflushed_eff -= eff
            self._unflushed_dist -= dist
            return eff, dist
