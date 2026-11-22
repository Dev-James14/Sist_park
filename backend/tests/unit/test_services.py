"""Flujo completo vender -> validar con repositorios en memoria (sin BD). Cada entrada es de UN juego."""
import unittest
from datetime import datetime, timedelta
from decimal import Decimal

from app.core import validation as v
from app.core.metrics import ValidacionRegistro, VentaRegistro
from app.core.pricing import EdadSinTarifa, ItemPedido
from app.core.qr_payload import codigo_corto
from app.domain.entities import Administrador, OperadorJuego, Supervisor, Taquillero, usuario_desde_rol
from app.domain.errors import DatoInvalido, PermisoDenegado
from app.services.auth_service import AuthService
from app.services.dashboard_service import DashboardService
from app.services.ticket_service import TicketService
from app.services.validation_service import ValidationService
from tests.fakes import MemEntradas, MemJuegos, MemReportes, MemTarifas, MemValidaciones, MemVentas

SECRETO = b"secreto-de-prueba"
AHORA = datetime(2026, 9, 28, 19, 0, tzinfo=v.LIMA)
TAGADA, GUSANITO = 1, 2


class Base(unittest.TestCase):
    def setUp(self):
        self.reloj = lambda: AHORA
        self.entradas = MemEntradas()
        self.ventas = MemVentas(self.entradas)
        self.validaciones = MemValidaciones()
        self.tickets = TicketService(MemTarifas(), self.ventas, MemJuegos(), self.entradas, SECRETO, reloj=self.reloj)
        self.validador = ValidationService(self.entradas, self.validaciones, SECRETO, reloj=self.reloj)
        self.taq = Taquillero(id=3, nombre="Rosa", email="r@x.pe")
        self.op_tagada = OperadorJuego(id=7, nombre="Luis", email="l@x.pe", juego_asignado_id=TAGADA)
        self.op_gusanito = OperadorJuego(id=8, nombre="Ana", email="a@x.pe", juego_asignado_id=GUSANITO)
        self.op_libre = OperadorJuego(id=9, nombre="Libre", email="li@x.pe", juego_asignado_id=None)


class TestVenta(Base):
    def test_cada_entrada_se_cobra_con_la_tarifa_de_su_juego(self):
        venta = self.tickets.vender(self.taq, [ItemPedido(TAGADA, 8), ItemPedido(GUSANITO, 8), ItemPedido(TAGADA, 35)], "efectivo")
        # niño en Tagada 6.00 + niño en Gusanito 3.75 + adulto en Tagada 8.00
        self.assertEqual([e.precio_pagado for e in venta.entradas], [Decimal("6.00"), Decimal("3.75"), Decimal("8.00")])
        self.assertEqual(venta.total, Decimal("17.75"))
        self.assertEqual([e.juego_id for e in venta.entradas], [TAGADA, GUSANITO, TAGADA])
        self.assertEqual(len(self.entradas.data), 3)
        self.assertTrue(all(e.valido_hasta == AHORA + timedelta(hours=5) for e in venta.entradas))   # 5 horas desde la compra

    def test_cotizar_no_guarda_nada(self):
        c = self.tickets.cotizar(self.taq, [ItemPedido(GUSANITO, 35)])
        self.assertEqual((c.total, c.lineas[0].categoria, c.lineas[0].juego_id), (Decimal("5.00"), "adulto", GUSANITO))
        self.assertEqual(len(self.entradas.data), 0)
        self.assertEqual(self.ventas.ventas, [])

    def test_solo_el_taquillero_vende(self):
        for u in (self.op_tagada, Supervisor(id=1, nombre="S", email="s@x.pe"), Administrador(id=2, nombre="A", email="a@x.pe")):
            with self.subTest(rol=u.rol):
                with self.assertRaises(PermisoDenegado):
                    self.tickets.vender(u, [ItemPedido(TAGADA, 10)], "efectivo")
                with self.assertRaises(PermisoDenegado):
                    self.tickets.cotizar(u, [ItemPedido(TAGADA, 10)])

    def test_datos_invalidos(self):
        with self.assertRaises(DatoInvalido):
            self.tickets.vender(self.taq, [], "efectivo")
        with self.assertRaises(DatoInvalido):
            self.tickets.vender(self.taq, [ItemPedido(TAGADA, 10)], "cheque")
        with self.assertRaises(DatoInvalido):
            self.tickets.vender(self.taq, [ItemPedido(99, 10)], "efectivo")       # juego inexistente

    def test_juego_desactivado_no_se_vende(self):
        juegos = MemJuegos()
        juegos.data[GUSANITO].activo = False
        svc = TicketService(MemTarifas(), self.ventas, juegos, self.entradas, SECRETO, reloj=self.reloj)
        with self.assertRaises(DatoInvalido):
            svc.vender(self.taq, [ItemPedido(GUSANITO, 10)], "efectivo")

    def test_edad_sin_tarifa_en_ese_juego(self):
        tarifas = MemTarifas()
        for t in tarifas.listar_de_juego(GUSANITO):
            if t.categoria == "adulto mayor":
                t.activa = False
        svc = TicketService(tarifas, self.ventas, MemJuegos(), self.entradas, SECRETO, reloj=self.reloj)
        with self.assertRaises(EdadSinTarifa):
            svc.vender(self.taq, [ItemPedido(GUSANITO, 70)], "efectivo")
        self.assertEqual(len(self.entradas.data), 0)                               # no se guardó nada


