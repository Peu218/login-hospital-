import shutil
import tempfile
import unittest
from pathlib import Path

from repositories.database import Database
from repositories.schedule_repository import ScheduleRepository
from repositories.study_log_repository import StudyLogRepository
from repositories.user_repository import UserRepository
from services.auth_service import AuthService, LoginThrottle, PasswordHasher
from services.schedule_service import ScheduleService
from services.stats_service import StatsService

TEST_ITERATIONS = 1000
GOOD_PASSWORD = "senha1234"


class FakeClock:
    def __init__(self, start=1000.0):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class DbTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="livroazul_test_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.db_path = self.tmp / "test.db"
        self.db = Database(self.db_path)
        self.users = UserRepository(self.db)
        self.schedule_repo = ScheduleRepository(self.db)
        self.log_repo = StudyLogRepository(self.db)
        self.clock = FakeClock()
        self.throttle = LoginThrottle(max_attempts=3, lock_seconds=30, clock=self.clock)
        self.auth = AuthService(self.users, PasswordHasher(TEST_ITERATIONS), self.throttle)
        self.schedule = ScheduleService(self.schedule_repo)
        self.stats = StatsService(self.log_repo, self.users)

    def make_user(self, name="Ana Teste", email="ana@exemplo.com", goal="Faculdade"):
        return self.auth.register(name, email, GOOD_PASSWORD, goal)
