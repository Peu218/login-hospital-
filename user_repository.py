import sqlite3
from datetime import datetime

from models.entities import User, UserCredentials
from models.errors import DuplicateEmailError, NotFoundError


def _to_user(row):
    return User(
        id=row["id"], name=row["name"], email=row["email"],
        goal=row["goal"], daily_goal_min=row["daily_goal_min"],
    )


class UserRepository:
    def __init__(self, db):
        self.db = db

    def create(self, name, email, goal, salt, password_hash, iterations, created_at=None):
        created = created_at or datetime.now().isoformat(timespec="seconds")
        try:
            with self.db.connection() as conn:
                cur = conn.execute(
                    "INSERT INTO users (email, name, goal, salt, password_hash, iterations, created_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (email, name, goal, salt, password_hash, iterations, created),
                )
                row = conn.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
        except sqlite3.IntegrityError as exc:
            raise DuplicateEmailError("Este e-mail já está cadastrado. Use 'Entrar'.") from exc
        return _to_user(row)

    def get_credentials(self, email):
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if row is None:
            return None
        return UserCredentials(
            user=_to_user(row), salt=row["salt"],
            password_hash=row["password_hash"], iterations=row["iterations"],
        )

    def get(self, user_id):
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            raise NotFoundError("Usuário não encontrado.")
        return _to_user(row)

    def count(self):
        with self.db.connection() as conn:
            return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    def update_password(self, user_id, salt, password_hash, iterations):
        with self.db.connection() as conn:
            conn.execute(
                "UPDATE users SET salt = ?, password_hash = ?, iterations = ? WHERE id = ?",
                (salt, password_hash, iterations, user_id),
            )

    def set_daily_goal(self, user_id, minutes):
        with self.db.connection() as conn:
            conn.execute("UPDATE users SET daily_goal_min = ? WHERE id = ?", (minutes, user_id))
