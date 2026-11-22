class PermisoDenegado(Exception):
    """El usuario no tiene el permiso requerido para la operación."""


class DatoInvalido(ValueError):
    """Datos de entrada incorrectos (se responde 400)."""


class Conflicto(Exception):
    """El dato ya existe o choca con otro registro (se responde 409)."""


class NoEncontrado(Exception):
    """El registro pedido no existe (se responde 404)."""
