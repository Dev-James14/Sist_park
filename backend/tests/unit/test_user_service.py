import unittest

from app.domain.entities import Administrador, OperadorJuego, Supervisor, Taquillero
from app.domain.errors import Conflicto, DatoInvalido, NoEncontrado, PermisoDenegado
from app.services.user_service import UserService
from tests.fakes import MemJuegos, MemUsuarios


def hash_falso(password: str) -> str:
    return "hash:" + password


class TestUserService(unittest.TestCase):
    def setUp(self):
        self.admin = Administrador(id=1, nombre="Admin", email="admin@x.pe", password_hash="h")
        self.admin2 = Administrador(id=2, nombre="Admin 2", email="admin2@x.pe", password_hash="h")
        self.rosa = Taquillero(id=3, nombre="Rosa", email="rosa@x.pe", password_hash="h", puesto="Caseta 1")
        self.repo = MemUsuarios([self.admin, self.admin2, self.rosa])
        self.svc = UserService(self.repo, MemJuegos(), hasher=hash_falso)

    # ---- crear
    def test_crear_taquillero(self):
        u = self.svc.crear(self.admin, nombre=" Pedro ", email=" Pedro@X.pe ", password="clave1234",
                           rol="taquillero", puesto="Caseta 2", juego_asignado_id=2)
        self.assertEqual((u.nombre, u.email, u.rol, u.puesto), ("Pedro", "pedro@x.pe", "taquillero", "Caseta 2"))
        self.assertEqual(u.password_hash, "hash:clave1234")
        self.assertFalse(hasattr(u, "juego_asignado_id"))        # no corresponde a su rol
        self.assertIn(u.id, self.repo.data)

    def test_crear_operador_con_juego(self):
        u = self.svc.crear(self.admin, nombre="Luis", email="luis@x.pe", password="clave1234", rol="operador", juego_asignado_id=2)
        self.assertEqual((u.rol, u.juego_asignado_id), ("operador", 2))

    def test_crear_validaciones(self):
        base = dict(nombre="Luis", email="luis@x.pe", password="clave1234", rol="operador", juego_asignado_id=2)
        casos = {
            "operador sin juego": {**base, "juego_asignado_id": None},
            "juego inexistente": {**base, "juego_asignado_id": 99},
            "contraseña corta": {**base, "password": "123"},
            "correo malo": {**base, "email": "luis"},
            "rol invalido": {**base, "rol": "dios"},
        }
        for nombre, datos in casos.items():
            with self.subTest(caso=nombre):
                with self.assertRaises(DatoInvalido):
                    self.svc.crear(self.admin, **datos)

    def test_correo_duplicado_sin_importar_mayusculas(self):
        with self.assertRaises(Conflicto):
            self.svc.crear(self.admin, nombre="Otra Rosa", email="ROSA@x.pe", password="clave1234", rol="supervisor")

    def test_solo_quien_administra_puede(self):
        for u in (self.rosa, Supervisor(id=8, nombre="S", email="s@x.pe"), OperadorJuego(id=9, nombre="O", email="o@x.pe")):
            with self.subTest(rol=u.rol):
                with self.assertRaises(PermisoDenegado):
                    self.svc.listar(u)
                with self.assertRaises(PermisoDenegado):
                    self.svc.crear(u, nombre="X Y", email="xy@x.pe", password="clave1234", rol="supervisor")

    # ---- editar
    def test_cambiar_rol_de_taquillero_a_operador(self):
        u = self.svc.actualizar(self.admin, 3, nombre="Rosa", email="rosa@x.pe", rol="operador", activo=True,
                                puesto="Caseta 1", juego_asignado_id=1)
        self.assertEqual((u.rol, u.juego_asignado_id), ("operador", 1))
        self.assertEqual(self.repo.data[3].rol, "operador")
        self.assertEqual(self.repo.data[3].password_hash, "h")   # la contraseña no se toca

    def test_desactivar_y_reactivar(self):
        self.svc.actualizar(self.admin, 3, nombre="Rosa", email="rosa@x.pe", rol="taquillero", activo=False)
        self.assertFalse(self.repo.data[3].activo)
        self.svc.actualizar(self.admin, 3, nombre="Rosa", email="rosa@x.pe", rol="taquillero", activo=True)
        self.assertTrue(self.repo.data[3].activo)

    def test_no_puede_usar_el_correo_de_otro(self):
        with self.assertRaises(Conflicto):
            self.svc.actualizar(self.admin, 3, nombre="Rosa", email="admin@x.pe", rol="taquillero", activo=True)

    def test_puede_conservar_su_propio_correo(self):
        self.svc.actualizar(self.admin, 3, nombre="Rosa Q.", email="ROSA@x.pe", rol="taquillero", activo=True)
        self.assertEqual(self.repo.data[3].nombre, "Rosa Q.")

    def test_usuario_inexistente(self):
        with self.assertRaises(NoEncontrado):
            self.svc.actualizar(self.admin, 99, nombre="X Y", email="xy@x.pe", rol="supervisor", activo=True)

    def test_el_admin_no_puede_quitarse_el_rol_ni_desactivarse(self):
        with self.assertRaises(DatoInvalido):
            self.svc.actualizar(self.admin, 1, nombre="Admin", email="admin@x.pe", rol="supervisor", activo=True)
        with self.assertRaises(DatoInvalido):
            self.svc.actualizar(self.admin, 1, nombre="Admin", email="admin@x.pe", rol="admin", activo=False)

    def test_no_se_puede_dejar_el_sistema_sin_administradores(self):
        # admin2 deja de ser admin: aun queda admin (1) -> permitido
        self.svc.actualizar(self.admin, 2, nombre="Admin 2", email="admin2@x.pe", rol="supervisor", activo=True)
        # ahora admin es el unico: otro admin (simulado) no puede quitarle el rol
        otro = Administrador(id=50, nombre="Otro", email="otro@x.pe")
        with self.assertRaises(DatoInvalido):
            self.svc.actualizar(otro, 1, nombre="Admin", email="admin@x.pe", rol="taquillero", activo=True)

    # ---- contraseña
    def test_cambiar_password(self):
        self.svc.cambiar_password(self.admin, 3, "nueva-clave-1")
        self.assertEqual(self.repo.data[3].password_hash, "hash:nueva-clave-1")

    def test_password_invalida_o_usuario_inexistente(self):
        with self.assertRaises(DatoInvalido):
            self.svc.cambiar_password(self.admin, 3, "corta")
        with self.assertRaises(NoEncontrado):
            self.svc.cambiar_password(self.admin, 99, "nueva-clave-1")
        self.assertEqual(self.repo.data[3].password_hash, "h")


if __name__ == "__main__":
    unittest.main()