class TestValidacion(Base):
    def _entrada(self, juego=TAGADA, edad=8):
        e = self.tickets.vender(self.taq, [ItemPedido(juego, edad)], "efectivo").entradas[0]
        return e, self.tickets.payload_qr(e)

    def test_primer_escaneo_acepta_y_segundo_rechaza(self):
        e, qr = self._entrada()
        r1 = self.validador.validar_qr(self.op_tagada, qr, TAGADA)
        r2 = self.validador.validar_qr(self.op_tagada, qr, TAGADA)
        self.assertTrue(r1.aceptada)
        self.assertEqual((r2.aceptada, r2.motivo), (False, v.USADA))
        self.assertEqual([x.resultado for x in self.validaciones.registros], ["aceptada", "rechazada"])

    def test_la_entrada_solo_vale_en_el_juego_vendido(self):
        e, qr = self._entrada(juego=TAGADA)
        r = self.validador.validar_qr(self.op_libre, qr, GUSANITO)        # operador sin juego fijo, escanea en otro juego
        self.assertEqual((r.aceptada, r.motivo), (False, v.JUEGO_NO_INCLUIDO))
        self.assertEqual(self.entradas.data[e.id].estado, "activa")        # no se consume
        self.assertTrue(self.validador.validar_qr(self.op_libre, qr, TAGADA).aceptada)

    def test_el_rechazo_dice_para_que_juego_si_vale(self):
        e, qr = self._entrada(juego=TAGADA)
        e.juego_nombre = "Tagada"
        r = self.validador.validar_qr(self.op_libre, qr, GUSANITO)
        self.assertEqual(r.juego_entrada, "Tagada")

    def test_un_operador_asignado_no_puede_validar_en_otro_juego(self):
        _, qr = self._entrada(juego=TAGADA)
        with self.assertRaises(PermisoDenegado):
            self.validador.validar_qr(self.op_gusanito, qr, TAGADA)        # Ana es de Gusanito
        self.assertEqual(self.validaciones.registros, [])

    def test_el_resultado_trae_el_codigo_y_los_datos_de_la_entrada(self):
        e, qr = self._entrada()
        r = self.validador.validar_qr(self.op_tagada, qr, TAGADA)
        self.assertEqual((r.codigo, r.categoria, r.edad_visitante), (codigo_corto(e.id), "niño", 8))
        self.assertEqual(r.valido_hasta, e.valido_hasta)
        r2 = self.validador.validar_qr(self.op_tagada, qr, TAGADA)
        self.assertEqual((r2.aceptada, r2.codigo, r2.categoria), (False, codigo_corto(e.id), "niño"))

    def test_qr_falsificado_conserva_el_codigo_leido(self):
        e, qr = self._entrada()
        falso = qr[:-1] + ("0" if qr[-1] != "0" else "1")
        r = self.validador.validar_qr(self.op_tagada, falso, TAGADA)
        self.assertEqual((r.aceptada, r.motivo, r.codigo), (False, v.FIRMA_INVALIDA, codigo_corto(e.id)))
        r = self.validador.validar_qr(self.op_tagada, "texto que no es un QR del parque", TAGADA)
        self.assertEqual((r.aceptada, r.motivo), (False, v.FIRMA_INVALIDA))

    def test_qr_con_id_cambiado(self):
        e, qr = self._entrada()
        r = self.validador.validar_qr(self.op_tagada, qr.replace(e.id, "00000000-0000-0000-0000-000000000000"), TAGADA)
        self.assertEqual((r.aceptada, r.motivo), (False, v.FIRMA_INVALIDA))
        self.assertIsNone(self.validaciones.registros[-1].entrada_id)

    def test_historial_de_escaneos_del_operador(self):
        _, qr = self._entrada()
        self.validador.validar_qr(self.op_tagada, qr, TAGADA)
        self.validador.validar_qr(self.op_tagada, qr, TAGADA)
        recientes = self.validaciones.recientes(self.op_tagada.id, 10)
        self.assertEqual([x.resultado for x in recientes], ["rechazada", "aceptada"])    # el más nuevo primero
        self.assertEqual(self.validaciones.recientes(999, 10), [])

    def test_el_parque_opera_24_horas_una_compra_de_noche_vale_hasta_la_madrugada(self):
        compra = datetime(2026, 9, 28, 23, 30, tzinfo=v.LIMA)                      # compra a las 23:30
        tickets = TicketService(MemTarifas(), self.ventas, MemJuegos(), self.entradas, SECRETO, reloj=lambda: compra)
        a, b = (tickets.vender(self.taq, [ItemPedido(TAGADA, 8)], "efectivo").entradas[0] for _ in range(2))
        madrugada = ValidationService(self.entradas, self.validaciones, SECRETO, reloj=lambda: compra + timedelta(hours=3, minutes=30))
        tarde = ValidationService(self.entradas, self.validaciones, SECRETO, reloj=lambda: compra + timedelta(hours=5, minutes=1))
        self.assertTrue(madrugada.validar_qr(self.op_tagada, tickets.payload_qr(a), TAGADA).aceptada)           # 03:00 del día siguiente
        self.assertEqual(tarde.validar_qr(self.op_tagada, tickets.payload_qr(b), TAGADA).motivo, v.VENCIDA)     # 04:31: ya pasaron 5 h

    def test_entrada_vencida(self):
        _, qr = self._entrada()
        tarde = ValidationService(self.entradas, self.validaciones, SECRETO, reloj=lambda: AHORA + timedelta(hours=6))
        self.assertEqual(tarde.validar_qr(self.op_tagada, qr, TAGADA).motivo, v.VENCIDA)

    def test_solo_el_operador_valida(self):
        _, qr = self._entrada()
        with self.assertRaises(PermisoDenegado):
            self.validador.validar_qr(self.taq, qr, TAGADA)


