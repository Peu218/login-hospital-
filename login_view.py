import flet as ft

from models.constants import GOALS
from models.errors import AuthenticationError, LivroAzulError, StorageError, ValidationError
from views.components import book_logo, card, dropdown, field, make_chip, neon_button, set_chip, upd
from views.theme import BG, BORDER, DANGER, MUTED, NEON, OK


class LoginView:
    def __init__(self, ctx, on_success):
        self.ctx = ctx
        self.on_success = on_success
        self.mode = "login"
        self.name_f = field("Nome completo", prefix_icon=ft.Icons.PERSON_OUTLINE, visible=False, max_length=80)
        self.email_f = field("E-mail", prefix_icon=ft.Icons.EMAIL_OUTLINED,
                             keyboard_type=ft.KeyboardType.EMAIL, max_length=254)
        self.pass_f = field("Senha", prefix_icon=ft.Icons.LOCK_OUTLINE, password=True,
                            can_reveal_password=True, max_length=128, on_submit=self._submit)
        self.pass_hint = ft.Text("Mínimo de 8 caracteres, combinando letras e números.",
                                 size=11, color=MUTED, visible=False)
        self.goal_dd = dropdown("Meu objetivo", GOALS, value=GOALS[0], visible=False)
        self.message = ft.Text("", size=12, color=DANGER)
        self.submit_btn = neon_button("Entrar", ft.Icons.LOGIN, self._submit, expand=True)
        self.chip_login = make_chip("Entrar", ft.Icons.LOGIN, lambda e: self.set_mode("login"))
        self.chip_register = make_chip("Criar conta", ft.Icons.PERSON_ADD, lambda e: self.set_mode("register"))
        set_chip(self.chip_login, True)
        set_chip(self.chip_register, False)

        self.card = card(
            ft.Column(
                [
                    ft.Row([self.chip_login, self.chip_register], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                    ft.Container(height=4),
                    self.name_f, self.email_f, self.pass_f, self.pass_hint, self.goal_dd,
                    self.message,
                    ft.Row([self.submit_btn]),
                    ft.Text(
                        "As senhas são guardadas apenas como hash PBKDF2 com salt individual no banco local.",
                        size=11, color=MUTED, text_align=ft.TextAlign.CENTER,
                    ),
                ],
                spacing=12,
            ),
            padding=24,
            border_color=BORDER,
        )
        self.root = ft.Container(
            expand=True,
            gradient=ft.RadialGradient(
                center=ft.Alignment(0, -1), radius=1.3,
                colors=[ft.Colors.with_opacity(0.14, NEON), BG],
            ),
            content=ft.Column(
                [
                    ft.Container(height=36),
                    ft.Row([book_logo(92)], alignment=ft.MainAxisAlignment.CENTER),
                    ft.Text("Livro Azul", size=34, weight=ft.FontWeight.W_900, color=NEON,
                            text_align=ft.TextAlign.CENTER),
                    ft.Text("Estude com foco. Conquiste sua aprovação.", size=14, color=MUTED,
                            text_align=ft.TextAlign.CENTER),
                    ft.Container(height=10),
                    ft.ResponsiveRow(
                        [ft.Container(self.card, col={"xs": 12, "sm": 10, "md": 6, "lg": 4})],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    ft.Container(height=120),
                ],
                scroll=ft.ScrollMode.AUTO,
                expand=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

    def set_mode(self, mode):
        self.mode = mode
        is_reg = mode == "register"
        self.name_f.visible = is_reg
        self.goal_dd.visible = is_reg
        self.pass_hint.visible = is_reg
        self.submit_btn.text = "Criar conta" if is_reg else "Entrar"
        self.submit_btn.icon = ft.Icons.PERSON_ADD if is_reg else ft.Icons.LOGIN
        set_chip(self.chip_login, not is_reg)
        set_chip(self.chip_register, is_reg)
        self._show("")
        upd(self.card)

    def reset(self):
        self.pass_f.value = ""
        self.name_f.value = ""
        self.set_mode("login")

    def _show(self, text, color=DANGER):
        self.message.value = text
        self.message.color = color
        upd(self.message)

    def _busy(self, busy):
        self.submit_btn.disabled = busy
        self.submit_btn.text = "Verificando…" if busy else ("Criar conta" if self.mode == "register" else "Entrar")
        upd(self.submit_btn)

    def _submit(self, e=None):
        if self.submit_btn.disabled:
            return
        self._show("")
        self._busy(True)
        services = self.ctx.services
        registered = self.mode == "register"
        try:
            if registered:
                user = services.auth.register(
                    self.name_f.value, self.email_f.value, self.pass_f.value, self.goal_dd.value
                )
            else:
                user = services.auth.login(self.email_f.value, self.pass_f.value)
        except (ValidationError, AuthenticationError) as exc:
            self._busy(False)
            self._show(str(exc))
            return
        except StorageError:
            self._busy(False)
            self._show("Não foi possível acessar o banco de dados. Verifique a pasta 'data' e tente novamente.")
            return
        except LivroAzulError:
            self._busy(False)
            self._show("Não foi possível concluir a operação. Tente novamente.")
            return
        self._busy(False)
        self.pass_f.value = ""
        self.on_success(user, registered)
