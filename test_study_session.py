import unittest

from models.errors import StorageError
from services.study_session import StudySession
from services.timer_service import PomodoroTimer
from tests.helpers import DbTestCase


class StudySessionTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.make_user()
        self.timer = PomodoroTimer(clock=self.clock, focus_minutes=1)
        self.session = StudySession(self.user, self.stats, timer=self.timer, clock=self.clock, flush_interval=15)
        self.reader = self.session.reader

    def totals(self):
        from datetime import date
        today = date.today().isoformat()
        return self.log_repo.totals_between(self.user.id, today, today).get(today, {})

    def test_pomodoro_concluido_registra_tempo_e_conclusao_uma_vez(self):
        self.timer.start()
        self.clock.advance(61)
        events = self.session.tick()
        self.assertEqual([e.kind for e in events], ["timer_focus_completed"])
        self.assertEqual(self.totals()["pomodoro"], 60)
        self.assertEqual(self.log_repo.completed_count(self.user.id), 1)
        self.assertEqual(self.session.tick(), [])
        self.assertEqual(self.log_repo.completed_count(self.user.id), 1)

    def test_fim_de_pausa_nao_conta_como_pomodoro_concluido(self):
        self.timer.set_mode("curta")
        self.timer.start()
        self.clock.advance(5 * 60 + 1)
        events = self.session.tick()
        self.assertEqual([e.kind for e in events], ["timer_break_completed"])
        self.assertEqual(self.log_repo.completed_count(self.user.id), 0)
        self.assertEqual(self.totals(), {})

    def test_pausar_nao_conta_como_sessao_concluida_mas_guarda_o_tempo(self):
        self.timer.start()
        self.clock.advance(20)
        self.timer.pause()
        self.session.flush()
        self.assertEqual(self.totals()["pomodoro"], 20)
        self.assertEqual(self.log_repo.completed_count(self.user.id), 0)

    def test_gravacao_periodica(self):
        self.timer.start()
        self.clock.advance(10)
        self.session.tick()
        self.assertEqual(self.totals(), {})
        self.clock.advance(10)
        self.session.tick()
        self.assertEqual(self.totals()["pomodoro"], 20)

    def test_fechar_sessao_grava_o_pendente(self):
        self.timer.start()
        self.clock.advance(7)
        self.session.close()
        self.assertEqual(self.totals()["pomodoro"], 7)
        self.assertEqual(self.session.tick(), [])

    def test_leitura_nao_e_contada_em_dobro_durante_o_pomodoro(self):
        self.timer.set_focus_minutes(10)
        self.timer.start()
        self.reader.start()
        self.clock.advance(60)
        self.session.tick()
        self.session.flush()
        totals = self.totals()
        self.assertEqual(totals["pomodoro"], 60)
        self.assertNotIn("leitura", totals)

    def test_leitura_e_distracao_sem_pomodoro(self):
        self.reader.start()
        self.clock.advance(50)
        self.reader.distract()
        self.clock.advance(20)
        self.session.flush()
        totals = self.totals()
        self.assertEqual((totals["leitura"], totals["distracao"]), (50, 20))

    def test_meta_diaria_avisa_uma_unica_vez(self):
        self.stats.set_daily_goal(self.user, 30)
        session = StudySession(self.user, self.stats, timer=self.timer, clock=self.clock, flush_interval=1)
        self.stats.record_seconds(self.user.id, "pomodoro", 1700)
        self.timer.set_focus_minutes(10)
        self.timer.start()
        self.clock.advance(200)
        kinds = [e.kind for e in session.tick()]
        self.assertEqual(kinds.count("goal_reached"), 1)
        self.clock.advance(5)
        self.assertNotIn("goal_reached", [e.kind for e in session.tick()])

    def test_meta_ja_atingida_antes_de_abrir_nao_dispara_aviso(self):
        self.stats.record_seconds(self.user.id, "pomodoro", 8000)
        session = StudySession(self.user, self.stats, timer=self.timer, clock=self.clock, flush_interval=1)
        self.timer.start()
        self.clock.advance(5)
        self.assertNotIn("goal_reached", [e.kind for e in session.tick()])

    def test_falha_de_gravacao_nao_perde_dados_e_avisa_uma_vez(self):
        self.timer.set_focus_minutes(10)
        self.timer.start()
        self.clock.advance(30)
        original = self.stats.record_seconds
        calls = {"fail": True}

        def flaky(*args, **kwargs):
            if calls["fail"]:
                raise StorageError("falha simulada")
            return original(*args, **kwargs)

        self.stats.record_seconds = flaky
        first = self.session.flush()
        second = self.session.flush()
        self.assertEqual([e.kind for e in first], ["storage_error"])
        self.assertEqual(second, [])
        calls["fail"] = False
        self.session.flush()
        self.assertEqual(self.totals()["pomodoro"], 30)


if __name__ == "__main__":
    unittest.main()
