import hashlib
import math
import secrets
import threading
import time

from config import PASSWORD_ITERATIONS
from models.errors import AuthenticationError, RateLimitError, StorageError
from models.validation import (
    normalize_email, validate_email, validate_goal, validate_name, validate_password,
)

GENERIC_LOGIN_ERROR = "E-mail ou senha incorretos."


class PasswordHasher:
    def __init__(self, iterations=PASSWORD_ITERATIONS):
        self.iterations = iterations

    def hash(self, password, iterations=None):
        iterations = iterations or self.iterations
        salt = secrets.token_hex(16)
        return salt, self.derive(password, salt, iterations), iterations

    @staticmethod
    def derive(password, salt_hex, iterations):
        return hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), iterations
        ).hex()

    def verify(self, password, salt_hex, expected_hash, iterations):
        candidate = self.derive(password, salt_hex, iterations)
        return secrets.compare_digest(candidate, expected_hash)


class LoginThrottle:
    def __init__(self, max_attempts=5, lock_seconds=60, clock=time.monotonic):
        self.max_attempts = max_attempts
        self.lock_seconds = lock_seconds
        self._clock = clock
        self._records = {}
        self._mutex = threading.Lock()

    def check(self, key):
        with self._mutex:
            record = self._records.get(key)
            if not record:
                return
            now = self._clock()
            if record["locked_until"] > now:
                wait = math.ceil(record["locked_until"] - now)
                raise RateLimitError(f"Muitas tentativas incorretas. Aguarde {wait} s para tentar de novo.")
            if record["count"] >= self.max_attempts:
                self._records.pop(key, None)

    def failure(self, key):
        with self._mutex:
            record = self._records.setdefault(key, {"count": 0, "locked_until": 0.0})
            record["count"] += 1
            if record["count"] >= self.max_attempts:
                record["locked_until"] = self._clock() + self.lock_seconds

    def success(self, key):
        with self._mutex:
            self._records.pop(key, None)


class AuthService:
    def __init__(self, users, hasher=None, throttle=None):
        self.users = users
        self.hasher = hasher or PasswordHasher()
        self.throttle = throttle or LoginThrottle()
        self._dummy = None

    def register(self, name, email, password, goal):
        name = validate_name(name)
        email = validate_email(email)
        password = validate_password(password)
        goal = validate_goal(goal)
        salt, pw_hash, iterations = self.hasher.hash(password)
        return self.users.create(name, email, goal, salt, pw_hash, iterations)

    def login(self, email, password):
        key = normalize_email(email)
        if not key or not password:
            raise AuthenticationError("Preencha e-mail e senha.")
        self.throttle.check(key)
        creds = self.users.get_credentials(key)
        if creds is None:
            self._burn_time(password)
            self.throttle.failure(key)
            raise AuthenticationError(GENERIC_LOGIN_ERROR)
        if not self.hasher.verify(password, creds.salt, creds.password_hash, creds.iterations):
            self.throttle.failure(key)
            raise AuthenticationError(GENERIC_LOGIN_ERROR)
        self.throttle.success(key)
        self._upgrade_hash_if_needed(creds, password)
        return creds.user

    def _upgrade_hash_if_needed(self, creds, password):
        if creds.iterations >= self.hasher.iterations:
            return
        try:
            salt, pw_hash, iterations = self.hasher.hash(password)
            self.users.update_password(creds.user.id, salt, pw_hash, iterations)
        except StorageError:
            pass

    def _burn_time(self, password):
        if self._dummy is None:
            self._dummy = self.hasher.hash("senha-ficticia-1")
        salt, pw_hash, iterations = self._dummy
        self.hasher.verify(password, salt, pw_hash, iterations)
