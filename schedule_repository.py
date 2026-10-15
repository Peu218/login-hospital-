from models.entities import ScheduleEntry


def _to_entry(row):
    return ScheduleEntry(
        id=row["id"], user_id=row["user_id"], day=row["day"],
        subject=row["subject"], start=row["start_time"], end=row["end_time"],
    )


class ScheduleRepository:
    def __init__(self, db):
        self.db = db

    def list_for_user(self, user_id):
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM schedule_entries WHERE user_id = ? ORDER BY start_time, id", (user_id,)
            ).fetchall()
        return [_to_entry(r) for r in rows]

    def get(self, user_id, entry_id):
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT * FROM schedule_entries WHERE id = ? AND user_id = ?", (entry_id, user_id)
            ).fetchone()
        return _to_entry(row) if row else None

    def add(self, user_id, day, subject, start, end):
        with self.db.connection() as conn:
            cur = conn.execute(
                "INSERT INTO schedule_entries (user_id, day, subject, start_time, end_time) VALUES (?, ?, ?, ?, ?)",
                (user_id, day, subject, start, end),
            )
            row = conn.execute("SELECT * FROM schedule_entries WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _to_entry(row)

    def update(self, user_id, entry_id, day, subject, start, end):
        with self.db.connection() as conn:
            cur = conn.execute(
                "UPDATE schedule_entries SET day = ?, subject = ?, start_time = ?, end_time = ? "
                "WHERE id = ? AND user_id = ?",
                (day, subject, start, end, entry_id, user_id),
            )
            return cur.rowcount > 0

    def delete(self, user_id, entry_id):
        with self.db.connection() as conn:
            cur = conn.execute(
                "DELETE FROM schedule_entries WHERE id = ? AND user_id = ?", (entry_id, user_id)
            )
            return cur.rowcount > 0

    def clear(self, user_id):
        with self.db.connection() as conn:
            conn.execute("DELETE FROM schedule_entries WHERE user_id = ?", (user_id,))

    def replace(self, user_id, rows, keep_existing):
        with self.db.connection() as conn:
            if not keep_existing:
                conn.execute("DELETE FROM schedule_entries WHERE user_id = ?", (user_id,))
            conn.executemany(
                "INSERT INTO schedule_entries (user_id, day, subject, start_time, end_time) VALUES (?, ?, ?, ?, ?)",
                [(user_id, d, s, a, b) for d, s, a, b in rows],
            )
