import unittest
from decimal import Decimal

from app.core import pricing
from app.core.pricing import ItemPedido, TarifaDato


def tarifas_de(juego_id, adulto):
    base = Decimal(adulto)
    return [TarifaDato(juego_id * 10 + 1, juego_id, "infante", 0, 2, Decimal("0.00")),
            TarifaDato(juego_id * 10 + 2, juego_id, "niño", 3, 12, base * Decimal("0.75")),
            TarifaDato(juego_id * 10 + 3, juego_id, "adulto", 13, 59, base),
            TarifaDato(juego_id * 10 + 4, juego_id, "adulto mayor", 60, 120, base * Decimal("0.5"))]


# Tagada (id 1): adulto S/ 8.   Gusanito (id 2): adulto S/ 5.   (cada juego tiene SUS precios)
TARIFAS = tuple(tarifas_de(1, "8.00") + tarifas_de(2, "5.00")) + (
    TarifaDato(99, 1, "promo vieja", 13, 59, Decimal("1.00"), activa=False),)


class TestPricing(unittest.TestCase):
    def test_el_precio_depende_del_juego_y_de_la_edad(self):
        casos = [(1, 0, "0.00"), (1, 8, "6.00"), (1, 35, "8.00"), (1, 60, "4.00"),
                 (2, 8, "3.75"), (2, 35, "5.00"), (2, 60, "2.50")]
        for juego, edad, esperado in casos:
            with self.subTest(juego=juego, edad=edad):
                self.assertEqual(pricing.precio_por_edad(edad, TARIFAS, juego), Decimal(esperado))

    def test_limites_de_cada_rango(self):
        for edad, categoria in [(2, "infante"), (3, "niño"), (12, "niño"), (13, "adulto"), (59, "adulto"), (60, "adulto mayor"), (120, "adulto mayor")]:
            with self.subTest(edad=edad):
                self.assertEqual(pricing.buscar_tarifa(edad, TARIFAS, 1).categoria, categoria)

    def test_ignora_tarifas_inactivas(self):
        self.assertEqual(pricing.buscar_tarifa(30, TARIFAS, 1).categoria, "adulto")

    def test_no_mezcla_tarifas_de_otro_juego(self):
        self.assertEqual(pricing.buscar_tarifa(30, TARIFAS, 2).juego_id, 2)

    def test_edad_o_juego_sin_tarifa(self):
        with self.assertRaises(pricing.EdadSinTarifa):
            pricing.precio_por_edad(121, TARIFAS, 1)
        with self.assertRaises(pricing.EdadSinTarifa):
            pricing.precio_por_edad(-1, TARIFAS, 1)
        with self.assertRaises(pricing.EdadSinTarifa):
            pricing.precio_por_edad(30, TARIFAS, 77)          # juego sin tarifas

    def test_total_de_una_venta_con_varios_juegos(self):
        pedidos = [ItemPedido(1, 8), ItemPedido(1, 35), ItemPedido(2, 8)]      # 6.00 + 8.00 + 3.75
        self.assertEqual(pricing.total_venta(pedidos, TARIFAS), Decimal("17.75"))

    def test_desglose_devuelve_pedido_tarifa_y_precio(self):
        (p, t, precio), = pricing.desglose([ItemPedido(2, 35)], TARIFAS)
        self.assertEqual((p.juego_id, t.categoria, precio), (2, "adulto", Decimal("5.00")))

    def test_descuento_porcentaje_y_composicion(self):
        d = pricing.aplicar_descuentos(Decimal("10.00"), [pricing.descuento_porcentaje(Decimal("0.10")),
                                                         pricing.descuento_porcentaje(Decimal("0.50"))])
        self.assertEqual(d, Decimal("4.50"))

    def test_descuento_grupo_solo_desde_el_minimo(self):
        self.assertEqual(pricing.descuento_grupo(9)(Decimal("10.00")), Decimal("10.00"))
        self.assertEqual(pricing.descuento_grupo(10)(Decimal("10.00")), Decimal("9.00"))

    def test_total_con_descuento_de_grupo(self):
        pedidos = [ItemPedido(1, 30)] * 10
        self.assertEqual(pricing.total_venta(pedidos, TARIFAS, [pricing.descuento_grupo(len(pedidos))]), Decimal("72.00"))


if __name__ == "__main__":
    unittest.main()
