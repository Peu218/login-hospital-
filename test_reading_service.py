import unittest

from models.errors import TimerStateError, ValidationError
from services.reading_service import (
    DISTRACTED, IDLE, READING, ReadingTracker, count_words, estimate_reading_seconds,
)
from tests.helpers import FakeClock


class EstimateTests(unittest.TestCase):
    def test_texto_vazio(self):
        self.assertEqual(estimate_reading_seconds("", 200), 0)
        self.assertEqual(estimate_reading_seconds(None, 200), 0)
        self.assertEqual(count_words("   "), 0)

    def test_estimativa(self):
        text = " ".join(["palavra"] * 200)
        self.assertEqual(estimate_reading_seconds(text, 200), 60)
        self.assertEqual(estimate_reading_seconds(text, 100), 120)

    def test_velocidade_invalida(self):
        for wpm in (0, -1, 10, 5000, "200"):
            with self.subTest(wpm=wpm):
                with self.assertRaises(ValidationError):
                    estimate_reading_seconds("a b c", wpm)


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.tracker = ReadingTracker(clock=self.clock)

    def test_efetivo_e_distracao_sao_separados(self):
        self.tracker.start()
        self.clock.advance(100)
        self.tracker.distract()
        self.clock.advance(40)
        self.tracker.start()
        self.clock.advance(60)
        summary = self.tracker.stop()
        self.assertEqual((summary.effective, summary.distraction), (160, 40))
        self.assertAlmostEqual(summary.efficiency, 0.8)
        self.assertEqual(self.tracker.state, IDLE)

    def test_sessao_vazia_tem_aproveitamento_indefinido(self):
        self.tracker.start()
        summary = self.tracker.stop()
        self.assertIsNone(summary.efficiency)

    def test_distrair_sem_estar_lendo_e_recusado(self):
        with self.assertRaises(TimerStateError):
            self.tracker.distract()

    def test_iniciar_duas_vezes_nao_duplica(self):
        self.assertTrue(self.tracker.start())
        self.clock.advance(10)
        self.assertFalse(self.tracker.start())
        self.assertEqual(self.tracker.snapshot().effective, 10)

    def test_parar_sem_iniciar(self):
        self.assertIsNone(self.tracker.stop())

    def test_nova_sessao_zera_contadores(self):
        self.tracker.start()
        self.clock.advance(50)
        self.tracker.stop()
        self.tracker.start()
        self.clock.advance(5)
        self.assertEqual(self.tracker.snapshot().effective, 5)

    def test_pop_deltas_entrega_cada_segundo_uma_unica_vez(self):
        self.tracker.start()
        self.clock.advance(30)
        self.assertEqual(self.tracker.pop_deltas(), (30, 0))
        self.assertEqual(self.tracker.pop_deltas(), (0, 0))
        self.tracker.distract()
        self.clock.advance(12)
        self.assertEqual(self.tracker.pop_deltas(), (0, 12))
        self.assertEqual(self.tracker.state, DISTRACTED)


if __name__ == "__main__":
    unittest.main()
