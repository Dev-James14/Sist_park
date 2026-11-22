-- =====================================================================
-- Pleyling Park - Esquema de base de datos (PostgreSQL 14 o superior)
-- Cada ENTRADA es para UN solo juego y cada juego tiene sus propias TARIFAS por edad.
-- Compatible con Neon. Extensiones: pgcrypto (solo seed) y btree_gist (tarifas sin cruces).
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;     -- crypt()/gen_salt() para el seed de desarrollo
CREATE EXTENSION IF NOT EXISTS btree_gist;   -- permite combinar "mismo juego" con "rangos de edad cruzados"

-- ---------- Catálogos ----------
CREATE TABLE roles (
    id      SERIAL PRIMARY KEY,
    nombre  VARCHAR(30) NOT NULL UNIQUE
);

CREATE TABLE juegos (
    id      SERIAL PRIMARY KEY,
    nombre  VARCHAR(80) NOT NULL UNIQUE,
    activo  BOOLEAN NOT NULL DEFAULT TRUE          -- no se borran, se desactivan
);

-- Tarifas POR JUEGO: cada juego tiene sus rangos de edad y sus precios
CREATE TABLE tarifas (
    id        SERIAL PRIMARY KEY,
    juego_id  INT           NOT NULL REFERENCES juegos(id),
    categoria VARCHAR(30)   NOT NULL,
    edad_min  INT           NOT NULL CHECK (edad_min >= 0),
    edad_max  INT           NOT NULL,
    precio    NUMERIC(10,2) NOT NULL CHECK (precio >= 0),
    activa    BOOLEAN       NOT NULL DEFAULT TRUE,  -- no se borran, se desactivan
    CHECK (edad_min <= edad_max),
    CONSTRAINT tarifas_id_juego_uk UNIQUE (id, juego_id),
    -- Dentro de un mismo juego, dos tarifas activas no pueden cruzar sus rangos de edad
    CONSTRAINT tarifas_sin_solape
        EXCLUDE USING gist (juego_id WITH =, int4range(edad_min, edad_max, '[]') WITH &&) WHERE (activa)
);

