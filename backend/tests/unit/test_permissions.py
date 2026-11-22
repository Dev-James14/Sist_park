import unittest

from app.core.permissions import ANULAR, REPORTES, TARIFAS, USUARIOS, VALIDAR, VENDER, can


class TestPermisos(unittest.TestCase):
    def test_matriz(self):
        esperado = {
            "admin": {USUARIOS, TARIFAS, REPORTES},
            "supervisor": {REPORTES, ANULAR},
            "taquillero": {VENDER},
            "operador": {VALIDAR},
        }
        todos = {VENDER, VALIDAR, ANULAR, REPORTES, USUARIOS, TARIFAS}
        for rol, permitidos in esperado.items():
            for permiso in todos:
                with self.subTest(rol=rol, permiso=permiso):
                    self.assertEqual(can(rol, permiso), permiso in permitidos)

    def test_rol_desconocido_no_tiene_nada(self):
        self.assertFalse(can("hacker", VENDER))


if __name__ == "__main__":
    unittest.main()
