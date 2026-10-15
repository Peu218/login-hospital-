from models.constants import AUTO_SHIFTS, DAYS, DEFAULT_SUBJECTS, SLOTS
from models.entities import GenerationReport
from models.errors import NotFoundError, ScheduleConflictError, ValidationError
from models.validation import clean_text, normalize_time, time_to_minutes, validate_subject

MAX_AUTO_SUBJECTS = 20


def overlaps(start_a, end_a, start_b, end_b):
    return start_a < end_b and start_b < end_a


class ScheduleService:
    def __init__(self, repo):
        self.repo = repo

    def list_by_day(self, user_id):
        result = {day: [] for day in DAYS}
        for entry in self.repo.list_for_user(user_id):
            if entry.day in result:
                result[entry.day].append(entry)
        return result

    def add(self, user_id, day, subject, start, end):
        day, subject, start, end = self._validate(day, subject, start, end)
        self._ensure_free(user_id, day, start, end, ignore_id=None)
        return self.repo.add(user_id, day, subject, start, end)

    def update(self, user_id, entry_id, day, subject, start, end):
        if self.repo.get(user_id, entry_id) is None:
            raise NotFoundError("Registro não encontrado.")
        day, subject, start, end = self._validate(day, subject, start, end)
        self._ensure_free(user_id, day, start, end, ignore_id=entry_id)
        self.repo.update(user_id, entry_id, day, subject, start, end)
        return self.repo.get(user_id, entry_id)

    def delete(self, user_id, entry_id):
        if not self.repo.delete(user_id, entry_id):
            raise NotFoundError("Registro não encontrado.")

    def clear(self, user_id):
        self.repo.clear(user_id)

    def count(self, user_id):
        return len(self.repo.list_for_user(user_id))

    def generate(self, user_id, subjects, shift_choice, replace=False):
        if shift_choice not in AUTO_SHIFTS:
            raise ValidationError("Escolha um turno válido.")
        cleaned = []
        for raw in subjects or []:
            subject = clean_text(raw)
            if subject and len(subject) <= 60 and subject.lower() not in (s.lower() for s in cleaned):
                cleaned.append(subject)
        cleaned = (cleaned or list(DEFAULT_SUBJECTS))[:MAX_AUTO_SUBJECTS]

        existing = [] if replace else self.repo.list_for_user(user_id)
        occupied = [(e.day, time_to_minutes(e.start), time_to_minutes(e.end)) for e in existing]
        primary, all_slots = self._slots(shift_choice)
        new_rows, warnings = [], []

        def place(day, subject, block):
            preferred = primary[block % len(primary)]
            for start, end in [preferred] + [s for s in all_slots if s != preferred]:
                a, b = time_to_minutes(start), time_to_minutes(end)
                if not any(d == day and overlaps(a, b, x, y) for d, x, y in occupied):
                    occupied.append((day, a, b))
                    new_rows.append((day, subject, start, end))
                    return
            warnings.append(f"{day}: sem horário livre no turno escolhido para '{subject}'.")

        n = len(cleaned)
        for i, day in enumerate(DAYS[:5]):
            for block in range(2):
                place(day, cleaned[(i * 2 + block) % n], block)
        place("Sábado", f"{cleaned[0]} (reforço)", 0)
        place("Sábado", "Resolução de questões / simulado", 1)
        place("Domingo", "Revisão semanal dos erros", 0)

        self.repo.replace(user_id, new_rows, keep_existing=not replace)
        return GenerationReport(created=len(new_rows), warnings=warnings)

    @staticmethod
    def _slots(choice):
        if choice == "Tarde + Noite":
            primary = [SLOTS["Tarde"][0], SLOTS["Noite"][0]]
            return primary, primary + [SLOTS["Tarde"][1], SLOTS["Noite"][1]]
        primary = list(SLOTS[choice])
        return primary, primary

    @staticmethod
    def _validate(day, subject, start, end):
        if day not in DAYS:
            raise ValidationError("Escolha um dia da semana válido.")
        subject = validate_subject(subject)
        start, end = normalize_time(start), normalize_time(end)
        if time_to_minutes(end) <= time_to_minutes(start):
            raise ValidationError("O horário de término precisa ser depois do início.")
        return day, subject, start, end

    def _ensure_free(self, user_id, day, start, end, ignore_id):
        a, b = time_to_minutes(start), time_to_minutes(end)
        for entry in self.repo.list_for_user(user_id):
            if entry.day != day or entry.id == ignore_id:
                continue
            if overlaps(a, b, time_to_minutes(entry.start), time_to_minutes(entry.end)):
                raise ScheduleConflictError(
                    f"Conflito de horário com '{entry.subject}' ({entry.start}–{entry.end}) na {day}."
                )
