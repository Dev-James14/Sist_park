# Instrucciones para el agente: desplegar "Pleyling Park" en la nube

Eres un agente de IA que continúa un trabajo ya avanzado. Este documento tiene todo lo necesario: el contexto, lo que está verificado y lo que no, las tareas en orden con su criterio de aceptación, y las reglas que debes respetar. **Léelo completo antes de ejecutar nada.**

---

## 0. Reglas de trabajo (obligatorias)

1. **Responde en español.** La persona usuaria es una estudiante universitaria (UTP, curso *Lenguajes de Programación*). Quiere que le expliques **qué se hace y por qué** en cada paso, y avanzar **de a un paso**, confirmando el resultado antes de seguir.
2. **No inventes resultados.** Si un comando falla o no lo ejecutaste, dilo. Pega la salida real. Distingue siempre entre *verificado* y *escrito pero no probado*.
3. **Pide confirmación antes de cualquier acción destructiva:** `docker compose down -v`, `TRUNCATE`, `DROP`, borrar proyectos o bases en Neon/Render, `git push --force`.
4. **Los secretos nunca van en el repositorio, en commits, en capturas ni en el chat.** Ver sección 7.
5. **Hay pasos que solo puede hacer una persona** (crear cuentas, aceptar términos, copiar contraseñas desde una consola web). Márcalos como **[ACCIÓN HUMANA]**, explica exactamente qué hacer y espera la confirmación.
6. **No cambies reglas de negocio** (sección 2.3) sin preguntar. Si crees que algo está mal, propón el cambio y espera respuesta.
7. Tras cada tarea entrega el **informe corto** de la sección 10.

---

## 1. Objetivo

Publicar el sistema en internet con servicios **gratuitos**:

```
Navegador ──HTTPS──▶  Render (1 contenedor Docker)  ──SQL (SSL)──▶  Neon (PostgreSQL)
                      ├─ /api  → API FastAPI
                      └─ /     → frontend React compilado
```

| Pieza | Servicio | Plan |
|---|---|---|
| Base de datos | **Neon** | Free |
| API + frontend (un solo contenedor) | **Render** (Web Service, runtime Docker) | Free |
| Código fuente | **GitHub** (repositorio privado) | gratis |

**Por qué un solo contenedor:** una sola dirección con HTTPS (la cámara del escáner de QR solo funciona en HTTPS o `localhost`), sin CORS (frontend y API comparten dominio; la API vive bajo `/api`) y un único servicio que vigilar.

**Requisito académico que esto cumple:** el informe exige "el modelo de base de datos implementado en una solución free en la nube". Por eso conviene guardar **evidencias** (sección 9).

---

## 2. Contexto del proyecto

### 2.1 Qué es

Sistema web de gestión de entradas para **Pleyling Park**, un parque de juegos mecánicos de Comas (Lima, Perú). Funciones: venta de entradas con precio por edad, QR firmado de un solo uso, validación en cada juego, dashboard y roles.

**Paradigmas exigidos por el curso:** núcleo **funcional** (funciones puras) + capas **orientadas a objetos**.

### 2.2 Stack y estructura

| Capa | Tecnología |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2 (Core + SQL explícito), psycopg 3, PyJWT, bcrypt, qrcode |
| Frontend | TypeScript, React 18, Vite 5, Tailwind 3, recharts, html5-qrcode, qrcode.react |
| Base de datos | PostgreSQL 17 (Docker en local, Neon en la nube) |

