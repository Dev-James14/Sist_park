import unittest
from decimal import Decimal

from app.core import catalog_rules as r
from app.core.pricing import TarifaDato
from app.domain.entities import Administrador, Supervisor, Taquillero
from app.domain.errors import Conflicto, DatoInvalido, NoEncontrado, PermisoDenegado
from app.services.catalog_service import CatalogService
from tests.fakes import MemJuegos, MemTarifas


def td(id_, mn, mx, activa=True):
    return TarifaDato(id_, 1, "x", mn, mx, Decimal("1.00"), activa)


class TestCatalogRules(unittest.TestCase):
    def test_tarifas_iniciales_salen_del_precio_del_adulto(self):
        t = {c: precio for c, _, _, precio in r.tarifas_iniciales(Decimal("10.00"))}
        self.assertEqual(t, {"infante": Decimal("0.00"), "niño": Decimal("7.50"), "adulto": Decimal("10.00"),
                             "adulto mayor": Decimal("5.00")})

    def test_las_categorias_iniciales_cubren_todas_las_edades_sin_cruzarse(self):
        rangos = [(mn, mx) for _, mn, mx, _ in r.tarifas_iniciales(Decimal("1"))]
        self.assertEqual(rangos[0][0], 0)
        self.assertEqual(rangos[-1][1], 120)
        for (_, mx), (mn, _) in zip(rangos, rangos[1:]):
            self.assertEqual(mn, mx + 1)

    def test_nombre_y_precio(self):
        self.assertIsNone(r.validar_nombre_juego("Tagada"))
        self.assertIsNotNone(r.validar_nombre_juego(" x "))
        self.assertIsNone(r.validar_precio(Decimal("0")))
        for malo in ("-1", "10000", "1.234"):
            with self.subTest(precio=malo):
                self.assertIsNotNone(r.validar_precio(Decimal(malo)))

    def test_validar_tarifa(self):
        self.assertIsNone(r.validar_tarifa("niño", 3, 12, Decimal("5")))
        self.assertIsNotNone(r.validar_tarifa("niño", 12, 3, Decimal("5")))       # min > max
        self.assertIsNotNone(r.validar_tarifa("niño", 3, 121, Decimal("5")))      # fuera de rango
        self.assertIsNotNone(r.validar_tarifa("n", 3, 12, Decimal("5")))          # categoría corta

    def test_conflicto_de_rangos(self):
        existentes = [td(1, 0, 12), td(2, 13, 59), td(3, 60, 120, activa=False)]
        self.assertEqual(r.tarifa_en_conflicto(10, 20, existentes).id, 1)
        self.assertIsNone(r.tarifa_en_conflicto(60, 120, existentes))             # la que choca está inactiva
        self.assertIsNone(r.tarifa_en_conflicto(0, 12, existentes, ignorar_id=1))  # editarse a sí misma
        self.assertEqual(r.tarifa_en_conflicto(12, 13, existentes).id, 1)          # se tocan en un extremo = cruce