class TestAnulacion(Base):
    def setUp(self):
        super().setUp()
        self.sup = Supervisor(id=1, nombre="S", email="s@x.pe")

    def test_el_supervisor_anula_y_el_qr_deja_de_valer(self):
        e = self.tickets.vender(self.taq, [ItemPedido(TAGADA, 8)], "efectivo").entradas[0]
        qr = self.tickets.payload_qr(e)
        self.assertTrue(self.tickets.anular(self.sup, e.id))
        self.assertEqual(self.validador.validar_qr(self.op_tagada, qr, TAGADA).motivo, v.ANULADA)

    def test_no_se_anula_dos_veces_ni_una_entrada_usada(self):
        e = self.tickets.vender(self.taq, [ItemPedido(TAGADA, 8)], "efectivo").entradas[0]
        self.validador.validar_qr(self.op_tagada, self.tickets.payload_qr(e), TAGADA)
        self.assertFalse(self.tickets.anular(self.sup, e.id))            # ya usada
        e2 = self.tickets.vender(self.taq, [ItemPedido(TAGADA, 8)], "efectivo").entradas[0]
        self.assertTrue(self.tickets.anular(self.sup, e2.id))
        self.assertFalse(self.tickets.anular(self.sup, e2.id))           # ya anulada

    def test_solo_el_supervisor_anula_y_busca(self):
        e = self.tickets.vender(self.taq, [ItemPedido(TAGADA, 8)], "efectivo").entradas[0]
        for u in (self.taq, self.op_tagada, Administrador(id=2, nombre="A", email="a@x.pe")):
            with self.subTest(rol=u.rol):
                with self.assertRaises(PermisoDenegado):
                    self.tickets.anular(u, e.id)
                with self.assertRaises(PermisoDenegado):
                    self.tickets.buscar_entradas(u, "")

    def test_buscar_por_codigo(self):
        a = self.tickets.vender(self.taq, [ItemPedido(TAGADA, 8)], "efectivo").entradas[0]
        self.tickets.vender(self.taq, [ItemPedido(GUSANITO, 30)], "efectivo")
        self.assertEqual(len(self.tickets.buscar_entradas(self.sup, "")), 2)
        hallados = self.tickets.buscar_entradas(self.sup, codigo_corto(a.id).lower())
        self.assertEqual([h.id for h in hallados], [a.id])
        self.assertEqual(self.tickets.buscar_entradas(self.sup, "%_'; DROP"), [])      # los comodines se limpian


