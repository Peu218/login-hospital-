import flet as ft

from services.formatting import fmt_clock
from services.mascot_service import pick
from views.theme import CARD, DANGER, MUTED, NEON, TEXT


class AppContext:
    def __init__(self, page, services, mascot):
        self.page = page
        self.services = services
        self.mascot = mascot
        self.user = None
        self.session = None
        self.active_tab = None
        self.dashboard = None

    @property
    def first_name(self):
        return self.user.name.split()[0] if self.user else "estudante"

    def is_active(self, key):
        return self.user is not None and self.active_tab == key

    def say(self, text, seconds=9):
        self.mascot.say(text, seconds)

    def say_key(self, key, seconds=9, **values):
        values.setdefault("name", self.first_name)
        if self.session is not None:
            values.setdefault("time", fmt_clock(self.session.timer.remaining()))
            values.setdefault("n", self.session.timer.completed_sessions)
        self.mascot.say(pick(key, **values), seconds)

    def open_dialog(self, dlg):
        self.page.open(dlg)

    def close_dialog(self, dlg):
        self.page.close(dlg)

    def make_dialog(self, title, body, icon=ft.Icons.EMOJI_EVENTS, icon_color=NEON, button="Ok", actions=None):
        dlg = ft.AlertDialog(
            modal=True,
            bgcolor=CARD,
            shape=ft.RoundedRectangleBorder(radius=16),
            title=ft.Row(
                [ft.Icon(icon, color=icon_color), ft.Text(title, color=TEXT, weight=ft.FontWeight.BOLD, expand=True)],
                spacing=10,
            ),
            content=ft.Text(body, color=MUTED),
        )
        buttons = list(actions(dlg)) if actions else []
        if button:
            buttons.append(
                ft.TextButton(button, on_click=lambda e: self.close_dialog(dlg), style=ft.ButtonStyle(color=NEON))
            )
        dlg.actions = buttons
        dlg.actions_alignment = ft.MainAxisAlignment.END
        return dlg

    def block_alert(self, action):
        self.say_key("deep_blocked", seconds=10)
        dlg = self.make_dialog(
            "Deep Focus ativo 🔒",
            f"Você não pode {action} agora. Faltam {fmt_clock(self.session.timer.remaining())} "
            "para o fim da sessão. Respire fundo e continue!",
            icon=ft.Icons.LOCK, icon_color=DANGER, button="Voltar ao foco",
        )
        self.open_dialog(dlg)