```
parque-entradas/
├── Dockerfile                  imagen de producción (compila el frontend y arma la API)
├── .dockerignore
├── docker-compose.yml          SOLO desarrollo local: PostgreSQL 17 + pgAdmin
├── .env.example                variables de entorno (copiar a .env; el .env NO se sube)
├── db/
│   ├── 01_schema.sql           tablas, restricciones, índices y 6 vistas
│   ├── 02_seed.sql             datos de DESARROLLO (usuarios de prueba) → NO usar en producción
│   ├── 03_demo_data.sql        datos de demostración → NO usar en producción
│   ├── produccion/seed_produccion.sql   datos iniciales de PRODUCCIÓN (sin usuarios de prueba)
│   └── consultas/revision.sql  consultas de revisión manual
├── backend/
│   ├── requirements.txt · requirements-dev.txt · pytest.ini
│   ├── app/
│   │   ├── main.py             API (rutas en la raíz). Uso local: uvicorn app.main:app
│   │   ├── web.py              PRODUCCIÓN: monta la API en /api y sirve el frontend en /
│   │   ├── config.py           lee variables de entorno
│   │   ├── core/               [FUNCIONAL, puro] pricing, qr_payload, validation, permissions, metrics, user_rules, catalog_rules
│   │   ├── domain/             [OOP] entities, repositories (interfaces), errors
│   │   ├── services/           [OOP] ticket, validation, auth, user, catalog, dashboard, qr
│   │   ├── infra/              [OOP] db.py (conexión), sql_repositories.py (SQL)
│   │   └── api/                rutas FastAPI, schemas, deps (control de acceso por rol)
│   └── tests/unit/             91 pruebas sin base de datos (repositorios en memoria)
├── frontend/src/               api · types · utils · hooks · components · pages
└── docs/                       DESPLIEGUE.md (guía de referencia) y este archivo
```

### 2.3 Reglas de negocio (NO modificar sin preguntar)

- **Cada entrada es de UN solo juego** y solo se acepta en ese juego. Cada **juego tiene sus propias tarifas** por rango de edad.
- **El precio lo calcula siempre el servidor.** El cliente envía `juego_id` y `edad`, nunca montos (`POST /ventas/cotizar` y `POST /ventas`).
- **QR** = `id_entrada|vigencia|firma HMAC-SHA256` firmado con `QR_SECRET`. **Un solo uso**, con `UPDATE ... WHERE estado='activa' AND valido_hasta >= :ahora RETURNING id` (atómico).
- **Vigencia:** la entrada vence **5 horas después de comprarla** (`HORAS_DE_VALIDEZ = 5` en `services/ticket_service.py`; función pura `vencimiento_despues_de_horas` en `core/validation.py`). **El parque opera las 24 horas**, así que no hay hora de cierre: una compra a las 23:30 vale hasta las 04:30 del día siguiente. Esta regla fue definida por la persona usuaria.
- **Día del dashboard** y fechas: zona `America/Lima`, no UTC.
- **Roles y permisos** (los comprueba el backend en cada petición; el frontend solo oculta pantallas):

| Rol | Permisos |
|---|---|
| admin | administrar usuarios y roles; crear juegos y editar tarifas por juego; ver el dashboard |
| supervisor | ver el dashboard; buscar y **anular** entradas |
| taquillero | vender (elige juego, ve las tarifas de ese juego) |
| operador | validar entradas **solo de su juego asignado** (el backend rechaza otro juego con 403) |

- El **rol y el estado de la cuenta se leen de la base en cada petición**: desactivar a alguien o cambiarle el rol surte efecto de inmediato.
- Un admin no puede quitarse su propio rol ni desactivarse, ni dejar al sistema sin administradores activos.

### 2.4 API (resumen; en producción todas bajo `/api`)

| Método y ruta | Permiso |
|---|---|
| `GET /health` · `GET /health/db` | público |
| `POST /auth/login` · `GET /auth/me` | público · sesión |
| `GET /juegos` · `GET /juegos/{id}/tarifas` | sesión |
| `POST /ventas/cotizar` · `POST /ventas` · `GET /entradas/{id}/qr` | vender |
| `GET /entradas?q=` · `POST /entradas/{id}/anular` | anular |
| `POST /validaciones` · `GET /validaciones/recientes` | validar |
| `GET /dashboard/resumen?dias=7` | reportes |
| `GET/POST /usuarios` · `PUT /usuarios/{id}` · `POST /usuarios/{id}/password` · `GET /roles` | usuarios |
| `GET/POST /admin/juegos` · `PUT /admin/juegos/{id}` · `GET/POST /admin/juegos/{id}/tarifas` · `PUT /admin/tarifas/{id}` | tarifas |

### 2.5 Esquema de base de datos (versión vigente)

