import threading
import time
from dataclasses import dataclass

from models.constants import MODE_FOCUS, MODE_LONG, MODE_SHORT
from models.errors import DeepFocusLockedError, TimerStateError

IDLE = "idle"
RUNNING = "running"
PAUSED = "paused"

FOCUS_MIN, FOCUS_MAX = 1, 180


@dataclass(frozen=True)
class TimerEvent:
    kind: str
    minutes: int
    deep_focus: bool
    next_mode: str


class PomodoroTimer:
    def __init__(self, clock=time.monotonic, focus_minutes=25, short_break=5, long_break=15, long_break_every=4):
        self._clock = clock
        self._lock = threading.RLock()
        self.focus_minutes = focus_minutes
        self.short_break = short_break
        self.long_break = long_break
        self.long_break_every = long_break_every
        self._mode = MODE_FOCUS
        self._state = IDLE
        self._deep = False
        self._remaining = float(self._total_for(MODE_FOCUS))
        self._deadline = 0.0
        self._last = 0.0
        self._unflushed = 0.0
        self.completed_sessions = 0

    def _total_for(self, mode):
        minutes = {MODE_FOCUS: self.focus_minutes, MODE_SHORT: self.short_break, MODE_LONG: self.long_break}[mode]
        return minutes * 60

    @property
    def mode(self):
        return self._mode

    @property
    def state(self):
        return self._state

    @property
    def deep_focus(self):
        return self._deep

    @property
    def total_seconds(self):
        return self._total_for(self._mode)

    def is_running(self):
        return self._state == RUNNING

    def is_focus_running(self):
        return self._state == RUNNING and self._mode == MODE_FOCUS

    def is_deep_locked(self):
        return self._state == RUNNING and self._deep

    def remaining(self):
        with self._lock:
            if self._state == RUNNING:
                return max(0.0, self._deadline - self._clock())
            return self._remaining

    def start(self):
        with self._lock:
            if self._state == RUNNING:
                return False
            now = self._clock()
            if self._remaining <= 0:
                self._remaining = float(self.total_seconds)
            self._deadline = now + self._remaining
            self._last = now
            self._state = RUNNING
            return True

    def pause(self):
        with self._lock:
            if self._state != RUNNING:
                return False
            if self._deep:
                raise DeepFocusLockedError("Deep Focus ativo: não é possível pausar até o fim.")
            now = self._clock()
            self._accrue(now)
            self._remaining = max(0.0, self._deadline - now)
            self._state = PAUSED
            return True

    def reset(self):
        with self._lock:
            if self._state == RUNNING and self._deep:
                raise DeepFocusLockedError("Deep Focus ativo: não é possível reiniciar até o fim.")
            if self._state == RUNNING:
                self._accrue(self._clock())
            self._state = IDLE
            self._deep = False
            self._remaining = float(self.total_seconds)

    def set_mode(self, mode):
        with self._lock:
            if self._state == RUNNING:
                raise DeepFocusLockedError("Deep Focus ativo.") if self._deep else TimerStateError(
                    "Pause ou reinicie o cronômetro antes de trocar de modo."
                )
            if mode not in (MODE_FOCUS, MODE_SHORT, MODE_LONG):
                raise TimerStateError("Modo inválido.")
            self._mode = mode
            self._state = IDLE
            self._remaining = float(self.total_seconds)

    def set_focus_minutes(self, minutes):
        with self._lock:
            if self._state == RUNNING:
                raise TimerStateError("Pause ou reinicie o cronômetro antes de mudar a duração.")
            if not isinstance(minutes, int) or not FOCUS_MIN <= minutes <= FOCUS_MAX:
                raise TimerStateError(f"A duração do foco deve ficar entre {FOCUS_MIN} e {FOCUS_MAX} minutos.")
            self.focus_minutes = minutes
            if self._mode == MODE_FOCUS:
                self._state = IDLE
                self._remaining = float(self.total_seconds)

    def activate_deep_focus(self):
        with self._lock:
            if self._state == RUNNING and self._mode != MODE_FOCUS:
                raise TimerStateError("O Deep Focus só pode ser ativado em um bloco de foco.")
            if self._state != RUNNING and self._mode != MODE_FOCUS:
                self._mode = MODE_FOCUS
                self._state = IDLE
                self._remaining = float(self.total_seconds)
            self._deep = True
            self.start()

    def deactivate_deep_focus(self):
        with self._lock:
            if self._state == RUNNING and self._deep:
                raise DeepFocusLockedError("Deep Focus ativo: aguarde o fim do cronômetro.")
            self._deep = False

    def poll(self):
        with self._lock:
            if self._state != RUNNING:
                return None
            now = self._clock()
            self._accrue(now)
            if now < self._deadline:
                return None
            return self._complete()

    def pop_focus_seconds(self):
        with self._lock:
            if self._state == RUNNING:
                self._accrue(self._clock())
            whole = int(self._unflushed)
            self._unflushed -= whole
            return whole

    def _accrue(self, now):
        if self._state != RUNNING:
            return
        effective = min(now, self._deadline)
        delta = max(0.0, effective - self._last)
        if self._mode == MODE_FOCUS:
            self._unflushed += delta
        self._last = effective

    def _complete(self):
        finished_mode = self._mode
        minutes = self.total_seconds // 60
        deep = self._deep
        self._state = IDLE
        self._deep = False
        if finished_mode == MODE_FOCUS:
            self.completed_sessions += 1
            next_mode = MODE_LONG if self.completed_sessions % self.long_break_every == 0 else MODE_SHORT
            kind = "focus_completed"
        else:
            next_mode = MODE_FOCUS
            kind = "break_completed"
        self._mode = next_mode
        self._remaining = float(self.total_seconds)
        return TimerEvent(kind=kind, minutes=minutes, deep_focus=deep, next_mode=next_mode)
