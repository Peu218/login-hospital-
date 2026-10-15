import math

import flet as ft

from models.constants import MODE_FOCUS, MODE_LABEL, MODE_LONG, MODE_SHORT
from models.errors import DeepFocusLockedError, LivroAzulError, TimerStateError
from services.formatting import fmt_clock
from services.timer_service import PAUSED
from views.components import card, make_chip, neon_button, section_title, set_chip, upd
from views.theme import BG, BORDER_SOFT, DANGER, MUTED, NEON, OK, TEXT, TRACK, WARN


class PomodoroView:
    key = "pomodoro"

    def __init__(self, ctx):
        self.ctx = ctx
        self._sig = None
        self.ring = ft.ProgressRing(value=1.0, width=250, height=250, stroke_width=10, color=NEON, bgcolor=TRACK)
        self.time_text = ft.Text("25:00", size=54, weight=ft.FontWeight.W_900, color=TEXT)
        self.mode_label = ft.Text("FOCO", size=13, weight=ft.FontWeight.BOLD, color=NEON)
        self.sub_label = ft.Text("pronto para começar", size=12, color=MUTED)
        self.timer_stack = ft.Stack(
            [
                self.ring,
                ft.Container(
                    width=250, height=250, alignment=ft.alignment.center,
                    content=ft.Column(
                        [self.mode_label, self.time_text, self.sub_label],
                        tight=True, spacing=2,
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                ),
            ],
            width=250, height=250,
        )
        self.mode_chips = {
            MODE_FOCUS: make_chip("Foco", ft.Icons.PSYCHOLOGY, self._mode_handler(MODE_FOCUS)),
            MODE_SHORT: make_chip("Pausa curta (5)", ft.Icons.COFFEE, self._mode_handler(MODE_SHORT)),
            MODE_LONG: make_chip("Pausa longa (15)", ft.Icons.SELF_IMPROVEMENT, self._mode_handler(MODE_LONG)),
        }
        self.start_btn = neon_button("Iniciar", ft.Icons.PLAY_ARROW, self._start)
        self.pause_btn = neon_button("Pausar", ft.Icons.PAUSE, self._pause, filled=False)
        self.reset_btn = neon_button("Reiniciar", ft.Icons.REPLAY, self._reset, filled=False)

        self.focus_value = ft.Text("25 min", size=13, weight=ft.FontWeight.BOLD, color=NEON)
        self.slider = ft.Slider(
            min=5, max=120, divisions=23, value=25, label="{value} min",
            active_color=NEON, inactive_color=TRACK, thumb_color=NEON,
            on_change=self._slider_live, on_change_end=self._slider,
        )
        presets = ft.Row(
            [
                ft.OutlinedButton(
                    f"{m} min", on_click=lambda e, m=m: self._set_minutes(m),
                    style=ft.ButtonStyle(color=NEON, side=ft.BorderSide(1, BORDER_SOFT),
                                         shape=ft.RoundedRectangleBorder(radius=10)),
                )
                for m in (15, 25, 45, 50)
            ],
            wrap=True, spacing=8, run_spacing=8,
        )
        self.deep_banner = ft.Container(
            visible=False, padding=12, border_radius=12,
            bgcolor=ft.Colors.with_opacity(0.12, DANGER), border=ft.border.all(1, DANGER),
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.LOCK, color=DANGER, size=18),
                    ft.Text("Deep Focus ativo: pausar, reiniciar, trocar de modo e sair estão bloqueados até 00:00.",
                            size=12, color=TEXT, expand=True),
                ],
                spacing=10,
            ),
        )
        self.deep_btn = neon_button("Ativar Deep Focus", ft.Icons.BOLT, self._deep_click, filled=False, danger=True)
        self.today_count = ft.Text("0", size=26, weight=ft.FontWeight.W_900, color=NEON)
        self.session_count = ft.Text("0", size=26, weight=ft.FontWeight.W_900, color=NEON)

        self.root = ft.ResponsiveRow(
            [
                card(
                    ft.Column(
                        [
                            ft.Row(list(self.mode_chips.values()), wrap=True, spacing=8, run_spacing=8,
                                   alignment=ft.MainAxisAlignment.CENTER),
                            ft.Row([self.timer_stack], alignment=ft.MainAxisAlignment.CENTER),
                            ft.Row(
                                [self.start_btn,
                                 ft.GestureDetector(content=self.pause_btn, on_tap=self._pause_tap_guard),
                                 self.reset_btn],
                                alignment=ft.MainAxisAlignment.CENTER, wrap=True, spacing=10, run_spacing=10,
                            ),
                            self.deep_banner,
                        ],
                        spacing=18,
                    ),
                    padding=22, col={"xs": 12, "md": 7}, border_color=ft.Colors.with_opacity(0.45, NEON),
                ),
                card(
                    ft.Column(
                        [
                            section_title(ft.Icons.TUNE, "Tempo de foco", "Ajuste de 5 a 120 minutos"),
                            self.slider,
                            ft.Row([ft.Text("Duração escolhida:", size=12, color=MUTED), self.focus_value], spacing=8),
                            presets,
                            ft.Divider(color=BORDER_SOFT, height=24),
                            section_title(ft.Icons.BOLT, "Modo Deep Focus", "Bloqueia pausa e reinício até zerar"),
                            ft.Text("Ideal para blocos sem interrupções. Fechar a aba do navegador não é bloqueado "
                                    "e encerra a sessão.", size=12, color=MUTED),
                            self.deep_btn,
                            ft.Divider(color=BORDER_SOFT, height=24),
                            ft.Row(
                                [
                                    ft.Column([ft.Text("Pomodoros hoje", size=11, color=MUTED), self.today_count], spacing=2),
                                    ft.Column([ft.Text("Nesta sessão", size=11, color=MUTED), self.session_count], spacing=2),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_AROUND,
                            ),
                        ],
                        spacing=10,
                    ),
                    padding=22, col={"xs": 12, "md": 5},
                ),
            ],
            spacing=16, run_spacing=16,
        )

    @property
    def timer(self):
        return self.ctx.session.timer

    def _display_seconds(self, t):
        return int(math.ceil(t.remaining()))

    def _paint_clock(self, t):
        remaining = self._display_seconds(t)
        total = t.total_seconds
        self.time_text.value = fmt_clock(remaining)
        self.ring.value = min(1.0, remaining / total) if total else 0
        self.ring.color = NEON if t.mode == MODE_FOCUS else OK
        self.mode_label.value = MODE_LABEL[t.mode] + ("  •  DEEP FOCUS 🔒" if t.deep_focus else "")
        self.mode_label.color = DANGER if t.deep_focus else (NEON if t.mode == MODE_FOCUS else OK)
        if t.is_running():
            self.sub_label.value = "em andamento…"
        elif t.state == PAUSED:
            self.sub_label.value = "pausado"
        else:
            self.sub_label.value = "pronto para começar"

    def refresh(self, push=True):
        if self.ctx.session is None:
            return
        t = self.timer
        self._paint_clock(t)
        running, deep = t.is_running(), t.deep_focus
        self.start_btn.text = "Continuar" if t.state == PAUSED else "Iniciar"
        self.start_btn.disabled = running
        self.pause_btn.disabled = (not running) or deep
        self.reset_btn.disabled = running and deep
        self.slider.disabled = running or t.mode != MODE_FOCUS
        self.slider.value = max(5, min(120, t.focus_minutes))
        self.focus_value.value = f"{t.focus_minutes} min"
        for mode, chip in self.mode_chips.items():
            set_chip(chip, mode == t.mode)
        self.deep_btn.text = "Deep Focus ATIVO 🔒" if deep else "Ativar Deep Focus"
        self.deep_banner.visible = deep
        self.session_count.value = str(t.completed_sessions)
        try:
            self.today_count.value = str(self.ctx.services.stats.completed_today(self.ctx.user.id))
        except LivroAzulError:
            self.today_count.value = "—"
        self._sig = (t.state, t.mode, t.deep_focus, self._display_seconds(t))
        if push and self.ctx.is_active(self.key):
            upd(self.root)

    def on_tick(self):
        if self.ctx.session is None:
            return
        t = self.timer
        shown = self._display_seconds(t)
        state_sig = (t.state, t.mode, t.deep_focus)
        if self._sig is None or self._sig[:3] != state_sig:
            self.refresh()
        elif self._sig[3] != shown:
            self._paint_clock(t)
            self._sig = state_sig + (shown,)
            if self.ctx.is_active(self.key):
                upd(self.timer_stack)

    def _changed(self):
        self.refresh()
        self.ctx.dashboard.update_header()

    def _start(self, e=None):
        t = self.timer
        resumed = t.state == PAUSED
        if t.start():
            key = "resume" if resumed else ("start_foco" if t.mode == MODE_FOCUS else "start_pausa")
            self.ctx.say_key(key, min=t.focus_minutes)
        self._changed()

    def _pause(self, e=None):
        try:
            if self.timer.pause():
                self.ctx.say_key("pause")
        except DeepFocusLockedError:
            self.ctx.block_alert("pausar")
            return
        self._changed()

    def _pause_tap_guard(self, e):
        if self.timer.is_deep_locked():
            self.ctx.block_alert("pausar")

    def _reset(self, e=None):
        try:
            self.timer.reset()
        except DeepFocusLockedError:
            self.ctx.block_alert("reiniciar")
            return
        self.ctx.say_key("reset")
        self._changed()

    def _mode_handler(self, mode):
        def handler(e):
            try:
                self.timer.set_mode(mode)
            except DeepFocusLockedError:
                self.ctx.block_alert("trocar de modo")
                return
            except TimerStateError as exc:
                self.ctx.say(str(exc))
                return
            self._changed()
        return handler

    def _set_minutes(self, minutes):
        try:
            self.timer.set_focus_minutes(int(minutes))
        except DeepFocusLockedError:
            self.ctx.block_alert("mudar a duração")
        except TimerStateError as exc:
            self.ctx.say(str(exc))
        self._changed()

    def _slider_live(self, e):
        self.focus_value.value = f"{int(e.control.value)} min"
        upd(self.focus_value)

    def _slider(self, e):
        self._set_minutes(int(e.control.value))

    def _deep_click(self, e):
        if self.timer.is_deep_locked():
            self.ctx.block_alert("desativar o Deep Focus")
            return
        minutes = self.timer.focus_minutes if self.timer.mode != MODE_FOCUS else max(1, math.ceil(self.timer.remaining() / 60))

        def actions(dlg):
            def confirm(_):
                self.ctx.close_dialog(dlg)
                self._activate_deep()
            return [
                ft.TextButton("Cancelar", on_click=lambda _: self.ctx.close_dialog(dlg), style=ft.ButtonStyle(color=MUTED)),
                ft.ElevatedButton("Ativar e iniciar", icon=ft.Icons.BOLT, on_click=confirm,
                                  style=ft.ButtonStyle(bgcolor=NEON, color=BG)),
            ]

        dlg = self.ctx.make_dialog(
            "Ativar Deep Focus?",
            f"O cronômetro de foco de {minutes} min começará agora e NÃO poderá ser pausado nem reiniciado "
            "até chegar a 00:00. Tem certeza?",
            icon=ft.Icons.BOLT, icon_color=WARN, button=None, actions=actions,
        )
        self.ctx.open_dialog(dlg)

    def _activate_deep(self):
        try:
            self.timer.activate_deep_focus()
        except TimerStateError as exc:
            self.ctx.say(str(exc))
            return
        self.ctx.say_key("deep_on", seconds=10)
        self._changed()