**7 tablas:** `roles`, `juegos`, `tarifas` (con `juego_id`), `usuarios`, `ventas`, `entradas` (con `juego_id`), `validaciones`.
**6 vistas:** `v_ventas_diarias`, `v_entradas_por_categoria`, `v_ventas_por_juego`, `v_estado_entradas`, `v_afluencia_por_hora_juego`, `v_ingresos_por_taquillero`.
**Extensiones requeridas:** `pgcrypto` y `btree_gist` (el esquema las crea con `CREATE EXTENSION IF NOT EXISTS`; Neon las admite).

> **Atención:** hubo una versión anterior con 8 tablas (existía `entrada_juegos`). Si ves ese número en documentación vieja o en una base local antigua, está desactualizado.

---

## 3. Entorno de la persona usuaria

| Dato | Valor |
|---|---|
| Sistema | Windows, terminal **CMD** (no PowerShell) |
| Proyecto | `E:\UTP\Ciclo actual\Lenguajes de programacion\Proyecto` (la ruta tiene espacios: usar comillas) |
| Versiones | Python 3.13.5, Node 22.15.0, Docker 29.7.2 (Docker Desktop, backend WSL2) |
| Particularidad 1 | Tiene un **PostgreSQL instalado en Windows** en el puerto 5432. Por eso el contenedor publica la base en el **5433**. Si la API se conecta al 5432 verá error de contraseña en español: es el otro servidor. |
| Particularidad 2 | Docker Desktop tuvo un aviso por una distro "Ubuntu" de WSL rota; se resolvió con *Skip WSL distro integration*. Desactivar esa integración si reaparece. |
| `.env` local | Existe con claves de **desarrollo** que fueron pegadas en una conversación: **no reutilizarlas en producción**. |

---

## 4. Estado actual: qué está verificado y qué no

### Verificado
- **91 pruebas unitarias** pasan (`cd backend && python -m pytest`, o `python -m unittest discover -s tests -t .`). Cubren núcleo funcional y servicios con repositorios falsos.
- La base local en Docker se levantó bien con una **versión anterior** del esquema (8 tablas) y la API funcionó contra ella desde Swagger: login, venta, validación con QR, uso único ("ya usada"), QR falsificado, 403 por rol, dashboard.

### Escrito pero NO confirmado en ejecución real (verifícalo en la tarea T0)
- Todo el **código SQL de `infra/sql_repositories.py` tras el cambio "entrada por juego"** (tarifas por juego, clave foránea compuesta, restricción de exclusión por juego, búsqueda de entradas para anular).
- Los scripts `db/01_schema.sql`, `02_seed.sql`, `03_demo_data.sql` **actualizados** (versión por juego).
- **Todo el frontend**: se escribió y revisó con el compilador de TypeScript usando declaraciones simplificadas de las librerías; **nunca se compiló con `npm run build` real ni se vio funcionando** en un navegador.
- **`Dockerfile`, `.dockerignore`, `backend/app/web.py`** y `db/produccion/seed_produccion.sql`.
- Los parámetros `connect_timeout` y `prepare_threshold=None` en `infra/db.py` (documentados en psycopg 3, pero no probados contra Neon).
- Módulos de administración de usuarios, juegos/tarifas y anulación (probados solo en unitarias).

> Consecuencia: **no culpes a Neon o Render de un fallo hasta haber comprobado que el sistema funciona en local (T0–T2).**

---

## 5. Hechos de los servicios (verificados en su documentación; revisa la consola por si cambió)

**Render (plan Free, Web Service):** admite Docker; no pide tarjeta; se **duerme tras 15 minutos sin tráfico** y la siguiente visita tarda **~1 minuto**; 750 horas de instancia gratis al mes. Da HTTPS automático.

**Neon (plan Free):** PostgreSQL serverless; **0,5 GB** de almacenamiento y **100 horas de cómputo** por proyecto; el cómputo se suspende tras ~5 minutos sin consultas (la primera consulta después tarda unos segundos); ofrece dos cadenas de conexión: **pooled** (host con `-pooler`) y **directa**; admite `pgcrypto` y `btree_gist`.