-- ---------- Usuarios (herencia como tabla única: el rol define el tipo) ----------
CREATE TABLE usuarios (
    id                 SERIAL PRIMARY KEY,
    nombre             VARCHAR(100) NOT NULL,
    email              VARCHAR(120) NOT NULL UNIQUE,
    password_hash      TEXT         NOT NULL,
    rol_id             INT          NOT NULL REFERENCES roles(id),
    puesto             VARCHAR(40),                          -- solo taquilleros
    juego_asignado_id  INT          REFERENCES juegos(id),   -- solo operadores
    activo             BOOLEAN      NOT NULL DEFAULT TRUE,
    creado_en          TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- ---------- Ventas y entradas ----------
CREATE TABLE ventas (
    id             BIGSERIAL PRIMARY KEY,
    taquillero_id  INT           NOT NULL REFERENCES usuarios(id),
    metodo_pago    VARCHAR(20)   NOT NULL CHECK (metodo_pago IN ('efectivo', 'tarjeta')),
    total          NUMERIC(10,2) NOT NULL CHECK (total >= 0),
    creada_en      TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE entradas (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),   -- va dentro del QR
    venta_id        BIGINT        NOT NULL REFERENCES ventas(id),
    juego_id        INT           NOT NULL REFERENCES juegos(id), -- la entrada vale SOLO para este juego
    tarifa_id       INT           NOT NULL,
    edad_visitante  INT           NOT NULL CHECK (edad_visitante BETWEEN 0 AND 120),
    precio_pagado   NUMERIC(10,2) NOT NULL CHECK (precio_pagado >= 0),  -- copia del precio al vender
    valido_hasta    TIMESTAMPTZ   NOT NULL,
    estado          VARCHAR(15)   NOT NULL DEFAULT 'activa'
                    CHECK (estado IN ('activa', 'usada', 'anulada')),
    usada_en        TIMESTAMPTZ,
    creada_en       TIMESTAMPTZ   NOT NULL DEFAULT now(),
    -- La tarifa aplicada debe ser una tarifa DE ESE MISMO juego
    CONSTRAINT entradas_tarifa_del_juego FOREIGN KEY (tarifa_id, juego_id) REFERENCES tarifas (id, juego_id),
    -- Una entrada está 'usada' si y solo si tiene fecha de uso
    CHECK ((estado = 'usada') = (usada_en IS NOT NULL))
);

-- ---------- Historial de escaneos (aceptados y rechazados) ----------
CREATE TABLE validaciones (
    id           BIGSERIAL PRIMARY KEY,
    entrada_id   UUID REFERENCES entradas(id),            -- NULL si el QR era inválido
    juego_id     INT         NOT NULL REFERENCES juegos(id),   -- juego donde se escaneó
    operador_id  INT         NOT NULL REFERENCES usuarios(id),
    resultado    VARCHAR(10) NOT NULL CHECK (resultado IN ('aceptada', 'rechazada')),
    motivo       VARCHAR(40),                             -- 'ya usada', 'vencida', 'juego no incluido', 'firma inválida'...
    validada_en  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------- Índices ----------
CREATE INDEX idx_usuarios_rol         ON usuarios (rol_id);
CREATE INDEX idx_tarifas_juego        ON tarifas (juego_id);
CREATE INDEX idx_ventas_fecha         ON ventas (creada_en);
CREATE INDEX idx_ventas_taquillero    ON ventas (taquillero_id);
CREATE INDEX idx_entradas_venta       ON entradas (venta_id);
CREATE INDEX idx_entradas_juego       ON entradas (juego_id);
CREATE INDEX idx_entradas_estado      ON entradas (estado);
CREATE INDEX idx_validaciones_fecha   ON validaciones (validada_en);
CREATE INDEX idx_validaciones_juego   ON validaciones (juego_id, validada_en);
CREATE INDEX idx_validaciones_entrada ON validaciones (entrada_id);

-- ---------- Vistas para el dashboard (día en hora de Lima; las entradas anuladas no cuentan) ----------
CREATE VIEW v_ventas_diarias AS
SELECT (v.creada_en AT TIME ZONE 'America/Lima')::date AS dia,
       COUNT(DISTINCT v.id)                            AS ventas,
       COUNT(e.id)                                     AS entradas,
       SUM(e.precio_pagado)                            AS ingresos
FROM ventas v
JOIN entradas e ON e.venta_id = v.id
WHERE e.estado <> 'anulada'
GROUP BY 1
ORDER BY 1 DESC;

CREATE VIEW v_entradas_por_categoria AS
SELECT t.categoria,
       COUNT(e.id)          AS entradas,
       SUM(e.precio_pagado) AS ingresos
FROM entradas e
JOIN tarifas t ON t.id = e.tarifa_id
WHERE e.estado <> 'anulada'
GROUP BY t.categoria
ORDER BY entradas DESC;

CREATE VIEW v_ventas_por_juego AS
SELECT j.nombre             AS juego,
       COUNT(e.id)          AS entradas,
       SUM(e.precio_pagado) AS ingresos
FROM entradas e
JOIN juegos j ON j.id = e.juego_id
WHERE e.estado <> 'anulada'
GROUP BY j.nombre
ORDER BY ingresos DESC;

CREATE VIEW v_estado_entradas AS
SELECT estado, COUNT(*) AS entradas
FROM entradas
GROUP BY estado;

CREATE VIEW v_afluencia_por_hora_juego AS
SELECT j.nombre AS juego,
       EXTRACT(HOUR FROM va.validada_en AT TIME ZONE 'America/Lima')::int AS hora,
       COUNT(*) FILTER (WHERE va.resultado = 'aceptada')  AS aceptadas,
       COUNT(*) FILTER (WHERE va.resultado = 'rechazada') AS rechazadas
FROM validaciones va
JOIN juegos j ON j.id = va.juego_id
GROUP BY 1, 2
ORDER BY 2, 1;

CREATE VIEW v_ingresos_por_taquillero AS
SELECT u.nombre AS taquillero,
       COUNT(DISTINCT v.id) AS ventas,
       SUM(e.precio_pagado) AS ingresos
FROM ventas v
JOIN usuarios u ON u.id = v.taquillero_id
JOIN entradas e ON e.venta_id = v.id
WHERE e.estado <> 'anulada'
GROUP BY u.nombre
ORDER BY ingresos DESC;
