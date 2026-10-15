import unittest

from models.errors import DeepFocusLockedError, TimerStateError
from services.timer_service import IDLE, PAUSED, RUNNING, PomodoroTimer
from tests.helpers import FakeClock


class TimerTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.timer = PomodoroTimer(clock=self.clock, focus_minutes=25)

    def test_estado_inicial(self):
        self.assertEqual((self.timer.state, self.timer.mode), (IDLE, "foco"))
        self.assertEqual(self.timer.remaining(), 25 * 60)

    def test_iniciar_pausar_retomar(self):
        self.assertTrue(self.timer.start())
        self.clock.advance(60)
        self.assertTrue(self.timer.pause())
        self.assertEqual(self.timer.state, PAUSED)
        self.assertEqual(self.timer.remaining(), 24 * 60)
        self.clock.advance(500)
        self.assertEqual(self.timer.remaining(), 24 * 60)
        self.assertTrue(self.timer.start())
        self.clock.advance(60)
        self.assertEqual(self.timer.remaining(), 23 * 60)

    def test_nao_inicia_duas_contagens(self):
        self.assertTrue(self.timer.start())
        self.clock.advance(10)
        self.assertFalse(self.timer.start())
        self.assertEqual(self.timer.remaining(), 25 * 60 - 10)

    def test_tempo_baseado_no_relogio_e_nao_no_numero_de_ticks(self):
        self.timer.start()
        self.clock.advance(37)
        self.timer.poll()
        self.assertEqual(self.timer.remaining(), 25 * 60 - 37)

    def test_nunca_fica_negativo_e_conclui(self):
        self.timer.set_focus_minutes(1)
        self.timer.start()
        self.clock.advance(500)
        self.assertEqual(self.timer.remaining(), 0)
        event = self.timer.poll()
        self.assertEqual(event.kind, "focus_completed")
        self.assertEqual(self.timer.state, IDLE)
        self.assertGreaterEqual(self.timer.remaining(), 0)
        self.assertEqual(self.timer.completed_sessions, 1)
        self.assertEqual(self.timer.mode, "curta")
        self.assertIsNone(self.timer.poll())

    def test_conclusao_conta_so_o_tempo_real_do_foco(self):
        self.timer.set_focus_minutes(1)
        self.timer.start()
        self.clock.advance(500)
        self.timer.poll()
        self.assertEqual(self.timer.pop_focus_seconds(), 60)
        self.assertEqual(self.timer.pop_focus_seconds(), 0)

    def test_pausa_longa_a_cada_quatro_pomodoros(self):
        self.timer.set_focus_minutes(1)
        for i in range(1, 5):
            self.timer.set_mode("foco")
            self.timer.start()
            self.clock.advance(61)
            event = self.timer.poll()
            self.assertEqual(event.next_mode, "longa" if i == 4 else "curta")

    def test_pausa_nao_acumula_tempo_de_foco(self):
        self.timer.set_mode("curta")
        self.timer.start()
        self.clock.advance(120)
        self.assertEqual(self.timer.pop_focus_seconds(), 0)

    def test_pausar_nao_registra_conclusao(self):
        self.timer.start()
        self.clock.advance(100)
        self.timer.pause()
        self.assertEqual(self.timer.completed_sessions, 0)
        self.assertEqual(self.timer.pop_focus_seconds(), 100)

    def test_reiniciar(self):
        self.timer.start()
        self.clock.advance(100)
        self.timer.reset()
        self.assertEqual((self.timer.state, self.timer.remaining()), (IDLE, 25 * 60))

    def test_trocar_modo_ou_duracao_com_cronometro_rodando_e_recusado(self):
        self.timer.start()
        with self.assertRaises(TimerStateError):
            self.timer.set_mode("curta")
        with self.assertRaises(TimerStateError):
            self.timer.set_focus_minutes(30)

    def test_duracao_invalida(self):
        for value in (0, -5, 181, "25", 2.5):
            with self.subTest(value=value):
                with self.assertRaises(TimerStateError):
                    self.timer.set_focus_minutes(value)

    def test_mudar_duracao_atualiza_o_relogio(self):
        self.timer.set_focus_minutes(50)
        self.assertEqual(self.timer.remaining(), 50 * 60)


class DeepFocusTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.timer = PomodoroTimer(clock=self.clock, focus_minutes=10)

    def test_ativar_inicia_o_cronometro_em_modo_foco(self):
        self.timer.set_mode("curta")
        self.timer.activate_deep_focus()
        self.assertEqual((self.timer.mode, self.timer.state, self.timer.deep_focus), ("foco", RUNNING, True))

    def test_bloqueia_pausa_reset_troca_de_modo_e_desativacao(self):
        self.timer.activate_deep_focus()
        self.clock.advance(30)
        with self.assertRaises(DeepFocusLockedError):
            self.timer.pause()
        with self.assertRaises(DeepFocusLockedError):
            self.timer.reset()
        with self.assertRaises(DeepFocusLockedError):
            self.timer.set_mode("curta")
        with self.assertRaises(DeepFocusLockedError):
            self.timer.deactivate_deep_focus()
        self.assertTrue(self.timer.is_deep_locked())
        self.assertEqual(self.timer.remaining(), 10 * 60 - 30)

    def test_libera_automaticamente_ao_zerar(self):
        self.timer.activate_deep_focus()
        self.clock.advance(10 * 60)
        event = self.timer.poll()
        self.assertTrue(event.deep_focus)
        self.assertFalse(self.timer.deep_focus)
        self.assertFalse(self.timer.is_deep_locked())
        self.timer.pause()
        self.timer.reset()

    def test_ativar_em_pausa_em_andamento_e_recusado(self):
        self.timer.set_mode("curta")
        self.timer.start()
        with self.assertRaises(TimerStateError):
            self.timer.activate_deep_focus()


if __name__ == "__main__":
    unittest.main()
