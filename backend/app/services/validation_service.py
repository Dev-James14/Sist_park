"""Validación de entradas por QR. OOP: E/S aquí; las reglas viven en app.core."""
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Sequence

from ..core import qr_payload, validation
from ..core.permissions import VALIDAR
from ..domain.entities import Entrada, Usuario, Validacion
from ..domain.errors import PermisoDenegado
from ..domain.repositories import EntradaRepository, ValidacionRepository
from .ticket_service import ahora_utc


@dataclass(frozen=True)
class ResultadoValidacion:
    aceptada: bool
    motivo: str | None = None
    entrada_id: str | None = None
    codigo: str | None = None              # código corto que ve el operador (8 caracteres)
    categoria: str | None = None
    edad_visitante: int | None = None
    valido_hasta: datetime | None = None
    juego_entrada: str | None = None       # el juego para el que SÍ vale la entrada


class ValidationService:
    def __init__(self, entradas: EntradaRepository, validaciones: ValidacionRepository, secreto: bytes,
                 reglas: Sequence[validation.Regla] = validation.REGLAS_POR_DEFECTO,
                 reloj: Callable[[], datetime] = ahora_utc):
        self._entradas, self._validaciones, self._secreto = entradas, validaciones, secreto
        self._reglas, self._reloj = reglas, reloj

    def validar_qr(self, operador: Usuario, payload: str, juego_id: int) -> ResultadoValidacion:
        if not operador.tiene_permiso(VALIDAR):
            raise PermisoDenegado("El usuario no puede validar entradas")
        asignado = getattr(operador, "juego_asignado_id", None)
        if asignado is not None and asignado != juego_id:
            raise PermisoDenegado("Este operador está asignado a otro juego")
        ahora = self._reloj()
        codigo_leido = qr_payload.codigo_corto(qr_payload.ticket_id_de(payload))

        if not qr_payload.verificar(payload, self._secreto):                    # función pura
            return self._registrar(operador, juego_id, ahora, None, validation.FIRMA_INVALIDA, codigo_leido)

        entrada = self._entradas.obtener(qr_payload.ticket_id_de(payload))       # E/S
        if entrada is None:
            return self._registrar(operador, juego_id, ahora, None, validation.NO_EXISTE, codigo_leido)

        motivo = validation.validar(entrada.a_info(), ahora, juego_id, self._reglas)   # función pura
        if motivo:
            return self._registrar(operador, juego_id, ahora, entrada, motivo, codigo_leido)

        if not self._entradas.marcar_usada(entrada.id, ahora):                  # UPDATE atómico
            return self._registrar(operador, juego_id, ahora, entrada, validation.USADA, codigo_leido)
        return self._registrar(operador, juego_id, ahora, entrada, None, codigo_leido)

    def _registrar(self, operador: Usuario, juego_id: int, ahora: datetime, entrada: Entrada | None,
                   motivo: str | None, codigo: str | None) -> ResultadoValidacion:
        self._validaciones.registrar(
            Validacion(juego_id=juego_id, operador_id=operador.id, entrada_id=entrada.id if entrada else None,
                       resultado="rechazada" if motivo else "aceptada", motivo=motivo), ahora)
        return ResultadoValidacion(
            aceptada=motivo is None, motivo=motivo, entrada_id=entrada.id if entrada else None, codigo=codigo,
            categoria=entrada.categoria if entrada else None, edad_visitante=entrada.edad_visitante if entrada else None,
            valido_hasta=entrada.valido_hasta if entrada else None,
            juego_entrada=entrada.juego_nombre if entrada else None)
