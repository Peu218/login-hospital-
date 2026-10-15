import importlib.util
import sys
import unittest
from unittest.mock import MagicMock

from tests import fake_flet

if importlib.util.find_spec("flet") is None:
    sys.modules["flet"] = fake_flet.build_module()

from app import LivroAzulApp, create_services
from services.study_session import SessionEvent
from tests.helpers import DbTestCase, GOOD_PASSWORD


class UiWiringTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.services = create_services(self.tmp / "ui.db", legacy_files=(), iterations=1000)
        self.page = MagicMock()
        self.page.width = 800
        self.app = LivroAzulApp(self.page, self.services)
        self.addCleanup(self.app.shutdown)
        self.app.start()

    def register(self):
        login = self.app.login
        login.set_mode("register")
        login.submit_btn.disabled = False
        login.name_f.value = "Ana Teste"
        login.email_f.value = "ana@exemplo.com"
        login.pass_f.value = GOOD_PASSWORD
        login.goal_dd.value = "Faculdade"
        login._submit()

    def test_login_com_dados_invalidos_mostra_mensagem_e_nao_entra(self):
        login = self.app.login
        login.submit_btn.disabled = False
        login.email_f.value = "x"
        login.pass_f.value = "y"
        login._submit()
        self.assertIsNone(self.app.ctx.user)
        self.assertIn("incorretos", login.message.value)

    def test_cadastro_abre_o_painel(self):
        self.register()
        self.assertEqual(self.app.ctx.user.name, "Ana Teste")
        self.assertIsNotNone(self.app.ctx.session)
        self.assertEqual(self.app.ctx.active_tab, "pomodoro")
        for key in ("calendar", "stats", "reading", "pomodoro"):
            self.app.dashboard.show_tab(key)
            self.assertEqual(self.app.ctx.active_tab, key)

    def test_pomodoro_e_deep_focus_bloqueiam_saida(self):
        self.register()
        view = self.app.dashboard.views["pomodoro"]
        view._start()
        self.assertTrue(self.app.ctx.session.timer.is_running())
        view._pause()
        self.assertFalse(self.app.ctx.session.timer.is_running())
        view._activate_deep()
        timer = self.app.ctx.session.timer
        self.assertTrue(timer.is_deep_locked())
        self.page.open.reset_mock()
        view._pause()
        view._reset()
        view._mode_handler("curta")(None)
        view._pause_tap_guard(None)
        self.assertEqual(self.page.open.call_count, 4)
        self.app.logout()
        self.assertIsNotNone(self.app.ctx.session)
        self.assertTrue(timer.is_deep_locked())

    def test_calendario_adicionar_conflito_gerar_editar(self):
        self.register()
        view = self.app.dashboard.views["calendar"]
        self.app.dashboard.show_tab("calendar")
        view.subject_f.value = "Direito"
        view.day_dd.value = "Segunda"
        view.start_f.value, view.end_f.value = "19:00", "20:30"
        view._add(None)
        uid = self.app.ctx.user.id
        self.assertEqual(self.services.schedule.count(uid), 1)
        view.subject_f.value = "Outra"
        view.start_f.value, view.end_f.value = "20:00", "21:00"
        view._add(None)
        self.assertEqual(self.services.schedule.count(uid), 1)
        self.assertIn("Conflito", view.form_msg.value)
        self.page.open.reset_mock()
        view.auto_subjects_f.value = "A, B, C"
        view.auto_shift_dd.value = "Noite"
        view._generate(None)
        self.assertEqual(self.page.open.call_count, 1)
        view._do_generate(["A", "B", "C"], "Noite", replace=True)
        self.assertGreater(self.services.schedule.count(uid), 5)
        entry = self.services.schedule.repo.list_for_user(uid)[0]
        view._edit(entry)
        view._delete(entry)
        view._clear_click(None)

    def test_estatisticas_vazias_nao_inventam_dados(self):
        self.register()
        view = self.app.dashboard.views["stats"]
        view.refresh(push=False)
        self.assertEqual(view.eff_text.value, "—")
        self.assertEqual(view.total_text.value, "0s")
        self.assertIn("Ainda não há histórico", view.hist_note.value)

    def test_leitura_fluxo_completo(self):
        self.register()
        view = self.app.dashboard.views["reading"]
        view.area.value = "palavra " * 400
        view.wpm_slider.value = 200
        view._start()
        view._distract()
        view._start()
        view.on_tick()
        view._stop()
        self.assertEqual(view.status_text.value, "Parado")
        self.assertIn("2min", view.estimate_text.value)

    def test_eventos_da_sessao_sao_tratados(self):
        self.register()
        session = self.app.ctx.session
        events = [
            SessionEvent("timer_focus_completed", {"deep_focus": True, "sessions": 1, "minutes": 25, "next_mode": "curta"}),
            SessionEvent("timer_break_completed", {}),
            SessionEvent("goal_reached"),
            SessionEvent("storage_error"),
        ]
        self.app._handle_events(session, events)

    def test_logout_sem_deep_focus_volta_ao_login_e_grava_pendencias(self):
        self.register()
        view = self.app.dashboard.views["pomodoro"]
        view._start()
        self.app.logout()
        self.assertIsNone(self.app.ctx.session)
        self.assertIsNone(self.app.ctx.user)
        self.assertIs(self.app.holder.content, self.app.login.root)


if __name__ == "__main__":
    unittest.main()