Implicaciones: avisar a la persona de que **antes de una demostración debe abrir la URL y entrar unos minutos antes**. **No** configurar pings para mantener la base despierta 24 h (consume las horas de cómputo).

---

## 6. Tareas (ejecutar en orden)

Cada tarea tiene **qué hacer, por qué y criterio de aceptación**. No pases a la siguiente sin cumplir el criterio.

### T0. Dejar el entorno local consistente y verificarlo
**Por qué:** los últimos cambios (entrada por juego) cambiaron el esquema; la base local vieja no sirve y nunca se probó la versión nueva.

1. Obtener el código vigente: usar `parque-entradas-completo.zip` (todo el proyecto con todos los cambios aplicados). Descomprimir sobre la carpeta del proyecto **sin borrar `.env`**. Ese zip ya publica la base en el puerto **5433**.
2. Confirmar que el `.env` tiene `DATABASE_URL=postgresql://parque:parque_dev@localhost:5433/parque` y las claves `QR_SECRET` y `JWT_SECRET` definidas.
3. **[Pedir confirmación]** Recrear la base local (borra datos de prueba, no importa):
   ```
   docker compose down -v
   docker compose up -d
   docker compose ps
   ```
   Esperar `healthy`.
4. Comprobar el esquema nuevo:
   ```
   docker compose exec db psql -U parque -d parque -c "\dt"
   docker compose exec db psql -U parque -d parque -c "SELECT j.nombre, count(*) AS tarifas FROM tarifas t JOIN juegos j ON j.id=t.juego_id GROUP BY j.nombre ORDER BY 1;"
   ```
   **Aceptación:** 7 tablas; 6 juegos con 4 tarifas cada uno; `ventas` y `entradas` con datos de demostración.
5. Backend:
   ```
   cd backend
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements-dev.txt
   python -m pytest
   uvicorn app.main:app --reload --env-file ../.env
   ```
   **Aceptación:** `91 passed`; `http://localhost:8000/health/db` responde `{"estado":"ok","base_de_datos":"conectada"}`.
   *Si `pip install` falla con Python 3.13, sugerir instalar Python 3.12.*
6. Prueba funcional por Swagger (`http://localhost:8000/docs`), en este orden:
   - Login `rquispe@pleylingpark.pe` / `taquilla123` → botón *Authorize* con el token (sin escribir "Bearer").
   - `GET /juegos`, `GET /juegos/1/tarifas`.
   - `POST /ventas/cotizar` con `{"items":[{"juego_id":1,"edad":8},{"juego_id":2,"edad":35}]}` (cotizar no guarda nada y no lleva `metodo_pago`).
   - `POST /ventas` con `{"items":[{"juego_id":1,"edad":8}],"metodo_pago":"efectivo"}`. Copiar el campo `qr`.
   - Login `operador1@pleylingpark.pe` / `operador123` (operador del juego 1) → `POST /validaciones` con `{"payload":"<qr>","juego_id":1}` → **aceptada**; repetir → **"ya usada"**.
   - Con un QR de un juego distinto al del operador → **403** (operador asignado a otro juego).
   - Login `supervisor@pleylingpark.pe` / `supervisor123` → `GET /entradas` y `POST /entradas/{id}/anular`; `GET /dashboard/resumen`.
   - Login `admin@pleylingpark.pe` / `admin123` → `GET /admin/juegos`, crear un juego, editar una tarifa, `GET /usuarios`.

   **Aceptación:** todo lo anterior responde como se describe. Si algo da 500, leer el **final del traceback** en la terminal de `uvicorn`, corregir y repetir. **No avances con un fallo abierto.**

### T1. Compilar el frontend de verdad
**Por qué:** el `Dockerfile` ejecuta `npm run build` (incluye revisión de tipos). Un error de tipos rompería el despliegue en la nube, y aquí es más fácil corregirlo.

```
cd frontend
copy .env.example .env
npm install
npm run build
```
**Aceptación:** termina con `✓ built` y existe `frontend\dist`. Si hay errores `TS....`, corregirlos en el código (los tipos están en `frontend/src/types/index.ts`) y repetir. Luego `npm run dev`, abrir `http://localhost:5173` y recorrer las pantallas de los 4 roles (usar una ventana de incógnito por rol: la sesión se guarda en el navegador).