class TestCatalogService(unittest.TestCase):
    def setUp(self):
        self.admin = Administrador(id=1, nombre="Admin", email="a@x.pe")
        self.juegos, self.tarifas = MemJuegos(), MemTarifas()
        self.svc = CatalogService(self.juegos, self.tarifas)

    def test_crear_juego_genera_sus_4_tarifas(self):
        j = self.svc.crear_juego(self.admin, " Montaña Rusa ", Decimal("12.00"))
        self.assertEqual(j.nombre, "Montaña Rusa")
        tarifas = self.tarifas.listar_de_juego(j.id)
        self.assertEqual({t.categoria: t.precio for t in tarifas},
                         {"infante": Decimal("0.00"), "niño": Decimal("9.00"), "adulto": Decimal("12.00"), "adulto mayor": Decimal("6.00")})
        self.assertTrue(all(t.activa for t in tarifas))

    def test_crear_juego_valida(self):
        with self.assertRaises(Conflicto):
            self.svc.crear_juego(self.admin, "tagada", Decimal("5"))              # nombre repetido (sin importar mayúsculas)
        with self.assertRaises(DatoInvalido):
            self.svc.crear_juego(self.admin, "X", Decimal("5"))
        with self.assertRaises(DatoInvalido):
            self.svc.crear_juego(self.admin, "Nuevo", Decimal("-1"))

    def test_renombrar_y_desactivar(self):
        j = self.svc.actualizar_juego(self.admin, 1, "Tagada Extrema", False)
        self.assertEqual((self.juegos.data[1].nombre, self.juegos.data[1].activo), ("Tagada Extrema", False))
        self.assertNotIn(1, self.juegos.ids_activos())
        with self.assertRaises(Conflicto):
            self.svc.actualizar_juego(self.admin, 1, "Gusanito", True)
        with self.assertRaises(NoEncontrado):
            self.svc.actualizar_juego(self.admin, 99, "Nada", True)

    def test_editar_el_precio_de_una_tarifa_de_un_juego_no_toca_a_los_demas(self):
        tarifa = next(t for t in self.tarifas.listar_de_juego(1) if t.categoria == "adulto")
        otro = next(t for t in self.tarifas.listar_de_juego(2) if t.categoria == "adulto")
        antes = otro.precio
        self.svc.actualizar_tarifa(self.admin, tarifa.id, "adulto", 13, 59, Decimal("11.50"), True)
        self.assertEqual(self.tarifas.por_id(tarifa.id).precio, Decimal("11.50"))
        self.assertEqual(self.tarifas.por_id(otro.id).precio, antes)

    def test_no_permite_rangos_cruzados_en_el_mismo_juego_pero_si_en_otro(self):
        with self.assertRaises(Conflicto):
            self.svc.crear_tarifa(self.admin, 1, "joven", 10, 20, Decimal("5"))   # cruza niño y adulto de Tagada
        j = self.svc.crear_juego(self.admin, "Otro", Decimal("5"))
        self.svc.actualizar_tarifa(self.admin, self.tarifas.listar_de_juego(j.id)[1].id, "niño", 3, 12, Decimal("4"), True)

    def test_tarifa_inactiva_no_choca_y_reactivar_si_valida(self):
        t = next(t for t in self.tarifas.listar_de_juego(1) if t.categoria == "adulto")
        self.svc.actualizar_tarifa(self.admin, t.id, "adulto", 13, 59, Decimal("8"), False)      # se desactiva
        nueva = self.svc.crear_tarifa(self.admin, 1, "adulto promo", 13, 59, Decimal("6"))        # ahora cabe
        with self.assertRaises(Conflicto):
            self.svc.actualizar_tarifa(self.admin, t.id, "adulto", 13, 59, Decimal("8"), True)    # reactivar la cruza con la nueva
        self.assertTrue(self.tarifas.por_id(nueva.id).activa)

    def test_juego_o_tarifa_inexistente(self):
        with self.assertRaises(NoEncontrado):
            self.svc.listar_tarifas(self.admin, 99)
        with self.assertRaises(NoEncontrado):
            self.svc.crear_tarifa(self.admin, 99, "x y", 0, 5, Decimal("1"))
        with self.assertRaises(NoEncontrado):
            self.svc.actualizar_tarifa(self.admin, 999, "x y", 0, 5, Decimal("1"), True)

    def test_solo_el_administrador(self):
        for u in (Supervisor(id=2, nombre="S", email="s@x.pe"), Taquillero(id=3, nombre="T", email="t@x.pe")):
            with self.subTest(rol=u.rol):
                with self.assertRaises(PermisoDenegado):
                    self.svc.listar_juegos(u)
                with self.assertRaises(PermisoDenegado):
                    self.svc.crear_juego(u, "Nuevo", Decimal("5"))
                with self.assertRaises(PermisoDenegado):
                    self.svc.actualizar_tarifa(u, 11, "adulto", 13, 59, Decimal("1"), True)


if __name__ == "__main__":
    unittest.main()
