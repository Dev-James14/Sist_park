import unittest

from app.core import qr_payload as qr

SECRETO = b"clave-de-prueba"
ID = "3f8a2c1e-7b4d-4e9a-b1c2-5d6e7f809a1b"
HASTA = "2026-09-28T23:00:00-05:00"


class TestQR(unittest.TestCase):
    def test_ida_y_vuelta(self):
        payload = qr.construir_payload(ID, HASTA, SECRETO)
        self.assertTrue(qr.verificar(payload, SECRETO))
        self.assertEqual(qr.ticket_id_de(payload), ID)

    def test_es_determinista(self):
        self.assertEqual(qr.firmar(ID, HASTA, SECRETO), qr.firmar(ID, HASTA, SECRETO))

    def test_secreto_distinto_no_verifica(self):
        self.assertFalse(qr.verificar(qr.construir_payload(ID, HASTA, SECRETO), b"otro"))

    def test_payload_alterado_no_verifica(self):
        payload = qr.construir_payload(ID, HASTA, SECRETO)
        self.assertFalse(qr.verificar(payload.replace("2026", "2027"), SECRETO))
        self.assertFalse(qr.verificar(payload.replace(ID, ID[:-1] + "0"), SECRETO))

    def test_codigo_corto(self):
        self.assertEqual(qr.codigo_corto(ID), "3F8A2C1E")
        self.assertEqual(qr.codigo_corto("  abc  "), "ABC")
        self.assertIsNone(qr.codigo_corto(None))
        self.assertIsNone(qr.codigo_corto("   "))

    def test_basura(self):
        for basura in ["", "abc", "a|b", "a|b|c|d", "||"]:
            with self.subTest(basura=basura):
                self.assertFalse(qr.verificar(basura, SECRETO))
                self.assertIsNone(qr.parsear_payload(basura))


if __name__ == "__main__":
    unittest.main()
