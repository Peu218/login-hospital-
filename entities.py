from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from models.constants import DEFAULT_DAILY_GOAL_MIN, shift_for


@dataclass
class User:
    id: int
    name: str
    email: str
    goal: str = ""
    daily_goal_min: int = DEFAULT_DAILY_GOAL_MIN


@dataclass(frozen=True)
class UserCredentials:
    user: User
    salt: str
    password_hash: str
    iterations: int


@dataclass(frozen=True)
class ScheduleEntry:
    id: int
    user_id: int
    day: str
    subject: str
    start: str
    end: str

    @property
    def shift(self):
        return shift_for(self.start)

    @property
    def time_label(self):
        return f"{self.start}–{self.end}"


@dataclass(frozen=True)
class GenerationReport:
    created: int
    warnings: list = field(default_factory=list)


@dataclass(frozen=True)
class DayPoint:
    day: date
    minutes: float


@dataclass(frozen=True)
class StatsSummary:
    day: date
    pomodoro_sec: int
    reading_sec: int
    distraction_sec: int
    study_sec: int
    efficiency: Optional[float]
    completed_today: int
    completed_total: int
    goal_min: int
    goal_fraction: float
    history: list
    previous_average_min: Optional[float]
    has_history: bool
    has_data_today: bool
