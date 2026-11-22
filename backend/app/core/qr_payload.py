"""Firma y verificación del contenido del QR (HMAC-SHA256). FUNCIONAL: puro."""
import hashlib
import hmac

SEP = "|"
LARGO_FIRMA = 16  # caracteres hexadecimales


def firmar(ticket_id: str, valido_hasta: str, secreto: bytes) -> str:
    mensaje = f"{ticket_id}{SEP}{valido_hasta}".encode()
    return hmac.new(secreto, mensaje, hashlib.sha256).hexdigest()[:LARGO_FIRMA]


def construir_payload(ticket_id: str, valido_hasta: str, secreto: bytes) -> str:
    return SEP.join((ticket_id, valido_hasta, firmar(ticket_id, valido_hasta, secreto)))


def parsear_payload(payload: str) -> tuple[str, str, str] | None:
    partes = payload.strip().split(SEP)
    return (partes[0], partes[1], partes[2]) if len(partes) == 3 and all(partes) else None


def verificar(payload: str, secreto: bytes) -> bool:
    partes = parsear_payload(payload)
    if partes is None:
        return False
    ticket_id, valido_hasta, firma = partes
    return hmac.compare_digest(firma, firmar(ticket_id, valido_hasta, secreto))


def ticket_id_de(payload: str) -> str | None:
    partes = parsear_payload(payload)
    return partes[0] if partes else None


def codigo_corto(ticket_id: str | None) -> str | None:
    """Código legible de la entrada (8 caracteres): el que ve el operador y el que se imprime bajo el QR."""
    if not ticket_id or not ticket_id.strip():
        return None
    return ticket_id.strip().replace("-", "")[:8].upper()
