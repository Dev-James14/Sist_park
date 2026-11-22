"""Permisos por rol. FUNCIONAL: puro.

`tarifas` cubre administrar los JUEGOS y las TARIFAS de cada juego."""
VENDER, VALIDAR, ANULAR = "vender", "validar", "anular"
REPORTES, USUARIOS, TARIFAS = "reportes", "usuarios", "tarifas"

PERMISOS: dict[str, frozenset[str]] = {
    "admin":      frozenset({USUARIOS, TARIFAS, REPORTES}),
    "supervisor": frozenset({REPORTES, ANULAR}),
    "taquillero": frozenset({VENDER}),
    "operador":   frozenset({VALIDAR}),
}


def can(rol: str, permiso: str) -> bool:
    return permiso in PERMISOS.get(rol, frozenset())
