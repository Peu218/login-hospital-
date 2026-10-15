import math

import flet as ft

from services.formatting import fmt_clock
from models.constants import MODE_LABEL
from views.calendar_view import CalendarView
from views.components import book_logo, make_chip, set_chip, upd
from views.pomodoro_view import PomodoroView
from views.reading_view import ReadingView
from views.stats_view import StatsView
from views.theme import BORDER, MUTED, NEON, SURFACE, TEXT

NAV = (
    ("pomodoro", "Pomodoro", ft.Icons.TIMER),
    ("calendar", "Calendário", ft.Icons.CALENDAR_MONTH),
    ("stats", "Estatísticas", ft.Icons.BAR_CHART),
    ("reading", "Leitura", ft.Icons.MENU_BOOK),
)


class DashboardView:
    def __init__(self, ctx, on_logout):
        self.ctx = ctx
        self.on_logout = on_logout
        self.views = {
            "pomodoro": PomodoroView(ctx),
            "calendar": CalendarView(ctx),
            "stats": StatsView(ctx),
            "reading": ReadingView(ctx),
        }
        self.header_timer_text = ft.Text("25:00", size=14, weight=ft.FontWeight.BOLD, color=NEON)
        self.header_timer = ft.Container(
            content=ft.Row([ft.Icon(ft.Icons.TIMER, size=16, color=NEON), self.header_timer_text], spacing=6, tight=True),
            padding=ft.padding.symmetric(horizontal=12, vertical=7),
            border=ft.border.all(1, BORDER),
            border_radius=20,
            tooltip="Cronômetro Pomodoro",
        )
        self.header_name = ft.Text("", size=14, weight=ft.FontWeight.BOLD, color=TEXT)
        self.header_goal = ft.Text("", size=11, color=MUTED)
        header = ft.Container(
            padding=ft.padding.symmetric(horizontal=18, vertical=12),
            bgcolor=SURFACE,
            border=ft.border.only(bottom=ft.BorderSide(1, BORDER)),
            content=ft.Row(
                [
                    ft.Row(
                        [
                            book_logo(38),
                            ft.Column(
                                [ft.Text("Livro Azul", size=18, weight=ft.FontWeight.W_900, color=NEON),
                                 ft.Text("Foco • Constância • Aprovação", size=10, color=MUTED)],
                                spacing=0, tight=True,
                            ),
                        ],
                        spacing=12,
                    ),
                    ft.Row(
                        [
                            self.header_timer,
                            ft.Column([self.header_name, self.header_goal], spacing=0, tight=True,
                                      horizontal_alignment=ft.CrossAxisAlignment.END),
                            ft.IconButton(ft.Icons.LOGOUT, icon_color=NEON, tooltip="Sair", on_click=lambda e: self.on_logout()),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                wrap=True,
                run_spacing=8,
            ),
        )
        self.chips = {k: make_chip(label, icon, self._nav_handler(k)) for k, label, icon in NAV}
        nav_row = ft.Container(
            padding=ft.padding.only(left=18, right=18, top=14, bottom=4),
            content=ft.Row(list(self.chips.values()), wrap=True, spacing=8, run_spacing=8),
        )
        self.holder = ft.Container(padding=ft.padding.symmetric(horizontal=18, vertical=10))
        self.root = ft.Column([header, nav_row, self.holder, ft.Container(height=130)],
                              scroll=ft.ScrollMode.AUTO, expand=True, spacing=0)

    def set_user(self, user):
        self.header_name.value = user.name
        self.header_goal.value = f"Objetivo: {user.goal}" if user.goal else "Bom estudo!"

    def _nav_handler(self, key):
        def handler(e):
            if self.ctx.active_tab == key:
                return
            self.show_tab(key)
            self.ctx.say_key("tab_" + key)
        return handler

    def show_tab(self, key):
        self.ctx.active_tab = None
        view = self.views[key]
        self._paint_header()
        view.refresh(push=False)
        self.holder.content = view.root
        for k, chip in self.chips.items():
            set_chip(chip, k == key)
        self.ctx.active_tab = key
        self.ctx.page.update()

    def _paint_header(self):
        session = self.ctx.session
        if session is None:
            return
        t = session.timer
        self.header_timer_text.value = f"{fmt_clock(math.ceil(t.remaining()))}  {MODE_LABEL[t.mode].lower()}"

    def update_header(self):
        self._paint_header()
        if self.ctx.active_tab is not None:
            upd(self.header_timer)

    def on_tick(self):
        if self.ctx.active_tab is None or self.ctx.session is None:
            return
        self.update_header()
        self.views[self.ctx.active_tab].on_tick()
        if self.ctx.active_tab != "reading":
            self.views["reading"].on_tick()

    def refresh_pomodoro(self):
        self.views["pomodoro"].refresh()
