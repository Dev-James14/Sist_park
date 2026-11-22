import unittest
from datetime import datetime, timezone
from decimal import Decimal

from app.core import metrics as m
from app.core.validation import LIMA


def venta(dia, hora, cat, precio, taq):
    return m.VentaRegistro(datetime(2026, 9, dia, hora, 0, tzinfo=LIMA), cat, Decimal(precio), taq)


class TestMetrics(unittest.TestCase):
    VENTAS = [venta(27, 18, "niño", "8.00", "Rosa"), venta(27, 20, "adulto", "10.00", "Pedro"),
              venta(28, 17, "adulto", "10.00", "Rosa")]

    def test_por_categoria(self):
        self.assertEqual(m.ventas_por_categoria(self.VENTAS), {"niño": 1, "adulto": 2})

    def test_ingresos_por_dia(self):
        r = m.ingresos_por_dia(self.VENTAS)
        self.assertEqual(list(r.values()), [Decimal("18.00"), Decimal("10.00")])

    def test_dia_se_calcula_en_hora_de_lima(self):
        # 23:30 en Lima = 04:30 UTC del día siguiente: debe contarse en el día 27
        v = m.VentaRegistro(datetime(2026, 9, 28, 4, 30, tzinfo=timezone.utc), "adulto", Decimal("10.00"), "Rosa")
        self.assertEqual(list(m.ingresos_por_dia([v]).keys())[0].day, 27)

    def test_por_taquillero(self):
        self.assertEqual(m.ingresos_por_taquillero(self.VENTAS), {"Rosa": Decimal("18.00"), "Pedro": Decimal("10.00")})

    def test_afluencia_solo_cuenta_aceptadas(self):
        vals = [m.ValidacionRegistro(datetime(2026, 9, 28, 19, 5, tzinfo=LIMA), "Tagada", "aceptada"),
                m.ValidacionRegistro(datetime(2026, 9, 28, 19, 40, tzinfo=LIMA), "Tagada", "aceptada"),
                m.ValidacionRegistro(datetime(2026, 9, 28, 19, 50, tzinfo=LIMA), "Tagada", "rechazada"),
                m.ValidacionRegistro(datetime(2026, 9, 28, 20, 1, tzinfo=LIMA), "Gusanito", "aceptada")]
        self.assertEqual(m.afluencia_por_hora(vals), {19: 2, 20: 1})


if __name__ == "__main__":
    unittest.main()
