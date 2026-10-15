import flet as ft

from models.errors import TimerStateError, ValidationError
from services.formatting import fmt_clock, fmt_duration, fmt_percent
from services.reading_service import DISTRACTED, IDLE, READING, count_words, estimate_reading_seconds
from views.components import card, field, neon_button, section_title, upd
from views.theme import BORDER, BORDER_SOFT, DANGER, MUTED, NEON, OK, TEXT, TRACK

WARN_EVERY_SECONDS = 120


class ReadingView:
    key = "reading"

    def __init__(self, ctx):
        self.ctx = ctx
        self._sig = None
        self._last_warn = 0
        self.area = field(
            "Anotações / texto de leitura",
            hint_text="Cole aqui o texto que você vai ler ou escreva suas anotações…",
            multiline=True, min_lines=10, max_lines=18, on_change=lambda e: self.refresh(),
        )
        self.wpm_value = ft.Text("200 ppm", size=13, weight=ft.FontWeight.BOLD, color=NEON)
        self.wpm_slider = ft.Slider(
            min=80, max=400, divisions=32, value=200, label="{value} ppm",
            active_color=NEON, inactive_color=TRACK, thumb_color=NEON, on_change=lambda e: self.refresh(),
        )
        self.words_text = ft.Text("0 palavras", size=12, color=MUTED)
        self.estimate_text = ft.Text("Tempo estimado de leitura: 0s", size=14, weight=ft.FontWeight.BOLD, color=TEXT)
        self.estimate_bar = ft.ProgressBar(value=0, color=NEON, bgcolor=TRACK, bar_height=10, border_radius=6)
        self.estimate_sub = ft.Text("", size=11, color=MUTED)
        self.estimate_box = ft.Column(
            [self.words_text, self.estimate_text, self.estimate_bar, self.estimate_sub], spacing=8
        )

        self.status_text = ft.Text("Parado", size=12, weight=ft.FontWeight.BOLD, color=MUTED)
        self.status = ft.Container(
            content=self.status_text, padding=ft.padding.symmetric(horizontal=12, vertical=6),
            border_radius=16, border=ft.border.all(1, BORDER_SOFT),
        )
        self.eff_time = ft.Text("00:00", size=28, weight=ft.FontWeight.W_900, color=OK)
        self.dist_time = ft.Text("00:00", size=28, weight=ft.FontWeight.W_900, color=DANGER)
        self.eff_bar = ft.ProgressBar(value=0, color=OK, bgcolor=TRACK, bar_height=10, border_radius=6)
        self.dist_bar = ft.ProgressBar(value=0, color=DANGER, bgcolor=TRACK, bar_height=10, border_radius=6)
        self.session_eff = ft.Text("Aproveitamento da sessão: —", size=13, color=TEXT)
        self.start_btn = neon_button("Iniciar leitura", ft.Icons.PLAY_ARROW, self._start)
        self.distract_btn = neon_button("Me distraí", ft.Icons.PHONE_ANDROID, self._distract, filled=False, danger=True)
        self.stop_btn = neon_button("Encerrar sessão", ft.Icons.STOP, self._stop, filled=False)
        self.panel = ft.Column(
            [
                section_title(ft.Icons.SELF_IMPROVEMENT, "Antiprocrastinação", "Tempo efetivo x distraído nesta sessão"),
                self.status,
                ft.Row(
                    [
                        ft.Column([ft.Text("Tempo efetivo", size=11, color=MUTED), self.eff_time], spacing=0, expand=True),
                        ft.Column([ft.Text("Distraído", size=11, color=MUTED), self.dist_time], spacing=0, expand=True),
                    ]
                ),
                self.eff_bar, self.dist_bar, self.session_eff,
                ft.Row([self.start_btn, self.distract_btn, self.stop_btn], wrap=True, spacing=8, run_spacing=8),
                ft.Text("Se perceber que desviou a atenção, toque em 'Me distraí'. "
                        "Registrar com honestidade é o primeiro passo para melhorar.", size=11, color=MUTED),
            ],
            spacing=12,
        )
        self.root = ft.ResponsiveRow(
            [
                card(
                    ft.Column(
                        [
                            section_title(ft.Icons.EDIT_NOTE, "Bloco de leitura",
                                          "Cole um texto ou escreva anotações. O texto não é salvo."),
                            self.area,
                            ft.Row([ft.Text("Velocidade de leitura:", size=12, color=MUTED), self.wpm_value], spacing=8),
                            self.wpm_slider,
                            self.estimate_box,
                        ],
                        spacing=10,
                    ),
                    padding=22, col={"xs": 12, "md": 7},
                ),
                card(self.panel, padding=22, col={"xs": 12, "md": 5}, border_color=BORDER),
            ],
            spacing=16, run_spacing=16,
        )

    @property
    def tracker(self):
        return self.ctx.session.reader

    def refresh(self, push=True):
        if self.ctx.session is None:
            return
        text = self.area.value or ""
        wpm = int(self.wpm_slider.value)
        try:
            estimate = estimate_reading_seconds(text, wpm)
        except ValidationError:
            estimate = 0
        snap = self.tracker.snapshot()
        state = self.tracker.state

        self.wpm_value.value = f"{wpm} ppm"
        self.words_text.value = f"{count_words(text)} palavras  •  {len(text)} caracteres"
        self.estimate_text.value = f"Tempo estimado de leitura: {fmt_duration(estimate)}"
        self.estimate_bar.value = min(1.0, snap.effective / estimate) if estimate else 0
        if estimate:
            self.estimate_sub.value = (f"Leitura efetiva: {fmt_duration(snap.effective)}  •  "
                                       f"Restante estimado: {fmt_duration(max(0, estimate - snap.effective))}")
        else:
            self.estimate_sub.value = "Cole um texto para ver a estimativa de tempo."

        labels = {IDLE: ("Parado", MUTED, BORDER_SOFT), READING: ("Lendo com foco 📖", OK, OK),
                  DISTRACTED: ("Distraído ⚠️", DANGER, DANGER)}
        label, color, border = labels[state]
        self.status_text.value, self.status_text.color = label, color
        self.status.border = ft.border.all(1, border)

        total = snap.effective + snap.distraction
        self.eff_time.value = fmt_clock(snap.effective)
        self.dist_time.value = fmt_clock(snap.distraction)
        self.eff_bar.value = (snap.effective / total) if total else 0
        self.dist_bar.value = (snap.distraction / total) if total else 0
        self.session_eff.value = f"Aproveitamento da sessão: {fmt_percent(snap.efficiency)}"
        self.start_btn.text = "Voltei ao foco" if state == DISTRACTED else "Iniciar leitura"
        self.start_btn.icon = ft.Icons.CHECK_CIRCLE_OUTLINE if state == DISTRACTED else ft.Icons.PLAY_ARROW
        self.start_btn.disabled = state == READING
        self.distract_btn.disabled = state != READING
        self.stop_btn.disabled = state == IDLE
        self._sig = (state, snap.effective, snap.distraction)
        if push and self.ctx.is_active(self.key):
            upd(self.panel)
            upd(self.estimate_box)
            upd(self.wpm_value)

    def on_tick(self):
        if self.ctx.session is None:
            return
        state = self.tracker.state
        if state == IDLE:
            return
        snap = self.tracker.snapshot()
        if state == DISTRACTED and snap.distraction // WARN_EVERY_SECONDS > self._last_warn:
            self._last_warn = snap.distraction // WARN_EVERY_SECONDS
            self.ctx.say_key("procrast_warn", seconds=10, min=snap.distraction // 60)
        if self._sig != (state, snap.effective, snap.distraction):
            self.refresh()

    def _start(self, e=None):
        was = self.tracker.state
        if was == IDLE:
            self._last_warn = 0
        if self.tracker.start():
            self.ctx.say_key("procrast_back" if was == DISTRACTED else "read_start")
        self.refresh()

    def _distract(self, e=None):
        try:
            self.tracker.distract()
        except TimerStateError as exc:
            self.ctx.say(str(exc))
            return
        self.ctx.say_key("procrast_start")
        self.refresh()

    def _stop(self, e=None):
        summary = self.tracker.stop()
        if summary is not None:
            good = summary.efficiency is not None and summary.efficiency >= 0.75
            self.ctx.say_key("read_stop_good" if good else "read_stop_bad")
        self.ctx.session.flush()
        self.refresh()
