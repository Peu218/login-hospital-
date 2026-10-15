import unittest
from datetime import date, timedelta

from models.errors import ValidationError
from services.stats_service import StatsService, compute_efficiency
from tests.helpers import DbTestCase


class EfficiencyTests(unittest.TestCase):
    def test_sem_dados_nao_inventa_numero(self):
        self.assertIsNone(compute_efficiency(0, 0))

    def test_calculo(self):
        self.assertAlmostEqual(compute_efficiency(900, 100), 0.9)
        self.assertEqual(compute_efficiency(0, 60), 0.0)
        self.assertEqual(compute_efficiency(60, 0), 1.0)


class StatsTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.make_user()
        self.today = date(2026, 10, 12)
        self.stats = StatsService(self.log_repo, self.users, today=lambda: self.today)

    def test_usuario_novo_nao_tem_dados_demonstrativos(self):
        s = self.stats.summary(self.user.id, 120)
        self.assertEqual((s.study_sec, s.pomodoro_sec, s.reading_sec, s.distraction_sec), (0, 0, 0, 0))
        self.assertIsNone(s.efficiency)
        self.assertFalse(s.has_data_today)
        self.assertFalse(s.has_history)
        self.assertIsNone(s.previous_average_min)
        self.assertEqual(len(s.history), 7)
        self.assertTrue(all(p.minutes == 0 for p in s.history))
        self.assertEqual((s.completed_today, s.completed_total, s.goal_fraction), (0, 0, 0.0))

    def test_totais_e_aproveitamento(self):
        self.stats.record_seconds(self.user.id, "pomodoro", 1500)
        self.stats.record_seconds(self.user.id, "leitura", 300)
        self.stats.record_seconds(self.user.id, "distracao", 200)
        s = self.stats.summary(self.user.id, 120)
        self.assertEqual(s.study_sec, 1800)
        self.assertAlmostEqual(s.efficiency, 1800 / 2000)
        self.assertAlmostEqual(s.goal_fraction, 1800 / 7200)
        self.assertTrue(s.has_data_today)

    def test_registros_somam_no_mesmo_dia(self):
        for _ in range(3):
            self.stats.record_seconds(self.user.id, "pomodoro", 100)
        self.assertEqual(self.stats.summary(self.user.id, 120).pomodoro_sec, 300)

    def test_meta_limitada_a_100_por_cento(self):
        self.stats.record_seconds(self.user.id, "pomodoro", 99999)
        self.assertEqual(self.stats.summary(self.user.id, 30).goal_fraction, 1.0)

    def test_historico_e_media_dos_dias_anteriores(self):
        d = lambda n: self.today - timedelta(days=n)
        self.stats.record_seconds(self.user.id, "pomodoro", 60 * 60, day=d(1))
        self.stats.record_seconds(self.user.id, "leitura", 30 * 60, day=d(2))
        self.stats.record_seconds(self.user.id, "pomodoro", 3600, day=d(9))
        self.stats.record_seconds(self.user.id, "pomodoro", 600)
        s = self.stats.summary(self.user.id, 120)
        self.assertTrue(s.has_history)
        self.assertAlmostEqual(s.previous_average_min, (60 + 30) / 2)
        self.assertEqual(s.history[-1].day, self.today)
        self.assertAlmostEqual(s.history[-1].minutes, 10)
        self.assertAlmostEqual(s.history[-2].minutes, 60)
        self.assertAlmostEqual(sum(p.minutes for p in s.history), 100)

    def test_pomodoros_concluidos(self):
        self.stats.record_completed_pomodoro(self.user.id, 25)
        self.stats.record_completed_pomodoro(self.user.id, 50, deep_focus=True)
        s = self.stats.summary(self.user.id, 120, today=date.today())
        self.assertEqual((s.completed_today, s.completed_total), (2, 2))

    def test_entradas_invalidas(self):
        with self.assertRaises(ValidationError):
            self.stats.record_seconds(self.user.id, "outro", 10)
        with self.assertRaises(ValidationError):
            self.stats.record_seconds(self.user.id, "pomodoro", -5)
        with self.assertRaises(ValidationError):
            self.stats.record_seconds(self.user.id, "pomodoro", 1.5)
        with self.assertRaises(ValidationError):
            self.stats.record_completed_pomodoro(self.user.id, 0)

    def test_isolamento_entre_usuarios(self):
        other = self.make_user(name="Beto", email="beto@x.com")
        self.stats.record_seconds(self.user.id, "pomodoro", 500)
        self.stats.record_completed_pomodoro(self.user.id, 25)
        s = self.stats.summary(other.id, 120, today=date.today())
        self.assertEqual((s.study_sec, s.completed_total), (0, 0))

    def test_meta_diaria_persiste_e_valida(self):
        self.stats.set_daily_goal(self.user, 200)
        self.assertEqual(self.users.get(self.user.id).daily_goal_min, 200)
        for bad in (10, 1000, "100"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValidationError):
                    self.stats.set_daily_goal(self.user, bad)


if __name__ == "__main__":
    unittest.main()
