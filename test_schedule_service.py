import unittest

from models.errors import NotFoundError, ScheduleConflictError, ValidationError
from tests.helpers import DbTestCase


class ScheduleTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.make_user()

    def test_adicionar_e_listar(self):
        entry = self.schedule.add(self.user.id, "Segunda", "Português", "19:00", "20:30")
        self.assertEqual(entry.shift, "Noite")
        self.assertEqual(entry.time_label, "19:00–20:30")
        self.assertEqual(self.schedule.list_by_day(self.user.id)["Segunda"][0].subject, "Português")

    def test_campos_obrigatorios_e_formatos(self):
        bad = [
            ("Segunda", "", "19:00", "20:00"),
            ("Segunda", "X", "25:00", "26:00"),
            ("Segunda", "X", "abc", "20:00"),
            ("Segunda", "X", "19:00", "19:00"),
            ("Segunda", "X", "20:00", "19:00"),
            ("Feriado", "X", "19:00", "20:00"),
            ("Segunda", "a" * 61, "19:00", "20:00"),
        ]
        for args in bad:
            with self.subTest(args=args):
                with self.assertRaises(ValidationError):
                    self.schedule.add(self.user.id, *args)
        self.assertEqual(self.schedule.count(self.user.id), 0)

    def test_horario_sem_zero_a_esquerda_e_normalizado(self):
        entry = self.schedule.add(self.user.id, "Terça", "Mat", "9:05", "10:00")
        self.assertEqual(entry.start, "09:05")

    def test_conflito_de_horario_e_recusado(self):
        self.schedule.add(self.user.id, "Segunda", "Português", "19:00", "20:30")
        with self.assertRaises(ScheduleConflictError) as ctx:
            self.schedule.add(self.user.id, "Segunda", "Matemática", "20:00", "21:00")
        self.assertIn("Português", str(ctx.exception))
        self.assertEqual(self.schedule.count(self.user.id), 1)

    def test_horarios_encostados_nao_conflitam(self):
        self.schedule.add(self.user.id, "Segunda", "A", "19:00", "20:00")
        self.schedule.add(self.user.id, "Segunda", "B", "20:00", "21:00")
        self.schedule.add(self.user.id, "Terça", "C", "19:00", "20:00")
        self.assertEqual(self.schedule.count(self.user.id), 3)

    def test_editar_nao_conflita_consigo_mesmo(self):
        e = self.schedule.add(self.user.id, "Segunda", "A", "19:00", "20:00")
        updated = self.schedule.update(self.user.id, e.id, "Segunda", "A2", "19:00", "20:30")
        self.assertEqual((updated.subject, updated.end), ("A2", "20:30"))

    def test_editar_com_conflito_nao_altera_registro(self):
        self.schedule.add(self.user.id, "Segunda", "A", "19:00", "20:00")
        b = self.schedule.add(self.user.id, "Segunda", "B", "21:00", "22:00")
        with self.assertRaises(ScheduleConflictError):
            self.schedule.update(self.user.id, b.id, "Segunda", "B", "19:30", "20:30")
        self.assertEqual(self.schedule_repo.get(self.user.id, b.id).start, "21:00")

    def test_excluir(self):
        e = self.schedule.add(self.user.id, "Segunda", "A", "19:00", "20:00")
        self.schedule.delete(self.user.id, e.id)
        self.assertEqual(self.schedule.count(self.user.id), 0)
        with self.assertRaises(NotFoundError):
            self.schedule.delete(self.user.id, e.id)

    def test_isolamento_entre_usuarios(self):
        other = self.make_user(name="Beto", email="beto@x.com")
        mine = self.schedule.add(self.user.id, "Segunda", "Minha", "19:00", "20:00")
        self.schedule.add(other.id, "Segunda", "Dele", "19:00", "20:00")
        self.assertEqual(self.schedule.count(self.user.id), 1)
        with self.assertRaises(NotFoundError):
            self.schedule.delete(other.id, mine.id)
        with self.assertRaises(NotFoundError):
            self.schedule.update(other.id, mine.id, "Terça", "Hack", "10:00", "11:00")
        self.assertEqual(self.schedule_repo.get(self.user.id, mine.id).subject, "Minha")


class AutoGenerateTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.make_user()

    def _assert_no_overlap(self):
        from services.schedule_service import overlaps
        from models.validation import time_to_minutes as m
        for day, entries in self.schedule.list_by_day(self.user.id).items():
            for i, a in enumerate(entries):
                for b in entries[i + 1:]:
                    self.assertFalse(overlaps(m(a.start), m(a.end), m(b.start), m(b.end)), f"{day}: {a} x {b}")

    def test_gera_semana_completa_sem_conflitos(self):
        report = self.schedule.generate(self.user.id, ["Direito", "Português", "Mat"], "Noite")
        self.assertEqual(report.warnings, [])
        self.assertEqual(report.created, 5 * 2 + 2 + 1)
        self._assert_no_overlap()

    def test_sem_materias_usa_padrao(self):
        report = self.schedule.generate(self.user.id, [], "Tarde")
        self.assertGreater(report.created, 0)

    def test_turno_invalido(self):
        with self.assertRaises(ValidationError):
            self.schedule.generate(self.user.id, ["A"], "Madrugada")

    def test_manter_existente_nao_sobrescreve_nem_conflita_e_avisa(self):
        self.schedule.add(self.user.id, "Segunda", "Reunião", "19:00", "22:30")
        report = self.schedule.generate(self.user.id, ["A", "B"], "Noite", replace=False)
        self.assertTrue(any("Segunda" in w for w in report.warnings))
        self.assertEqual(self.schedule.list_by_day(self.user.id)["Segunda"][0].subject, "Reunião")
        self.assertEqual(len(self.schedule.list_by_day(self.user.id)["Segunda"]), 1)
        self._assert_no_overlap()

    def test_horario_alternativo_do_turno_e_usado_quando_o_primeiro_esta_ocupado(self):
        self.schedule.add(self.user.id, "Segunda", "Ocupado", "19:00", "20:30")
        report = self.schedule.generate(self.user.id, ["A", "B"], "Noite", replace=False)
        monday = self.schedule.list_by_day(self.user.id)["Segunda"]
        self.assertEqual(len(monday), 2)
        self.assertEqual(len(report.warnings), 1)
        self._assert_no_overlap()

    def test_substituir_apaga_o_anterior_apenas_do_usuario(self):
        other = self.make_user(name="Beto", email="beto@x.com")
        self.schedule.add(other.id, "Segunda", "Dele", "19:00", "20:00")
        self.schedule.add(self.user.id, "Segunda", "Antigo", "19:00", "20:00")
        self.schedule.generate(self.user.id, ["Novo"], "Noite", replace=True)
        subjects = [e.subject for d in self.schedule.list_by_day(self.user.id).values() for e in d]
        self.assertNotIn("Antigo", subjects)
        self.assertEqual(self.schedule.count(other.id), 1)

    def test_tarde_mais_noite(self):
        report = self.schedule.generate(self.user.id, ["A", "B", "C"], "Tarde + Noite")
        self.assertEqual(report.warnings, [])
        shifts = {e.shift for d in self.schedule.list_by_day(self.user.id).values() for e in d}
        self.assertTrue({"Tarde", "Noite"} <= shifts)


if __name__ == "__main__":
    unittest.main()
