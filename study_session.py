import threading
import time
from dataclasses import dataclass, field

from models.constants import KIND_DISTRACTION, KIND_POMODORO, KIND_READING
from models.errors import StorageError
from services.reading_service import ReadingTracker
from services.timer_service import PomodoroTimer


@dataclass(frozen=True)
class SessionEvent:
    kind: str
    data: dict = field(default_factory=dict)


class StudySession:
    def __init__(self, user, stats, timer=None, reader=None, clock=time.monotonic, flush_interval=15.0):
        self.user = user
        self.stats = stats
        self.timer = timer or PomodoroTimer(clock=clock)
        self.reader = reader or ReadingTracker(clock=clock)
        self._clock = clock
        self._flush_interval = flush_interval
        self._lock = threading.RLock()
        self._pending = {KIND_POMODORO: 0, KIND_READING: 0, KIND_DISTRACTION: 0}
        self._last_flush = clock()
        self._storage_error_reported = False
        self._closed = False
        self._goal_notified = self._already_reached_goal()

    def _already_reached_goal(self):
        try:
            return self.stats.today_study_seconds(self.user.id) >= self.user.daily_goal_min * 60
        except StorageError:
            return False

    def _collect(self):
        self._pending[KIND_POMODORO] += self.timer.pop_focus_seconds()
        effective, distraction = self.reader.pop_deltas()
        if not self.timer.is_focus_running():
            self._pending[KIND_READING] += effective
        self._pending[KIND_DISTRACTION] += distraction

    def tick(self):
        with self._lock:
            if self._closed:
                return []
            events = []
            timer_event = self.timer.poll()
            self._collect()
            if timer_event is not None:
                events.append(SessionEvent("timer_" + timer_event.kind, {
                    "minutes": timer_event.minutes,
                    "deep_focus": timer_event.deep_focus,
                    "next_mode": timer_event.next_mode,
                    "sessions": self.timer.completed_sessions,
                }))
            due = self._clock() - self._last_flush >= self._flush_interval
            if timer_event is not None or due:
                events.extend(self._flush_locked())
            if timer_event is not None and timer_event.kind == "focus_completed":
                events.extend(self._record_completed(timer_event))
            return events

    def flush(self):
        with self._lock:
            if self._closed:
                return []
            self._collect()
            return self._flush_locked()

    def close(self):
        with self._lock:
            if self._closed:
                return
            try:
                self._collect()
                self._write_pending()
            except StorageError:
                pass
            self._closed = True

    def set_daily_goal(self, minutes):
        with self._lock:
            self.stats.set_daily_goal(self.user, minutes)
            self._goal_notified = self._already_reached_goal()

    def _record_completed(self, timer_event):
        try:
            self.stats.record_completed_pomodoro(self.user.id, timer_event.minutes, timer_event.deep_focus)
        except StorageError:
            return self._storage_error_event()
        return []

    def _write_pending(self):
        for kind in list(self._pending):
            seconds = self._pending[kind]
            if seconds:
                self.stats.record_seconds(self.user.id, kind, seconds)
                self._pending[kind] = 0

    def _flush_locked(self):
        self._last_flush = self._clock()
        try:
            self._write_pending()
        except StorageError:
            return self._storage_error_event()
        self._storage_error_reported = False
        if not self._goal_notified:
            try:
                reached = self.stats.today_study_seconds(self.user.id) >= self.user.daily_goal_min * 60
            except StorageError:
                return []
            if reached:
                self._goal_notified = True
                return [SessionEvent("goal_reached")]
        return []

    def _storage_error_event(self):
        if self._storage_error_reported:
            return []
        self._storage_error_reported = True
        return [SessionEvent("storage_error")]
