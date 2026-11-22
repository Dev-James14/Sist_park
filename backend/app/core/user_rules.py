"""Reglas de administración de usuarios. FUNCIONAL: cada regla devuelve None (ok) o el motivo."""
import re

ROLES = ("admin", "supervisor", "taquillero", "operador")
MIN_PASSWORD = 8
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalizar_email(email: str) -> str:
    return email.strip().lower()


def validar_nombre(nombre: str) -> str | None:
    n = nombre.strip()
    if len(n) < 2:
        return "El nombre es obligatorio (mínimo 2 caracteres)"
    return "El nombre es demasiado largo (máximo 100 caracteres)" if len(n) > 100 else None


def validar_email(email: str) -> str | None:
    e = normalizar_email(email)
    if len(e) > 120:
        return "El correo es demasiado largo (máximo 120 caracteres)"
    return None if _EMAIL.match(e) else "El correo no tiene un formato válido"


def validar_password(password: str) -> str | None:
    if len(password) < MIN_PASSWORD:
        return f"La contraseña debe tener al menos {MIN_PASSWORD} caracteres"
    return "La contraseña no puede estar formada solo por espacios" if not password.strip() else None


def validar_rol(rol: str) -> str | None:
    return None if rol in ROLES else f"Rol inválido: {rol}"


def campos_segun_rol(rol: str, puesto: str | None, juego_id: int | None) -> tuple[str | None, int | None]:
    """Cada rol conserva solo los datos que le corresponden: puesto (taquillero) o juego (operador)."""
    puesto_limpio = (puesto or "").strip() or None
    return (puesto_limpio if rol == "taquillero" else None, juego_id if rol == "operador" else None)


def validar_usuario(nombre: str, email: str, rol: str, juego_id: int | None) -> str | None:
    """Primer motivo de rechazo, o None si los datos son válidos."""
    return (validar_nombre(nombre) or validar_email(email) or validar_rol(rol)
            or ("Un operador debe tener un juego asignado" if rol == "operador" and juego_id is None else None))


def proteger_administracion(actor_id: int | None, objetivo_id: int, rol_actual: str, activo_actual: bool,
                            rol_nuevo: str, activo_nuevo: bool, admins_activos: int) -> str | None:
    """Evita que el sistema se quede sin administrador (o que uno se bloquee a sí mismo)."""
    if actor_id == objetivo_id and (rol_nuevo != "admin" or not activo_nuevo):
        return "No puedes quitarte el rol de administrador ni desactivar tu propia cuenta"
    era_admin_activo = rol_actual == "admin" and activo_actual
    sigue_siendo = rol_nuevo == "admin" and activo_nuevo
    if era_admin_activo and not sigue_siendo and admins_activos <= 1:
        return "Debe quedar al menos un administrador activo"
    return None
