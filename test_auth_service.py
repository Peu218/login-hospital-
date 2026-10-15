import unittest

from models.errors import (
    AuthenticationError, DuplicateEmailError, RateLimitError, ValidationError,
)
from services.auth_service import GENERIC_LOGIN_ERROR, AuthService, PasswordHasher
from tests.helpers import GOOD_PASSWORD, TEST_ITERATIONS, DbTestCase


class RegisterTests(DbTestCase):
    def test_cadastro_valido(self):
        user = self.auth.register("  Ana   Teste ", "ANA@Exemplo.com ", GOOD_PASSWORD, "Faculdade")
        self.assertEqual(user.name, "Ana Teste")
        self.assertEqual(user.email, "ana@exemplo.com")
        self.assertEqual(self.users.count(), 1)

    def test_campos_vazios(self):
        cases = [("", "a@b.com", GOOD_PASSWORD), ("Ana", "", GOOD_PASSWORD), ("Ana", "a@b.com", "")]
        for name, email, pwd in cases:
            with self.subTest(name=name, email=email):
                with self.assertRaises(ValidationError):
                    self.auth.register(name, email, pwd, "Faculdade")
        self.assertEqual(self.users.count(), 0)

    def test_email_invalido(self):
        for email in ("semarroba", "a@b", "a b@c.com", "@x.com"):
            with self.subTest(email=email):
                with self.assertRaises(ValidationError):
                    self.auth.register("Ana", email, GOOD_PASSWORD, "Faculdade")

    def test_senha_fraca(self):
        for pwd in ("curta1", "somenteletras", "123456789"):
            with self.subTest(pwd=pwd):
                with self.assertRaises(ValidationError):
                    self.auth.register("Ana", "a@b.com", pwd, "Faculdade")

    def test_objetivo_invalido(self):
        with self.assertRaises(ValidationError):
            self.auth.register("Ana", "a@b.com", GOOD_PASSWORD, "Qualquer coisa")

    def test_cadastro_duplicado_ignora_maiusculas(self):
        self.make_user(email="ana@exemplo.com")
        with self.assertRaises(DuplicateEmailError):
            self.auth.register("Outra", "ANA@EXEMPLO.COM", GOOD_PASSWORD, "Faculdade")
        self.assertEqual(self.users.count(), 1)

    def test_senha_nao_fica_em_texto_puro(self):
        self.make_user()
        creds = self.users.get_credentials("ana@exemplo.com")
        self.assertNotEqual(creds.password_hash, GOOD_PASSWORD)
        self.assertEqual(len(creds.password_hash), 64)
        self.assertEqual(creds.iterations, TEST_ITERATIONS)
        raw = self.db_path.read_bytes()
        for extra in self.tmp.glob("test.db-*"):
            raw += extra.read_bytes()
        self.assertNotIn(GOOD_PASSWORD.encode(), raw)

    def test_salts_diferentes_para_mesma_senha(self):
        self.make_user(email="a@x.com")
        self.make_user(email="b@x.com")
        a = self.users.get_credentials("a@x.com")
        b = self.users.get_credentials("b@x.com")
        self.assertNotEqual(a.salt, b.salt)
        self.assertNotEqual(a.password_hash, b.password_hash)


class LoginTests(DbTestCase):
    def test_login_valido(self):
        created = self.make_user()
        user = self.auth.login("Ana@Exemplo.com", GOOD_PASSWORD)
        self.assertEqual(user.id, created.id)

    def test_senha_errada_e_usuario_inexistente_tem_mesma_mensagem(self):
        self.make_user()
        with self.assertRaises(AuthenticationError) as wrong:
            self.auth.login("ana@exemplo.com", "outraSenha1")
        with self.assertRaises(AuthenticationError) as missing:
            self.auth.login("ninguem@exemplo.com", "outraSenha1")
        self.assertEqual(str(wrong.exception), GENERIC_LOGIN_ERROR)
        self.assertEqual(str(missing.exception), GENERIC_LOGIN_ERROR)

    def test_mensagem_de_erro_nao_expoe_hash_nem_senha(self):
        self.make_user()
        creds = self.users.get_credentials("ana@exemplo.com")
        with self.assertRaises(AuthenticationError) as ctx:
            self.auth.login("ana@exemplo.com", "tentativa123")
        text = str(ctx.exception)
        self.assertNotIn(creds.password_hash, text)
        self.assertNotIn(creds.salt, text)
        self.assertNotIn("tentativa123", text)

    def test_login_com_campos_vazios(self):
        with self.assertRaises(AuthenticationError):
            self.auth.login("", "")

    def test_bloqueio_apos_tentativas_e_liberacao_com_o_tempo(self):
        self.make_user()
        for _ in range(3):
            with self.assertRaises(AuthenticationError):
                self.auth.login("ana@exemplo.com", "errada123")
        with self.assertRaises(RateLimitError):
            self.auth.login("ana@exemplo.com", GOOD_PASSWORD)
        self.clock.advance(31)
        self.assertEqual(self.auth.login("ana@exemplo.com", GOOD_PASSWORD).email, "ana@exemplo.com")

    def test_login_correto_zera_contador_de_falhas(self):
        self.make_user()
        for _ in range(2):
            with self.assertRaises(AuthenticationError):
                self.auth.login("ana@exemplo.com", "errada123")
        self.auth.login("ana@exemplo.com", GOOD_PASSWORD)
        for _ in range(2):
            with self.assertRaises(AuthenticationError):
                self.auth.login("ana@exemplo.com", "errada123")
        self.auth.login("ana@exemplo.com", GOOD_PASSWORD)

    def test_hash_antigo_e_atualizado_no_login(self):
        old = AuthService(self.users, PasswordHasher(500), self.throttle)
        old.register("Beto", "beto@x.com", GOOD_PASSWORD, "Faculdade")
        self.assertEqual(self.users.get_credentials("beto@x.com").iterations, 500)
        self.auth.login("beto@x.com", GOOD_PASSWORD)
        creds = self.users.get_credentials("beto@x.com")
        self.assertEqual(creds.iterations, TEST_ITERATIONS)
        self.auth.login("beto@x.com", GOOD_PASSWORD)


if __name__ == "__main__":
    unittest.main()
