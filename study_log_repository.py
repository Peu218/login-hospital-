class StudyLogRepository:
    def __init__(self, db):
        self.db = db

    def add_seconds(self, user_id, day, kind, seconds):
        with self.db.connection() as conn:
            conn.execute(
                "INSERT INTO daily_totals (user_id, day, kind, seconds) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(user_id, day, kind) DO UPDATE SET seconds = seconds + excluded.seconds",
                (user_id, day, kind, seconds),
            )

    def add_completed(self, user_id, day, completed_at, minutes, deep_focus):
        with self.db.connection() as conn:
            conn.execute(
                "INSERT INTO completed_pomodoros (user_id, day, completed_at, minutes, deep_focus) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, day, completed_at, minutes, 1 if deep_focus else 0),
            )

    def totals_between(self, user_id, first_day, last_day):
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT day, kind, seconds FROM daily_totals WHERE user_id = ? AND day BETWEEN ? AND ?",
                (user_id, first_day, last_day),
            ).fetchall()
        result = {}
        for row in rows:
            result.setdefault(row["day"], {})[row["kind"]] = row["seconds"]
        return result

    def completed_count(self, user_id, day=None):
        with self.db.connection() as conn:
            if day is None:
                row = conn.execute(
                    "SELECT COUNT(*) FROM completed_pomodoros WHERE user_id = ?", (user_id,)
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT COUNT(*) FROM completed_pomodoros WHERE user_id = ? AND day = ?", (user_id, day)
                ).fetchone()
        return row[0]
