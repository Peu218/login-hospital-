import re

import flet as ft

from models.constants import AUTO_SHIFTS, DAYS, SHIFTS, SLOTS
from models.errors import LivroAzulError, StorageError, ValidationError
from views.components import card, dropdown, empty_state, field, neon_button, section_title, upd
from views.theme import BG, BORDER, BORDER_SOFT, DANGER, FIELD_BG, MUTED, NEON, OK, TEXT, WARN

STORAGE_MSG = "Não foi possível acessar o banco de dados agora."


class CalendarView:
    key = "calendar"

    def __init__(self, ctx):
        self.ctx = ctx
        self.subject_f = field("Matéria", prefix_icon=ft.Icons.SCHOOL, max_length=60, col={"xs": 12, "md": 4})
        self.day_dd = dropdown("Dia", DAYS, value="Segunda", col={"xs": 6, "md": 2})
        self.shift_dd = dropdown("Turno rápido", SHIFTS, value="Noite", on_change=self._shift_changed,
                                 col={"xs": 6, "md": 2})
        self.start_f = field("Início (HH:MM)", value="19:00", max_length=5, col={"xs": 6, "md": 2})
        self.end_f = field("Fim (HH:MM)", value="20:30", max_length=5, col={"xs": 6, "md": 2})
        self.form_msg = ft.Text("", size=12, color=DANGER)
        self.auto_subjects_f = field(
            "Matérias do cronograma (separe por vírgula; as mais difíceis primeiro)",
            hint_text="Ex.: Direito Penal, Português, Matemática",
            col={"xs": 12, "md": 6},
        )
        self.auto_shift_dd = dropdown("Turno preferido", AUTO_SHIFTS, value="Noite", col={"xs": 12, "md": 3})
        self.info = ft.Container(visible=False)
        self.grid = ft.ResponsiveRow(spacing=12, run_spacing=12)

        add_btn = neon_button("Adicionar", ft.Icons.ADD, self._add, expand=True)
        gen_btn = neon_button("Gerar Automático", ft.Icons.AUTO_AWESOME, self._generate)
        clear_btn = ft.IconButton(ft.Icons.DELETE_SWEEP, icon_color=DANGER, tooltip="Limpar todo o calendário",
                                  on_click=self._clear_click)
        self.root = ft.Column(
            [
                card(
                    ft.Column(
                        [
                            section_title(ft.Icons.CALENDAR_MONTH, "Calendário de estudos",
                                          "Edite manualmente ou deixe o Livrinho sugerir sua semana"),
                            ft.ResponsiveRow(
                                [self.subject_f, self.day_dd, self.shift_dd, self.start_f, self.end_f],
                                spacing=10, run_spacing=10,
                            ),
                            ft.Row([add_btn], alignment=ft.MainAxisAlignment.START),
                            self.form_msg,
                            ft.Divider(color=BORDER_SOFT),
                            ft.ResponsiveRow(
                                [self.auto_subjects_f, self.auto_shift_dd,
                                 ft.Container(ft.Row([gen_btn, clear_btn], spacing=6, wrap=True),
                                              col={"xs": 12, "md": 3})],
                                spacing=10, run_spacing=10,
                            ),
                        ],
                        spacing=12,
                    ),
                    padding=20, border_color=BORDER,
                ),
                self.info,
                self.grid,
            ],
            spacing=16,
        )

    @property
    def svc(self):
        return self.ctx.services.schedule

    @property
    def uid(self):
        return self.ctx.user.id

    def _error(self, text, color=DANGER):
        self.form_msg.value = text
        self.form_msg.color = color
        upd(self.form_msg)

    def _fail(self, exc):
        self._error(STORAGE_MSG if isinstance(exc, StorageError) else str(exc))

    def refresh(self, push=True):
        if self.ctx.user is None:
            return
        try:
            data = self.svc.list_by_day(self.uid)
        except LivroAzulError as exc:
            self._fail(exc)
            return
        total = sum(len(v) for v in data.values())
        self.info.visible = total == 0
        self.info.content = empty_state(
            ft.Icons.EVENT_AVAILABLE,
            "Seu calendário está vazio. Adicione uma matéria acima ou use o Gerar Automático para receber uma sugestão.",
        ) if total == 0 else None
        self.grid.controls = [self._day_card(day, data[day]) for day in DAYS]
        if push and self.ctx.is_active(self.key):
            upd(self.root)

    def _day_card(self, day, entries):
        body = [self._tile(e) for e in entries] or [
            ft.Text("Dia livre.", size=12, color=MUTED, italic=True)
        ]
        badge = ft.Container(
            content=ft.Text(str(len(entries)), size=11, color=BG, weight=ft.FontWeight.BOLD),
            bgcolor=NEON, border_radius=10, padding=ft.padding.symmetric(horizontal=8, vertical=2),
            visible=bool(entries),
        )
        return card(
            ft.Column(
                [ft.Row([ft.Text(day, size=15, weight=ft.FontWeight.BOLD, color=NEON), badge],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN), *body],
                spacing=8,
            ),
            padding=14, col={"xs": 12, "sm": 6, "lg": 3},
        )

    def _tile(self, entry):
        return ft.Container(
            bgcolor=FIELD_BG, border=ft.border.all(1, BORDER_SOFT), border_radius=10,
            padding=ft.padding.only(left=10, top=6, bottom=6, right=2),
            content=ft.Row(
                [
                    ft.Column(
                        [ft.Text(entry.subject, size=13, weight=ft.FontWeight.BOLD, color=TEXT),
                         ft.Text(f"{entry.shift} • {entry.time_label}", size=11, color=MUTED)],
                        spacing=1, expand=True,
                    ),
                    ft.IconButton(ft.Icons.EDIT, icon_size=17, icon_color=NEON, tooltip="Editar",
                                  on_click=lambda e, en=entry: self._edit(en)),
                    ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_size=17, icon_color=DANGER, tooltip="Excluir",
                                  on_click=lambda e, en=entry: self._delete(en)),
                ],
                spacing=0,
            ),
        )

    def _shift_changed(self, e):
        slot = SLOTS.get(self.shift_dd.value)
        if slot:
            self.start_f.value, self.end_f.value = slot[0]
            upd(self.start_f)
            upd(self.end_f)

    def _add(self, e):
        try:
            self.svc.add(self.uid, self.day_dd.value, self.subject_f.value, self.start_f.value, self.end_f.value)
        except LivroAzulError as exc:
            self._fail(exc)
            return
        self.subject_f.value = ""
        upd(self.subject_f)
        self._error("")
        self.refresh()
        self.ctx.say_key("schedule_add")

    def _delete(self, entry):
        try:
            self.svc.delete(self.uid, entry.id)
        except LivroAzulError as exc:
            self._fail(exc)
        self.refresh()
        self.ctx.say_key("schedule_del")

    def _edit(self, entry):
        subject = field("Matéria", value=entry.subject, max_length=60)
        day = dropdown("Dia", DAYS, value=entry.day)
        start = field("Início (HH:MM)", value=entry.start, max_length=5)
        end = field("Fim (HH:MM)", value=entry.end, max_length=5)
        error = ft.Text("", size=12, color=DANGER)

        def save(_):
            try:
                self.svc.update(self.uid, entry.id, day.value, subject.value, start.value, end.value)
            except LivroAzulError as exc:
                error.value = STORAGE_MSG if isinstance(exc, StorageError) else str(exc)
                upd(error)
                return
            self.ctx.close_dialog(dlg)
            self.refresh()
            self.ctx.say_key("schedule_edit")

        dlg = ft.AlertDialog(
            modal=True, bgcolor="#14141D", shape=ft.RoundedRectangleBorder(radius=16),
            title=ft.Row([ft.Icon(ft.Icons.EDIT, color=NEON), ft.Text("Editar matéria", color=TEXT)], spacing=10),
            content=ft.Container(width=360, content=ft.Column([subject, day, start, end, error], tight=True, spacing=12)),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda _: self.ctx.close_dialog(dlg), style=ft.ButtonStyle(color=MUTED)),
                ft.ElevatedButton("Salvar", icon=ft.Icons.SAVE, on_click=save, style=ft.ButtonStyle(bgcolor=NEON, color=BG)),
            ],
        )
        self.ctx.open_dialog(dlg)

    def _generate(self, e):
        subjects = [s for s in re.split(r"[,;\n]", self.auto_subjects_f.value or "") if s.strip()]
        shift = self.auto_shift_dd.value or "Noite"
        try:
            existing = self.svc.count(self.uid)
        except LivroAzulError as exc:
            self._fail(exc)
            return
        if existing == 0:
            self._do_generate(subjects, shift, replace=True)
            return

        def actions(dlg):
            def choose(replace):
                def handler(_):
                    self.ctx.close_dialog(dlg)
                    self._do_generate(subjects, shift, replace=replace)
                return handler
            return [
                ft.TextButton("Cancelar", on_click=lambda _: self.ctx.close_dialog(dlg), style=ft.ButtonStyle(color=MUTED)),
                ft.TextButton("Manter e preencher horários livres", on_click=choose(False), style=ft.ButtonStyle(color=NEON)),
                ft.ElevatedButton("Substituir tudo", on_click=choose(True), style=ft.ButtonStyle(bgcolor=DANGER, color=BG)),
            ]

        dlg = self.ctx.make_dialog(
            "Você já tem matérias cadastradas",
            f"Existem {existing} registro(s) no calendário. Deseja substituí-los pelo cronograma novo ou "
            "manter o que existe e preencher apenas os horários livres?",
            icon=ft.Icons.WARNING_AMBER_ROUNDED, icon_color=WARN, button=None, actions=actions,
        )
        self.ctx.open_dialog(dlg)

    def _do_generate(self, subjects, shift, replace):
        try:
            report = self.svc.generate(self.uid, subjects, shift, replace=replace)
        except LivroAzulError as exc:
            self._fail(exc)
            return
        self._error("")
        self.refresh()
        if report.created == 0:
            self._error("Nenhum horário livre foi encontrado no turno escolhido. Libere horários ou escolha outro turno.", WARN)
            self.ctx.say("Não encontrei horários livres nesse turno. Tente outro turno! 🕒")
            return
        self.ctx.say_key("schedule_auto", seconds=11)
        if report.warnings:
            body = f"{report.created} bloco(s) criado(s). Não foi possível encaixar:\n\n" + "\n".join(f"• {w}" for w in report.warnings)
            self.ctx.open_dialog(self.ctx.make_dialog("Alguns horários ficaram sem vaga", body,
                                                      icon=ft.Icons.INFO_OUTLINE, icon_color=WARN))

    def _clear_click(self, e):
        def actions(dlg):
            def confirm(_):
                self.ctx.close_dialog(dlg)
                try:
                    self.svc.clear(self.uid)
                except LivroAzulError as exc:
                    self._fail(exc)
                self.refresh()
                self.ctx.say_key("schedule_clear")
            return [
                ft.TextButton("Cancelar", on_click=lambda _: self.ctx.close_dialog(dlg), style=ft.ButtonStyle(color=MUTED)),
                ft.ElevatedButton("Apagar tudo", on_click=confirm, style=ft.ButtonStyle(bgcolor=DANGER, color=BG)),
            ]
        self.ctx.open_dialog(self.ctx.make_dialog(
            "Limpar o calendário?", "Todos os registros do calendário serão apagados. Esta ação não pode ser desfeita.",
            icon=ft.Icons.DELETE_SWEEP, icon_color=DANGER, button=None, actions=actions,
        ))
