import logging
import threading
from dataclasses import dataclass

import flet as ft

from config import DB_PATH, LEGACY_USERS_FILES, PASSWORD_ITERATIONS
from repositories.database import Database
from repositories.legacy_import import import_legacy_users
from repositories.schedule_repository import ScheduleRepository
from repositories.study_log_repository import StudyLogRepository
from repositories.user_repository import UserRepository
from services.auth_service import AuthService, LoginThrottle, PasswordHasher
from services.mascot_service import pick
from services.schedule_service import ScheduleService
from services.stats_service import StatsService
from services.study_session import StudySession
from views.context import AppContext
from views.dashboard_view import DashboardView
from views.login_view import LoginView
from views.mascot_view import MascotView
from views.theme import BG, NEON, SURFACE, TEXT

log = logging.getLogger("livro_azul")
TICK_SECONDS = 0.5


@dataclass
class Services:
    db: Database
    users: UserRepository
    auth: AuthService
    schedule: ScheduleService
    stats: StatsService


def create_services(db_path=DB_PATH, legacy_files=LEGACY_USERS_FILES, iterations=PASSWORD_ITERATIONS):
    db = Database(db_path)
    for path in legacy_files:
        report = import_legacy_users(db, path)
        if report.imported or report.errors:
            log.warning("Importação de %s: %s", path, report)
    users = UserRepository(db)
    return Services(
        db=db,
        users=users,
        auth=AuthService(users, PasswordHasher(iterations), LoginThrottle()),
        schedule=ScheduleService(ScheduleRepository(db)),
        stats=StatsService(StudyLogRepository(db), users),
    )


class LivroAzulApp:
    def __init__(self, page, services):
        self.page = page
        self.services = services
        self.mascot = MascotView()
        self.ctx = AppContext(page, services, self.mascot)
        self.mascot.on_tip = lambda: self.ctx.say_key("tip")
        self.login = LoginView(self.ctx, self.on_login)
        self.dashboard = DashboardView(self.ctx, self.logout)
        self.ctx.dashboard = self.dashboard
        self.holder = ft.Container(left=0, top=0, right=0, bottom=0, content=self.login.root, bgcolor=BG)
        self._stop = None
        self._thread = None

    def start(self):
        page = self.page
        page.title = "Livro Azul • Estudos"
        page.theme_mode = ft.ThemeMode.DARK
        page.bgcolor = BG
        page.padding = 0
        page.spacing = 0
        page.theme = ft.Theme(
            color_scheme=ft.ColorScheme(primary=NEON, on_primary=BG, secondary=NEON, surface=SURFACE, on_surface=TEXT)
        )
        page.on_disconnect = lambda e: self.shutdown()
        page.on_resize = lambda e: self.mascot.fit_width(page.width)
        page.add(ft.Stack([self.holder, self.mascot.root], expand=True))
        self.mascot.fit_width(page.width)
        self.mascot.say(pick("welcome"), seconds=12)

    def on_login(self, user, registered):
        self.stop_session()
        self.ctx.user = user
        self.ctx.session = StudySession(user, self.services.stats)
        self.dashboard.set_user(user)
        self.holder.content = self.dashboard.root
        self.dashboard.show_tab("pomodoro")
        self._start_ticker(self.ctx.session)
        self.ctx.say_key("register_ok" if registered else "login_ok", seconds=11)

    def logout(self):
        session = self.ctx.session
        if session is not None and session.timer.is_deep_locked():
            self.ctx.block_alert("sair da conta")
            return
        self.stop_session()
        self.ctx.user = None
        self.ctx.active_tab = None
        self.login.reset()
        self.holder.content = self.login.root
        self.page.update()
        self.ctx.say_key("logout")

    def stop_session(self):
        if self._stop is not None:
            self._stop.set()
            if self._thread is not None and self._thread is not threading.current_thread():
                self._thread.join(timeout=2)
        self._stop = self._thread = None
        session, self.ctx.session = self.ctx.session, None
        if session is not None:
            session.close()

    def shutdown(self):
        self.ctx.active_tab = None
        self.stop_session()

    def _start_ticker(self, session):
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run_ticker, args=(session, self._stop), daemon=True)
        self._thread.start()

    def _run_ticker(self, session, stop):
        while not stop.wait(TICK_SECONDS):
            try:
                events = session.tick()
                if events:
                    self._handle_events(session, events)
                self.dashboard.on_tick()
            except Exception:
                log.exception("Falha no ciclo de atualização")

    def _handle_events(self, session, events):
        for event in events:
            if event.kind == "timer_focus_completed":
                deep = event.data["deep_focus"]
                self.ctx.say_key("deep_done" if deep else "finish_focus", seconds=14)
                body = (f"Parabéns, {self.ctx.first_name}! Você completou {event.data['sessions']} sessão(ões) de foco "
                        f"nesta visita. Próxima etapa sugerida: pausa de "
                        f"{session.timer.total_seconds // 60} min.")
                self.ctx.open_dialog(self.ctx.make_dialog(
                    "Deep Focus concluído! 🔓" if deep else "Pomodoro concluído! 🎉", body, button="Valeu, Livrinho!"))
                self.dashboard.refresh_pomodoro()
            elif event.kind == "timer_break_completed":
                self.ctx.say_key("finish_break")
                self.dashboard.refresh_pomodoro()
            elif event.kind == "goal_reached":
                self.ctx.say_key("goal_hit", seconds=12)
            elif event.kind == "storage_error":
                self.ctx.say_key("storage_error", seconds=10)
