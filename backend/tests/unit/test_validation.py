import unittest
from datetime import datetime, timedelta

from app.core import validation as v
from app.core.validation import EntradaInfo, LIMA

AHORA = datetime(2026, 9, 28, 19, 0, tzinfo=LIMA)


def entrada(estado="activa", hasta=None, juego=1):
    return EntradaInfo("e1", estado, hasta or AHORA + timedelta(hours=4), juego)


class TestValidation(unittest.TestCase):
    def test_valida(self):
        self.assertIsNone(v.validar(entrada(), AHORA, 1))

    def test_una_entrada_solo_sirve_en_su_juego(self):
        e = entrada(juego=3)
        self.assertIsNone(v.validar(e, AHORA, 3))
        for otro in (1, 2, 4):
            with self.subTest(juego=otro):
                self.assertEqual(v.validar(e, AHORA, otro), v.JUEGO_NO_INCLUIDO)

    def test_rechazos(self):
        casos = [
            (entrada(estado="anulada"), 1, v.ANULADA),
            (entrada(estado="usada"), 1, v.USADA),
            (entrada(hasta=AHORA - timedelta(minutes=1)), 1, v.VENCIDA),
            (entrada(juego=1), 2, v.JUEGO_NO_INCLUIDO),         # la entrada es del juego 1; se escanea en el 2
        ]
        for e, juego, motivo in casos:
            with self.subTest(motivo=motivo):
                self.assertEqual(v.validar(e, AHORA, juego), motivo)

    def test_se_devuelve_el_primer_motivo(self):
        self.assertEqual(v.validar(entrada(estado="anulada", juego=5), AHORA, 1), v.ANULADA)

    def test_regla_extra_se_agrega_sin_tocar_el_codigo_existente(self):
        solo_adultos = lambda e, ahora, juego: "solo adultos" if juego == 7 else None
        self.assertEqual(v.validar(entrada(juego=7), AHORA, 7, v.REGLAS_POR_DEFECTO + (solo_adultos,)), "solo adultos")

    def test_vencimiento_despues_de_cinco_horas(self):
        compra = datetime(2026, 9, 28, 21, 30, tzinfo=LIMA)
        hasta = v.vencimiento_despues_de_horas(compra, horas=5)
        self.assertEqual(hasta, datetime(2026, 9, 29, 2, 30, tzinfo=LIMA))

    def test_vencimiento_requiere_fecha_con_zona_horaria(self):
        with self.assertRaises(ValueError):
            v.vencimiento_despues_de_horas(datetime(2026, 9, 28, 21, 30), horas=5)

    def test_vencimiento_rechaza_horas_no_positivas(self):
        compra = datetime(2026, 9, 28, 21, 30, tzinfo=LIMA)
        for horas in (0, -1):
            with self.subTest(horas=horas):
                with self.assertRaises(ValueError):
                    v.vencimiento_despues_de_horas(compra, horas=horas)

    def test_el_vencimiento_es_exactamente_a_las_5_horas(self):
        compra = datetime(2026, 9, 28, 10, 0, tzinfo=LIMA)
        e = entrada(hasta=v.vencimiento_despues_de_horas(compra))
        self.assertIsNone(v.validar(e, compra + timedelta(hours=5), 1))                  # justo en el límite todavía vale
        self.assertEqual(v.validar(e, compra + timedelta(hours=5, seconds=1), 1), v.VENCIDA)

if __name__ == "__main__":
    unittest.main()
