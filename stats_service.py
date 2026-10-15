from datetime import date, datetime, timedelta

from models.constants import (
    KIND_DISTRACTION, KIND_POMODORO, KIND_READING, KINDS,
    MAX_DAILY_GOAL_MIN, MIN_DAILY_GOAL_MIN,
)
from models.entities import DayPoint, StatsSummary
from models.errors import ValidationError


def compute_efficiency(study_seconds, distraction_seconds):
    total = study_seconds + distraction_seconds
    if total <= 0:
        return None
    return study_seconds / total


class StatsService:
    def __init__(self, log_repo, users_repo, today=date.today, now=datetime.now):
        self.log = log_repo
        self.users = users_repo
        self._today = today
        self._now = now

    def record_seconds(self, user_id, kind, seconds, day=None):
        if kind not in KINDS:
            raise ValidationError("Tipo de registro inválido.")
        if not isinstance(seconds, int) or seconds < 0:
            raise ValidationError("A quantidade de segundos deve ser um inteiro não negativo.")
        if seconds == 0:
            return
        self.log.add_seconds(user_id, (day or self._today()).isoformat(), kind, seconds)

    def record_completed_pomodoro(self, user_id, minutes, deep_focus=False):
        if not isinstance(minutes, int) or minutes <= 0:
            raise ValidationError("A duração do pomodoro deve ser positiva.")
        moment = self._now()
        self.log.add_completed(user_id, moment.date().isoformat(), moment.isoformat(timespec="seconds"), minutes, deep_focus)

    def today_study_seconds(self, user_id):
        today = self._today().isoformat()
        totals = self.log.totals_between(user_id, today, today).get(today, {})
        return totals.get(KIND_POMODORO, 0) + totals.get(KIND_READING, 0)

    def completed_today(self, user_id):
        return self.log.completed_count(user_id, self._today().isoformat())

    def set_daily_goal(self, user, minutes):
        if not isinstance(minutes, int) or not MIN_DAILY_GOAL_MIN <= minutes <= MAX_DAILY_GOAL_MIN:
            raise ValidationError(f"A meta diária deve ficar entre {MIN_DAILY_GOAL_MIN} e {MAX_DAILY_GOAL_MIN} minutos.")
        self.users.set_daily_goal(user.id, minutes)
        user.daily_goal_min = minutes

    def summary(self, user_id, goal_min, today=None):
        today = today or self._today()
        first = today - timedelta(days=6)
        per_day = self.log.totals_between(user_id, first.isoformat(), today.isoformat())

        def study_of(day):
            t = per_day.get(day.isoformat(), {})
            return t.get(KIND_POMODORO, 0) + t.get(KIND_READING, 0)

        t_today = per_day.get(today.isoformat(), {})
        pomodoro = t_today.get(KIND_POMODORO, 0)
        reading = t_today.get(KIND_READING, 0)
        distraction = t_today.get(KIND_DISTRACTION, 0)
        study = pomodoro + reading

        days = [first + timedelta(days=i) for i in range(7)]
        history = [DayPoint(d, study_of(d) / 60) for d in days]
        previous = [p.minutes for p in history[:-1] if p.minutes > 0]
        goal_seconds = goal_min * 60
        return StatsSummary(
            day=today,
            pomodoro_sec=pomodoro,
            reading_sec=reading,
            distraction_sec=distraction,
            study_sec=study,
            efficiency=compute_efficiency(study, distraction),
            completed_today=self.log.completed_count(user_id, today.isoformat()),
            completed_total=self.log.completed_count(user_id),
            goal_min=goal_min,
            goal_fraction=min(1.0, study / goal_seconds) if goal_seconds else 0.0,
            history=history,
            previous_average_min=(sum(previous) / len(previous)) if previous else None,
            has_history=bool(previous),
            has_data_today=(study + distraction) > 0,
        )
