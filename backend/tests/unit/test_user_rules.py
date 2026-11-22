import unittest

from app.core import user_rules as r


class TestUserRules(unittest.TestCase):
    def test_nombre(self):
        self.assertIsNone(r.validar_nombre("Ana"))
        self.assertIsNotNone(r.validar_nombre(" a "))
        self.assertIsNotNone(r.validar_nombre("x" * 101))

    def test_email(self):
        self.assertIsNone(r.validar_email("  Ana@Park.PE "))
        for malo in ["", "ana", "ana@", "@park.pe", "ana@park", "a na@park.pe"]:
            with self.subTest(email=malo):
                self.assertIsNotNone(r.validar_email(malo))
        self.assertEqual(r.normalizar_email("  Ana@Park.PE "), "ana@park.pe")

    def test_password(self):
        self.assertIsNone(r.validar_password("12345678"))
        self.assertIsNotNone(r.validar_password("1234567"))
        self.assertIsNotNone(r.validar_password(" " * 10))

    def test_rol(self):
        self.assertIsNone(r.validar_rol("operador"))
        self.assertIsNotNone(r.validar_rol("hacker"))

    def test_cada_rol_conserva_solo_sus_campos(self):
        self.assertEqual(r.campos_segun_rol("taquillero", " Caseta 1 ", 3), ("Caseta 1", None))
        self.assertEqual(r.campos_segun_rol("operador", "Caseta 1", 3), (None, 3))
        self.assertEqual(r.campos_segun_rol("admin", "Caseta 1", 3), (None, None))
        self.assertEqual(r.campos_segun_rol("taquillero", "  ", None), (None, None))

    def test_operador_necesita_juego(self):
        self.assertIsNotNone(r.validar_usuario("Luis", "l@x.pe", "operador", None))
        self.assertIsNone(r.validar_usuario("Luis", "l@x.pe", "operador", 2))
        self.assertIsNone(r.validar_usuario("Rosa", "r@x.pe", "taquillero", None))

    def test_proteccion_de_administradores(self):
        # uno mismo no puede quitarse el rol ni desactivarse
        self.assertIsNotNone(r.proteger_administracion(1, 1, "admin", True, "supervisor", True, 2))
        self.assertIsNotNone(r.proteger_administracion(1, 1, "admin", True, "admin", False, 2))
        # el ultimo admin activo no puede dejar de serlo
        self.assertIsNotNone(r.proteger_administracion(9, 2, "admin", True, "taquillero", True, 1))
        # con otro admin activo si se puede
        self.assertIsNone(r.proteger_administracion(1, 2, "admin", True, "taquillero", True, 2))
        # cambios que no tocan a un admin activo
        self.assertIsNone(r.proteger_administracion(1, 5, "taquillero", True, "operador", True, 1))
        self.assertIsNone(r.proteger_administracion(1, 1, "admin", True, "admin", True, 1))


if __name__ == "__main__":
    unittest.main()
