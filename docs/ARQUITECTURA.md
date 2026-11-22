# Arquitectura

```
Frontend (React + TypeScript)
        |  HTTPS · JSON
        v
api/       rutas y control de acceso por rol
        |
        v
services/  orquestan la entrada/salida        [OOP]
   |                 |
   v (decide)        v (usa)
core/              domain/  <---- infra/ (repositorios SQL)   [OOP]
[FUNCIONAL]                              |
funciones puras                          v
                              PostgreSQL (local o Neon)
```

## Regla de dependencias
`api → services → (core, domain) ← infra`. `core/` no importa nada del resto: son funciones puras,
sin base de datos, sin red, sin `datetime.now()` (la hora entra como parámetro). Por eso se prueba sin mocks.

## Qué va en cada capa
| Capa | Paradigma | Contenido |
|---|---|---|
| `core/` | Funcional | precio por edad y descuentos (composición), firma/verificación HMAC del QR, reglas de validación encadenadas, permisos por rol, agregaciones del dashboard |
| `domain/` | OOP | entidades con comportamiento, herencia `Usuario` → 4 roles, composición `Venta` → `Entrada`, interfaces de repositorio |
| `services/` | OOP | orquestan: leen/escriben por repositorios y llaman a `core/` para decidir |
| `infra/` | OOP | implementación SQL de los repositorios (SQLAlchemy Core) |
| `api/` | Mixto | cada endpoint es una función; recibe servicios por inyección |

## Decisiones clave
- **El precio lo calcula solo el servidor.** El cliente envía edades, nunca montos.
- **Una transacción por petición** (`infra/db.py`): una venta se guarda completa o no se guarda.
- **Uso único atómico**: `UPDATE ... WHERE estado='activa' AND valido_hasta >= :ahora RETURNING id`.
- **La hora entra por parámetro** (`reloj`) para poder probar vencimientos sin esperar.
- **Días del dashboard en hora de Lima** (`America/Lima`), no en UTC.
- **Para añadir una regla de validación**: agregar una función a `REGLAS_POR_DEFECTO`; no se toca el resto.

## Despliegue propuesto
Navegador (taquilla, celular del operador, PC del supervisor) -> frontend estático (Vercel o Netlify)
-> API FastAPI (hosting gratuito, p. ej. Render) -> PostgreSQL en Neon (plan Free).
La cámara del escáner exige HTTPS (o localhost).