class TestDashboard(unittest.TestCase):
    def test_resumen_incluye_ingresos_por_juego(self):
        ventas = [VentaRegistro(AHORA, "niño", Decimal("6.00"), "Rosa", "Tagada"),
                  VentaRegistro(AHORA, "adulto", Decimal("8.00"), "Rosa", "Tagada"),
                  VentaRegistro(AHORA, "adulto", Decimal("5.00"), "Rosa", "Gusanito")]
        vals = [ValidacionRegistro(AHORA, "Tagada", "aceptada")]
        r = DashboardService(MemReportes(ventas, vals)).resumen(Supervisor(id=1, nombre="S", email="s@x.pe"), AHORA)
        self.assertEqual(r["total_ingresos"], Decimal("19.00"))
        self.assertEqual(r["entradas_vendidas"], 3)
        self.assertEqual(r["ingresos_por_juego"], {"Tagada": Decimal("14.00"), "Gusanito": Decimal("5.00")})
        self.assertEqual(r["afluencia_por_hora"], {19: 1})

    def test_taquillero_no_ve_reportes(self):
        with self.assertRaises(PermisoDenegado):
            DashboardService(MemReportes()).resumen(Taquillero(id=3, nombre="R", email="r@x.pe"), AHORA)


class TestAuthToken(unittest.TestCase):
    def test_token_ida_y_vuelta(self):
        svc = AuthService(usuarios=None, jwt_secret="x" * 32)
        u = usuario_desde_rol("operador", id=7, nombre="Luis", email="l@x.pe")
        recuperado = svc.usuario_desde_token(svc.crear_token(u))
        self.assertEqual((recuperado.id, recuperado.rol, recuperado.nombre), (7, "operador", "Luis"))
        self.assertTrue(recuperado.tiene_permiso("validar"))

    def test_token_manipulado(self):
        from app.services.auth_service import CredencialesInvalidas
        svc = AuthService(usuarios=None, jwt_secret="x" * 32)
        token = svc.crear_token(usuario_desde_rol("taquillero", id=3, nombre="R", email="r@x.pe"))
        with self.assertRaises(CredencialesInvalidas):
            AuthService(usuarios=None, jwt_secret="y" * 32).usuario_desde_token(token)
        with self.assertRaises(CredencialesInvalidas):
            svc.usuario_desde_token(token[:-3] + "abc")


if __name__ == "__main__":
    unittest.main()
