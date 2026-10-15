import random
import unittest

from models.validation import clean_text, time_to_minutes
from models.errors import ValidationError
from services.formatting import fmt_clock, fmt_duration, fmt_percent
from services.mascot_service import MESSAGES, pick


class FormattingTests(unittest.TestCase):
    def test_relogio(self):
        self.assertEqual(fmt_clock(0), "00:00")
        self.assertEqual(fmt_clock(1500), "25:00")
        self.assertEqual(fmt_clock(-5), "00:00")
        self.assertEqual(fmt_clock(3599.9), "59:59")

    def test_duracao(self):
        self.assertEqual(fmt_duration(45), "45s")
        self.assertEqual(fmt_duration(750), "12min 30s")
        self.assertEqual(fmt_duration(3900), "1h 05min")

    def test_percentual(self):
        self.assertEqual(fmt_percent(None), "—")
        self.assertEqual(fmt_percent(0.5), "50%")


class MascotTests(unittest.TestCase):
    def test_todas_as_mensagens_formatam_sem_erro(self):
        for key in MESSAGES:
            for seed in range(5):
                text = pick(key, rng=random.Random(seed), name="Pedro", time="10:00", n=2, min=25)
                self.assertTrue(text)
                self.assertNotIn("{", text)

    def test_chave_desconhecida(self):
        with self.assertRaises(KeyError):
            pick("nao_existe")

    def test_substitui_variaveis(self):
        self.assertIn("Pedro", pick("login_ok", name="Pedro"))


class ValidationHelpersTests(unittest.TestCase):
    def test_clean_text_remove_controle_e_espacos(self):
        self.assertEqual(clean_text("  Ana \n\t Maria\x00 "), "Ana Maria")

    def test_time_to_minutes(self):
        self.assertEqual(time_to_minutes("01:30"), 90)
        with self.assertRaises(ValidationError):
            time_to_minutes("24:00")


if __name__ == "__main__":
    unittest.main()
