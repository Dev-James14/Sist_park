# Pleyling Park - Sistema de gestión de entradas

Venta de entradas con precio por edad, QR firmado de un solo uso, validación en cada juego,
dashboard y roles (admin, supervisor, taquillero, operador).

**Paradigmas:** núcleo funcional (`backend/app/core`, funciones puras) + capas orientadas a objetos
(`domain`, `services`, `infra`). Los objetos hacen la entrada/salida y delegan las decisiones a funciones puras.

## Estructura

```
parque-entradas/
├── docker-compose.yml        PostgreSQL 17 + pgAdmin (local)
├── .env.example              variables de entorno (copiar a .env)
├── Dockerfile                imagen de producción (API + frontend compilado)
├── db/                       scripts SQL (se cargan solos al crear el contenedor)
│   ├── 01_schema.sql         tablas, restricciones, índices y vistas
│   ├── 02_seed.sql           roles, juegos, tarifas POR JUEGO y usuarios de prueba
│   ├── 03_demo_data.sql      datos de demostración (solo desarrollo)
│   └── consultas/revision.sql
├── backend/                  Python 3.12 + FastAPI
│   ├── app/
│   │   ├── core/             [FUNCIONAL] pricing, qr_payload, validation, permissions, metrics
│   │   ├── domain/           [OOP] entities (Usuario y 4 subclases, Venta, Entrada...), repositories (interfaces)
│   │   ├── services/         [OOP] ticket, validation, auth, qr, dashboard
│   │   ├── infra/            [OOP] db (conexión), sql_repositories (SQL)
│   │   ├── api/              rutas FastAPI, schemas, deps (control de acceso por rol)
│   │   ├── config.py         variables de entorno
│   │   └── main.py
│   └── tests/                unit/ (núcleo y servicios, sin BD) · integration/ (pendiente)
├── frontend/                 TypeScript + React (Vite) + Tailwind
│   └── src/ api · types · utils · hooks · components · pages
└── docs/                     diagramas de arquitectura
```

## Puesta en marcha

### 1. Base de datos
```bash
cp .env.example .env
docker compose up -d
```
pgAdmin: http://localhost:5050. Para reiniciar la base desde cero: `docker compose down -v && docker compose up -d`.

### 2. Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m pytest                                        # o: python -m unittest discover -s tests -t .
uvicorn app.main:app --reload --env-file ../.env
```
API en http://localhost:8000 · documentación interactiva en http://localhost:8000/docs

### 3. Frontend
```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```
Abrir http://localhost:5173

## Usuarios de prueba (solo desarrollo; vienen de `db/02_seed.sql`)

| Rol | Correo | Contraseña |
|---|---|---|
| admin | admin@pleylingpark.pe | admin123 |
| supervisor | supervisor@pleylingpark.pe | supervisor123 |
| taquillero | rquispe@pleylingpark.pe | taquilla123 |
| operador | operador1@pleylingpark.pe ... operador6@... | operador123 |

## Cómo funciona la venta (importante)

- **Cada entrada es de UN solo juego** y solo se acepta en ese juego. Un visitante que quiere dos juegos lleva dos entradas.
- **Cada juego tiene sus propias tarifas** por rango de edad (el precio del adulto en un juego no es el de otro).
- El taquillero elige el juego, ve **las tarifas de ese juego** y agrega la edad de cada visitante. El precio lo calcula siempre el servidor
  (`POST /ventas/cotizar` muestra el total antes de cobrar).
- **Cada entrada vence 5 horas después de comprarla** (el parque opera las 24 horas). La constante es `HORAS_DE_VALIDEZ` en `backend/app/services/ticket_service.py`.
- El operador está **asignado a un juego** y solo valida en ese juego. Si escanea una entrada de otro juego, la pantalla dice para cuál sí vale.

## Permisos por rol

| Rol | Puede |
|---|---|
| admin | administrar usuarios y roles, **crear juegos y editar las tarifas de cada juego**, ver el dashboard |
| supervisor | ver el dashboard, **buscar y anular entradas** |
| taquillero | vender (elige juego, ve sus tarifas) |
| operador | validar entradas de su juego (escáner con historial) |

El frontend solo oculta pantallas; **el backend es quien bloquea** (`api/deps.py: requiere(permiso)`).
El rol y el estado de la cuenta se leen de la base en cada petición: desactivar a alguien o cambiarle el rol surte efecto de inmediato.

## API (resumen)

| Método y ruta | Permiso |
|---|---|
| `POST /auth/login` · `GET /auth/me` | público · sesión |
| `GET /juegos` · `GET /juegos/{id}/tarifas` | sesión iniciada |
| `POST /ventas/cotizar` · `POST /ventas` (cuerpo: `items: [{juego_id, edad}]` y `metodo_pago`) | vender |
| `GET /entradas/{id}/qr` (PNG) | vender |
| `GET /entradas?q=CODIGO` · `POST /entradas/{id}/anular` | anular (supervisor) |
| `POST /validaciones` · `GET /validaciones/recientes` | validar (operador) |
| `GET /dashboard/resumen?dias=7` | reportes |
| `GET/POST /usuarios` · `PUT /usuarios/{id}` · `POST /usuarios/{id}/password` · `GET /roles` | usuarios (admin) |
| `GET/POST /admin/juegos` · `PUT /admin/juegos/{id}` | tarifas (admin) |
| `GET/POST /admin/juegos/{id}/tarifas` · `PUT /admin/tarifas/{id}` | tarifas (admin) |

## Estado actual

| Parte | Estado |
|---|---|
| `core/` y `services/` | implementados y probados (91 pruebas unitarias, sin BD) |
| `infra/` (SQL), `api/`, `frontend/` | escritos pero **aún sin ejecutar**: probar con la base levantada |
| Pruebas de integración con BD | pendiente (`backend/tests/integration/`) |
| Migraciones con Alembic | pendiente (por ahora el esquema es `db/01_schema.sql`) |
| Dockerfiles de api y web | pendiente |

## Despliegue en la nube
Guía completa en [`docs/DESPLIEGUE.md`](docs/DESPLIEGUE.md): base de datos en **Neon** y la aplicación (API + frontend) en **Render** con el `Dockerfile` de la raíz.
En producción usa `db/produccion/seed_produccion.sql` (sin usuarios de prueba) y claves `QR_SECRET` / `JWT_SECRET` nuevas.