### T2. Probar el contenedor en local
**Por qué:** valida `Dockerfile`, `web.py` y el servicio del frontend antes de subir nada.

Con Docker Desktop abierto y la base local encendida, desde la **raíz**:
```
docker build -t pleyling-park .
docker run --rm -p 8000:8000 --env-file .env -e DATABASE_URL=postgresql://parque:parque_dev@host.docker.internal:5433/parque pleyling-park
```
`host.docker.internal` es cómo un contenedor ve el PC; dentro del contenedor `localhost` sería él mismo.

**Aceptación:** `http://localhost:8000` muestra el login; `http://localhost:8000/api/health` y `/api/health/db` responden `ok`; `http://localhost:8000/api/docs` abre Swagger; una venta completa funciona. Recargar `http://localhost:8000/usuarios` (ruta del frontend) **no** da 404: devuelve la app.

### T3. Neon: crear la base y cargar el esquema
**[ACCIÓN HUMANA]** crear cuenta en Neon y el proyecto:
- Nombre: `pleyling-park`. PostgreSQL: la versión más reciente disponible. Región: la más cercana a la región que se elija en Render (idealmente la misma zona; verificar las opciones que muestre la consola).
- En *Connect*, copiar **dos** cadenas: **pooled** (host con `-pooler`) y **directa** (apagar el interruptor *Pooled connection*). Guardarlas en un gestor de contraseñas. **No pegarlas en el chat.**

Cargar el esquema usando la cadena **directa** (el contenedor `postgres:17` trae `psql`; no hace falta instalarlo). Desde la raíz, en CMD:
```
docker run --rm -i -v "%cd%\db:/db" postgres:17 psql "CADENA_DIRECTA" -v ON_ERROR_STOP=1 -f /db/01_schema.sql
```
Luego los datos iniciales **de producción** (NO `02_seed.sql` NI `03_demo_data.sql`):
```
docker run --rm -i -v "%cd%\db:/db" postgres:17 psql "CADENA_DIRECTA" -v ON_ERROR_STOP=1 -v admin_nombre="Nombre Apellido" -v admin_email="correo@dominio.pe" -v admin_password="CLAVE-LARGA-Y-UNICA" -f /db/produccion/seed_produccion.sql
```
- La contraseña debe tener **≥ 10 caracteres**; si no, el script se detiene con "division by zero" (a propósito).
- En CMD evitar los caracteres `%`, `^`, `&` y `"` en la contraseña: usar letras, números, `-`, `_`, `.`.
- Las comillas alrededor de la cadena son obligatorias (contiene `&` y `?`).

**Aceptación:** verificar en el *SQL Editor* de Neon (o con `psql`):
```sql
SELECT (SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE') AS tablas,
       (SELECT count(*) FROM information_schema.views  WHERE table_schema='public') AS vistas,
       (SELECT count(*) FROM roles) AS roles, (SELECT count(*) FROM juegos) AS juegos,
       (SELECT count(*) FROM tarifas) AS tarifas, (SELECT count(*) FROM usuarios) AS usuarios;
```
Esperado: `tablas=7, vistas=6, roles=4, juegos=6, tarifas=24, usuarios=1`.
Si falla `CREATE EXTENSION` (permisos), mostrar el error textual; no improvisar.

### T4. GitHub
Comprobar `git --version`. En la raíz:
```
git init
git add .
git status
```
**Antes de confirmar, revisar `git status`:** no deben aparecer `.env`, `node_modules`, `.venv` ni `dist`. (El `.gitignore` ya los excluye; si aparece alguno, detenerse y corregir.) Debe incluirse `frontend/package-lock.json`.
```
git commit -m "Sistema de gestion de entradas - Pleyling Park"
git branch -M main
```
**[ACCIÓN HUMANA]** crear un repositorio **privado** vacío en GitHub y ejecutar los dos comandos que GitHub muestra (`git remote add origin ...` y `git push -u origin main`). Pueden pedir un token personal en lugar de la contraseña.

**Aceptación:** el repositorio en GitHub muestra el código y **no** contiene `.env`.

