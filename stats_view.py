import time

import flet as ft

from models.constants import MAX_DAILY_GOAL_MIN, MIN_DAILY_GOAL_MIN, WEEKDAY_ABBR
from models.errors import LivroAzulError, ValidationError
from services.formatting import fmt_duration, fmt_percent
from views.components import bar_row, card, empty_state, section_title, upd
from views.theme import BORDER, DANGER, MUTED, NEON, OK, TEXT, TRACK, WARN

REFRESH_SECONDS = 5.0


class StatsView:
    key = "stats"

    def __init__(self, ctx):
        self.ctx = ctx
        self._last_refresh = 0.0
        self.empty_today = ft.Container(visible=False)
        self.total_text = ft.Text("0s", size=30, weight=ft.FontWeight.W_900, color=NEON)
        self.total_sub = ft.Text("", size=12, color=MUTED)
        self.eff_ring = ft.ProgressRing(value=0, width=96, height=96, stroke_width=9, color=OK, bgcolor=TRACK)
        self.eff_text = ft.Text("—", size=20, weight=ft.FontWeight.W_900, color=TEXT)
        self.eff_note = ft.Text("", size=11, color=MUTED, width=150)
        self.completed_text = ft.Text("0", size=30, weight=ft.FontWeight.W_900, color=NEON)
        self.completed_sub = ft.Text("", size=12, color=MUTED)
        self.goal_bar = ft.ProgressBar(value=0, color=NEON, bgcolor=TRACK, bar_height=12, border_radius=6)
        self.goal_text = ft.Text("", size=13, color=TEXT)
        self.goal_value = ft.Text("120 min", size=13, weight=ft.FontWeight.BOLD, color=NEON)
        self.goal_slider = ft.Slider(
            min=MIN_DAILY_GOAL_MIN, max=MAX_DAILY_GOAL_MIN, divisions=15, value=120, label="{value} min",
            active_color=NEON, inactive_color=TRACK, thumb_color=NEON,
            on_change=self._goal_live, on_change_end=self._goal_saved,
        )
        self.dist_col = ft.Column(spacing=10)
        self.hist_col = ft.Column(spacing=8)
        self.hist_note = ft.Text("", size=12, color=MUTED)
        self.compare_text = ft.Text("", size=13, color=TEXT)

        self.root = ft.ResponsiveRow(
            [
                ft.Container(self.empty_today, col={"xs": 12}),
                card(ft.Column([ft.Text("Tempo total estudado hoje", size=12, color=MUTED), self.total_text, self.total_sub],
                               spacing=4), col={"xs": 12, "sm": 6, "md": 4}),
                card(
                    ft.Row(
                        [
                            ft.Stack([self.eff_ring,
                                      ft.Container(width=96, height=96, alignment=ft.alignment.center, content=self.eff_text)],
                                     width=96, height=96),
                            ft.Column([ft.Text("Aproveitamento", size=12, color=MUTED), self.eff_note], spacing=4, expand=True),
                        ],
                        spacing=14, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    col={"xs": 12, "sm": 6, "md": 4},
                ),
                card(ft.Column([ft.Text("Pomodoros concluídos hoje", size=12, color=MUTED), self.completed_text, self.completed_sub],
                               spacing=4), col={"xs": 12, "md": 4}),
                card(
                    ft.Column(
                        [
                            section_title(ft.Icons.FLAG, "Meta diária", "Ajuste quanto você quer estudar por dia"),
                            self.goal_bar, self.goal_text, self.goal_slider,
                            ft.Row([ft.Text("Meta:", size=12, color=MUTED), self.goal_value], spacing=8),
                        ],
                        spacing=8,
                    ),
                    col={"xs": 12, "md": 6},
                ),
                card(ft.Column([section_title(ft.Icons.INSIGHTS, "Distribuição do tempo", "Onde seu tempo foi hoje"),
                                self.dist_col], spacing=12), col={"xs": 12, "md": 6}),
                card(
                    ft.Column(
                        [
                            section_title(ft.Icons.TRENDING_UP, "Comparativo semanal", "Últimos 7 dias, a partir dos seus registros"),
                            self.hist_col, self.hist_note, self.compare_text,
                        ],
                        spacing=12,
                    ),
                    col={"xs": 12}, border_color=BORDER,
                ),
            ],
            spacing=16, run_spacing=16,
        )

    def refresh(self, push=True):
        session, user = self.ctx.session, self.ctx.user
        if session is None or user is None:
            return
        session.flush()
        try:
            s = self.ctx.services.stats.summary(user.id, user.daily_goal_min)
        except LivroAzulError:
            self.compare_text.value = "Não foi possível ler as estatísticas agora."
            self.compare_text.color = DANGER
            if push and self.ctx.is_active(self.key):
                upd(self.root)
            return
        self._last_refresh = time.monotonic()

        self.empty_today.visible = not s.has_data_today
        self.empty_today.content = empty_state(
            ft.Icons.INFO_OUTLINE,
            "Ainda não há estudo registrado hoje. Inicie um Pomodoro ou uma sessão de leitura e os números aparecem aqui.",
        ) if not s.has_data_today else None
        self.total_text.value = fmt_duration(s.study_sec)
        self.total_sub.value = f"Pomodoro: {fmt_duration(s.pomodoro_sec)}  •  Leitura: {fmt_duration(s.reading_sec)}"
        if s.efficiency is None:
            self.eff_ring.value = 0
            self.eff_note.value = "Sem dados ainda. Calculado como estudo ÷ (estudo + distração)."
        else:
            self.eff_ring.value = s.efficiency
            self.eff_ring.color = OK if s.efficiency >= 0.75 else (WARN if s.efficiency >= 0.5 else DANGER)
            self.eff_note.value = "estudo ÷ (estudo + distração registrada)"
        self.eff_text.value = fmt_percent(s.efficiency)
        self.completed_text.value = str(s.completed_today)
        self.completed_sub.value = f"Total desde o início: {s.completed_total}"
        self.goal_bar.value = s.goal_fraction
        self.goal_text.value = f"{s.study_sec / 60:.0f} de {s.goal_min} min ({s.goal_fraction * 100:.0f}%)"
        self.goal_value.value = f"{s.goal_min} min"
        self.goal_slider.value = s.goal_min

        biggest = max(s.pomodoro_sec, s.reading_sec, s.distraction_sec, 1)
        self.dist_col.controls = [
            bar_row("Pomodoro", s.pomodoro_sec, biggest, fmt_duration(s.pomodoro_sec), NEON),
            bar_row("Leitura", s.reading_sec, biggest, fmt_duration(s.reading_sec), OK),
            bar_row("Distração", s.distraction_sec, biggest, fmt_duration(s.distraction_sec), DANGER),
        ]
        top = max([s.goal_min] + [p.minutes for p in s.history])
        self.hist_col.controls = [
            bar_row(
                "Hoje" if p.day == s.day else f"{WEEKDAY_ABBR[p.day.weekday()]} {p.day.strftime('%d/%m')}",
                p.minutes, top, f"{p.minutes:.0f} min", OK if p.day == s.day else NEON, highlight=p.day == s.day,
            )
            for p in s.history
        ]
        today_min = s.study_sec / 60
        if s.has_history:
            self.hist_note.value = ""
            diff = today_min - s.previous_average_min
            self.compare_text.value = (
                f"Hoje: {abs(diff):.0f} min {'acima' if diff >= 0 else 'abaixo'} da média dos dias anteriores "
                f"com estudo ({s.previous_average_min:.0f} min)."
            )
            self.compare_text.color = OK if diff >= 0 else WARN
        else:
            self.hist_note.value = "Ainda não há histórico de dias anteriores. As barras vão se preencher conforme você estudar."
            self.compare_text.value = ""
        if push and self.ctx.is_active(self.key):
            upd(self.root)

    def on_tick(self):
        if time.monotonic() - self._last_refresh >= REFRESH_SECONDS:
            self.refresh()

    def _goal_live(self, e):
        self.goal_value.value = f"{int(e.control.value)} min"
        upd(self.goal_value)

    def _goal_saved(self, e):
        try:
            self.ctx.session.set_daily_goal(int(e.control.value))
        except (ValidationError, LivroAzulError) as exc:
            self.ctx.say(str(exc))
        self.refresh()
