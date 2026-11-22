# Despliegue en la nube (gratis): Neon + Render

```
Navegador ──HTTPS──▶  Render (contenedor Docker)  ──SQL (SSL)──▶  Neon (PostgreSQL)
                      ├─ /api  → API FastAPI
                      └─ /     → frontend React compilado
```

| Pieza | Servicio | Plan |
|---|---|---|
| Base de datos | **Neon** | Free |
| API + frontend (un solo contenedor) | **Render** (Web Service con Docker) | Free |
| Código | GitHub | gratis |

## Por qué un solo contenedor
- Una sola dirección con **HTTPS** (la cámara del escáner lo exige).
- Sin CORS: el frontend y la API comparten dominio (la API vive bajo `/api`).
- Un solo servicio que desplegar y vigilar.

## Archivos del despliegue
| Archivo | Para qué |
|---|---|
| `Dockerfile` | Compila el frontend (Node) y arma la imagen final (Python + frontend compilado) |
| `.dockerignore` | Evita copiar `.env`, `node_modules`, etc. a la imagen |
| `backend/app/web.py` | Punto de entrada de producción: monta la API en `/api` y sirve el frontend |
| `db/produccion/seed_produccion.sql` | Datos iniciales SIN usuarios de prueba (solo roles, juegos, tarifas y un administrador) |

## Variables de entorno en Render
| Variable | Valor |
|---|---|
| `DATABASE_URL` | Cadena **pooled** de Neon (host con `-pooler`), con `?sslmode=require` |
| `QR_SECRET` | Clave aleatoria larga **nueva** (no reutilices las de desarrollo) |
| `JWT_SECRET` | Otra clave aleatoria larga **nueva** |
| `CORS_ORIGINS` | La URL pública de la app (`https://....onrender.com`) |

Generar una clave: `python -c "import secrets; print(secrets.token_hex(32))"`

## Cuidados del plan gratuito
- **Render** duerme el servicio tras 15 minutos sin tráfico; la primera visita después tarda cerca de 1 minuto.
- **Neon** suspende el cómputo tras unos minutos sin consultas; la primera consulta tarda unos segundos más.
- Antes de una demostración: abrir la URL y entrar al sistema un par de minutos antes.
- No mantener la base despierta 24 horas: consume las horas de cómputo mensuales del plan gratuito.

## Seguridad antes de publicar
- **No cargar** `02_seed.sql` ni `03_demo_data.sql` en producción (traen usuarios con contraseñas conocidas).
- Usar `db/produccion/seed_produccion.sql` con una contraseña de administrador larga.
- Claves `QR_SECRET` y `JWT_SECRET` distintas a las de desarrollo y nunca en el repositorio.
- Pendiente (no implementado): límite de intentos de inicio de sesión.