### T5. Render: crear el servicio
**[ACCIÓN HUMANA]** en render.com: *New → Web Service* → conectar GitHub y elegir el repositorio.

| Campo | Valor |
|---|---|
| Language / Runtime | **Docker** (detecta el `Dockerfile` de la raíz) |
| Branch | `main` |
| Region | cercana a la de Neon |
| Instance type | **Free** |
| Health Check Path (Advanced) | `/api/health` |
| Auto-Deploy | activado |

**Variables de entorno** (generar claves nuevas con `python -c "import secrets; print(secrets.token_hex(32))"`; una distinta para cada clave):

| Variable | Valor |
|---|---|
| `DATABASE_URL` | cadena **pooled** de Neon (con `?sslmode=require`) |
| `QR_SECRET` | clave nueva |
| `JWT_SECRET` | otra clave nueva |
| `CORS_ORIGINS` | la URL del servicio (`https://<nombre>.onrender.com`; se conoce tras crearlo, luego editar) |

> `config.py` convierte `postgresql://` en `postgresql+psycopg://` por sí solo; no hace falta tocarlo. `STATIC_DIR` y el puerto (`PORT`) ya están resueltos en el `Dockerfile`/Render.

La primera construcción tarda varios minutos (compila el frontend y la imagen). Seguir el log: debe terminar con *Your service is live*.

**Aceptación:** `https://<servicio>.onrender.com/api/health/db` responde `{"estado":"ok","base_de_datos":"conectada"}`. La primera respuesta puede tardar ~1 min (arranque en frío de Render + despertar de Neon).

### T6. Pruebas de humo en la URL pública
1. Abrir la URL → aparece el login. Entrar con el **administrador** creado en T3.
2. En **Usuarios**: crear un supervisor, un taquillero y **un operador por juego** (cada operador con su juego asignado). Usar contraseñas fuertes. Probar editar un rol y desactivar/activar una cuenta.
3. En **Juegos y tarifas**: revisar los 6 juegos, editar una tarifa, crear un juego nuevo.
4. Con el taquillero: elegir un juego, ver sus tarifas, armar un pedido (puede mezclar juegos), cobrar → QR con su código visible.
5. Con el operador del juego: abrir **Escáner** en un **celular** (permitir cámara; funciona porque la URL es HTTPS), escanear el QR → **ACEPTADA**; escanear otra vez → **RECHAZADA (ya usada)**; escanear una entrada de **otro juego** → rechazo que indica para qué juego sí vale. Verificar el historial.
6. Con el supervisor: **Anular entradas**, buscar por código y anular una entrada activa; comprobar que su QR deja de valer y que el Dashboard excluye sus ingresos.
7. Con admin/supervisor: **Dashboard** con ingresos por día, por categoría, por juego, por taquillero y afluencia por hora.

**Aceptación:** los 7 puntos funcionan. Para probar el vencimiento hay que esperar 5 horas (o usar las pruebas unitarias, que lo simulan con un reloj falso); en el escáner una entrada vencida aparece como RECHAZADA con el motivo "La entrada está vencida".

### T7. Cierre de seguridad
- Confirmar que **no existen** en producción los usuarios de prueba (`admin123`, `taquilla123`, etc.): intentar entrar con ellos debe fallar.
- Confirmar que `.env` no está en GitHub.
- Si alguna clave o cadena de Neon se compartió en un chat o captura, **rotarla** (nueva contraseña en Neon, nuevas `QR_SECRET`/`JWT_SECRET` en Render) y reimplementar. Rotar `QR_SECRET` invalida los QR ya emitidos.

---

## 7. Seguridad: reglas estrictas

1. `.env`, cadenas de conexión de Neon, contraseñas y claves **no se escriben** en archivos versionados, commits, capturas ni mensajes del chat.
2. Producción usa claves **distintas** a las de desarrollo.
3. En producción **no se cargan** `02_seed.sql` ni `03_demo_data.sql`.
4. Contraseña del administrador de producción: larga y única.
5. Si ves un secreto expuesto, avisa a la persona usuaria y propón rotarlo.
6. Limitaciones conocidas (informarlas, no ocultarlas): **no hay límite de intentos de inicio de sesión**; el token de sesión se guarda en `localStorage` (riesgo si hubiera XSS); `/api/docs` es público.

