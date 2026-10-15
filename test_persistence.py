import json
import unittest
from datetime import date

from models.errors import StorageError
from repositories.database import Database
from repositories.legacy_import import import_legacy_users
from services.auth_service import PasswordHasher
from tests.helpers import GOOD_PASSWORD, DbTestCase


class DatabaseTests(DbTestCase):
    def test_banco_novo_e_criado_do_zero(self):
        self.assertTrue(self.db_path.exists())
        self.assertEqual(self.users.count(), 0)

    def test_dados_persistem_ao_reabrir(self):
        user = self.make_user()
        self.schedule.add(user.id, "Segunda", "Direito", "19:00", "20:30")
        self.stats.record_seconds(user.id, "pomodoro", 600)
        reopened = Database(self.db_path)
        from repositories.schedule_repository import ScheduleRepository
        from repositories.study_log_repository import StudyLogRepository
        from repositories.user_repository import UserRepository
        self.assertEqual(UserRepository(reopened).count(), 1)
        self.assertEqual(len(ScheduleRepository(reopened).list_for_user(user.id)), 1)
        today = date.today().isoformat()
        totals = StudyLogRepository(reopened).totals_between(user.id, today, today)
        self.assertEqual(totals[today]["pomodoro"], 600)

    def test_arquivo_de_banco_corrompido_gera_erro_claro(self):
        bad = self.tmp / "ruim.db"
        bad.write_bytes(b"isto nao e um banco sqlite " * 50)
        with self.assertRaises(StorageError):
            Database(bad)

    def test_cadastro_duplicado_concorrente_so_cria_um(self):
        import threading
        results = []

        def attempt():
            try:
                self.auth.register("Ana", "mesmo@x.com", GOOD_PASSWORD, "Faculdade")
                results.append("ok")
            except Exception as exc:
                results.append(type(exc).__name__)

        threads = [threading.Thread(target=attempt) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(results.count("ok"), 1)
        self.assertEqual(self.users.count(), 1)


class LegacyImportTests(DbTestCase):
    def _legacy_record(self, password, iterations=120_000):
        salt = "ab" * 16
        return {
            "name": "Maria Antiga", "goal": "Concurso Público", "salt": salt,
            "hash": PasswordHasher.derive(password, salt, iterations),
            "created": "2025-01-01T10:00:00",
        }

    def test_arquivo_inexistente_nao_gera_erro(self):
        report = import_legacy_users(self.db, self.tmp / "nao_existe.json")
        self.assertEqual((report.imported, report.invalid, report.errors), (0, 0, []))

    def test_json_corrompido_e_preservado_e_reportado(self):
        path = self.tmp / "users.json"
        path.write_text("{ isto nao eh json", encoding="utf-8")
        report = import_legacy_users(self.db, path)
        self.assertEqual(report.imported, 0)
        self.assertEqual(len(report.errors), 1)
        self.assertTrue(path.exists())
        self.assertEqual(path.read_text(encoding="utf-8"), "{ isto nao eh json")
        self.assertEqual(self.users.count(), 0)

    def test_formato_inesperado(self):
        path = self.tmp / "users.json"
        path.write_text("[1, 2, 3]", encoding="utf-8")
        report = import_legacy_users(self.db, path)
        self.assertEqual(len(report.errors), 1)
        self.assertTrue(path.exists())

    def test_importa_e_permite_login_com_senha_antiga(self):
        path = self.tmp / "users.json"
        path.write_text(json.dumps({"maria@x.com": self._legacy_record(GOOD_PASSWORD)}), encoding="utf-8")
        report = import_legacy_users(self.db, path)
        self.assertEqual(report.imported, 1)
        self.assertTrue(report.renamed)
        self.assertFalse(path.exists())
        self.assertTrue((self.tmp / "users.json.migrated").exists())
        user = self.auth.login("maria@x.com", GOOD_PASSWORD)
        self.assertEqual(user.name, "Maria Antiga")

    def test_registro_invalido_e_ignorado_e_arquivo_mantido(self):
        path = self.tmp / "users.json"
        data = {
            "ok@x.com": self._legacy_record(GOOD_PASSWORD),
            "ruim@x.com": {"name": "Sem hash"},
            "email-invalido": self._legacy_record(GOOD_PASSWORD),
        }
        path.write_text(json.dumps(data), encoding="utf-8")
        report = import_legacy_users(self.db, path)
        self.assertEqual((report.imported, report.invalid), (1, 2))
        self.assertTrue(path.exists())

    def test_importacao_repetida_nao_duplica(self):
        path = self.tmp / "users.json"
        path.write_text(json.dumps({"maria@x.com": self._legacy_record(GOOD_PASSWORD)}), encoding="utf-8")
        import_legacy_users(self.db, path)
        (self.tmp / "users.json.migrated").rename(path)
        report = import_legacy_users(self.db, path)
        self.assertEqual((report.imported, report.duplicates), (0, 1))
        self.assertEqual(self.users.count(), 1)


if __name__ == "__main__":
    unittest.main()