---

## 8. Problemas frecuentes

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| API local: error de contraseña **en español** para el usuario `parque` | Se conecta al PostgreSQL de Windows (puerto 5432) | Usar el puerto 5433 en `DATABASE_URL` y reiniciar la API (lee `.env` solo al arrancar) |
| `500` en un endpoint | Error de código | Leer el final del traceback en la terminal de `uvicorn` |
| `401` en todo | Token vencido o sin pegar | Repetir login y *Authorize* |
| `403` inesperado | Rol equivocado, o operador de otro juego | Es la regla funcionando; confirmar el usuario |
| `npm run build` falla con `TS...` | Tipo incorrecto en el frontend | Corregir (ver T1) |
| `docker build` falla en `npm install` | Red o versión de Node | Reintentar; revisar el log |
| `psql` en CMD: error de sintaxis con la cadena | Faltan comillas, o la contraseña tiene `%`/`&` | Poner comillas dobles; cambiar la contraseña |
| `CREATE EXTENSION btree_gist` falla en Neon | Permisos del rol | Mostrar el error; revisar que se use el rol propietario del proyecto |
| Render: *Deploy failed* | Error en la construcción | Leer el log; casi siempre es `npm run build` o `pip install` |
| `/api/health/db` da 500 en Render | `DATABASE_URL` mal copiada o sin `sslmode=require` | Revisar la variable; usar la cadena pooled completa |
| Primera visita muy lenta | Arranque en frío de Render y Neon | Esperar ~1 min; es el plan gratuito |
| La cámara no abre | Sitio sin HTTPS o permiso denegado | Usar la URL `https://` de Render y permitir la cámara |
| `prepared statement ... does not exist` | Pooler de Neon con sentencias preparadas | `infra/db.py` ya usa `prepare_threshold=None`; confirmar que esa versión está desplegada |

---

## 9. Evidencias para el informe (pedir capturas a la persona usuaria)

El informe final (Word) incluye una sección "Implementación de la base de datos en la nube". Pide capturas de:
1. Panel del proyecto `pleyling-park` en Neon (nombre, región, versión de PostgreSQL, plan Free).
2. El *SQL Editor* de Neon con el resultado de la consulta de verificación (7 tablas, 6 vistas).
3. Las tablas visibles en la pestaña de tablas de Neon.
4. El servicio en Render con estado *Live* y la URL.
5. La app funcionando en la URL pública (login, taquilla, escáner en el celular, dashboard).
6. `https://<servicio>.onrender.com/api/health/db` respondiendo `ok`.

**Pendiente de la persona usuaria (fuera de tu alcance salvo que te lo pida):** el informe Word ya redactado describe el modelo **antiguo** (8 tablas con `entrada_juegos`, tarifas globales). Debe actualizarse al modelo vigente (7 tablas, tarifas y entradas por juego) y sus secciones 11 a 17 (nube, modelo físico, arquitectura, tecnologías, conclusiones, anexos) siguen sin escribirse.

---

## 10. Formato del informe que entregas tras cada tarea

```
Tarea: T<n> – <nombre>
Estado: completada | bloqueada | necesita acción humana
Qué hice (1–3 líneas) y por qué:
Salida relevante (pegada tal cual, sin secretos):
Criterio de aceptación: cumplido / no cumplido (por qué)
Siguiente paso:
```

Si algo queda **sin verificar**, dilo explícitamente en el informe.

---

## 11. Trabajo pendiente después del despliegue (solo proponer, no ejecutar sin pedir permiso)

- Limitar intentos de inicio de sesión (proteger `/auth/login`).
- Pruebas de integración contra una base real (`backend/tests/integration/`, hoy vacía).
- Migraciones con Alembic (hoy el esquema es `db/01_schema.sql`; cambiarlo en producción exige SQL manual).
- Pruebas de rendimiento y copia de seguridad periódica (`pg_dump`) de Neon.
- Actualizar el informe Word al modelo vigente y redactar las secciones 11 a 17.
