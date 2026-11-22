-- =====================================================================
-- Datos de DEMOSTRACIÓN: ventas, entradas y validaciones de los últimos 7 días
-- Cada entrada es de UN juego y se valida en ese juego. Solo para revisar el dashboard.
-- SQL puro (sin bloques de código), para que funcione en cualquier cliente.
-- =====================================================================

BEGIN;

-- 1. Ventas: a cualquier hora del día (el parque opera 24 h; hora de Lima), unas 15 por día, sin fechas futuras
INSERT INTO ventas (taquillero_id, metodo_pago, total, creada_en)
SELECT (t.ids)[1 + floor(random() * cardinality(t.ids))::int],
       CASE WHEN random() < 0.75 THEN 'efectivo' ELSE 'tarjeta' END,
       0,
       s.ts
FROM (
    SELECT ((((now() AT TIME ZONE 'America/Lima')::date - dd.d) + TIME '00:00'
             + random() * INTERVAL '23 hours 59 minutes') AT TIME ZONE 'America/Lima') AS ts
    FROM generate_series(0, 6) AS dd(d),
         generate_series(1, 22) AS ii(i)
    WHERE random() < 0.7
    OFFSET 0
) s
CROSS JOIN (
    SELECT array_agg(id) AS ids
    FROM usuarios
    WHERE rol_id = (SELECT id FROM roles WHERE nombre = 'taquillero')
) t
WHERE s.ts <= now();

-- 2. Entradas: de 1 a 4 por venta; cada una para un juego al azar, con la tarifa de ESE juego según la edad
INSERT INTO entradas (venta_id, tarifa_id, juego_id, edad_visitante, precio_pagado, valido_hasta, creada_en)
SELECT x.venta_id,
       t.id,
       t.juego_id,
       x.edad,
       t.precio,
       x.creada_en + INTERVAL '5 hours',          -- regla: la entrada vence 5 horas después de la compra
       x.creada_en
FROM (
    SELECT v.id AS venta_id,
           v.creada_en,
           (a.edades)[1 + floor(random() * cardinality(a.edades))::int] AS edad,
           (g.ids)[1 + floor(random() * cardinality(g.ids))::int]       AS juego_id
    FROM ventas v
    CROSS JOIN generate_series(1, 4) AS gs(k)
    CROSS JOIN (SELECT ARRAY[1,2,4,5,6,7,8,9,10,11,12,14,16,20,25,28,30,33,35,38,
                             40,45,50,55,62,68] AS edades) a
    CROSS JOIN (SELECT array_agg(id) AS ids FROM juegos WHERE activo) g
    WHERE gs.k = 1 OR random() < 0.4
    OFFSET 0
) x
JOIN tarifas t ON t.activa AND t.juego_id = x.juego_id AND x.edad BETWEEN t.edad_min AND t.edad_max;

-- 3. El total de cada venta es la suma de sus entradas
UPDATE ventas v
SET total = s.suma
FROM (
    SELECT venta_id, SUM(precio_pagado) AS suma
    FROM entradas
    GROUP BY venta_id
) s
WHERE s.venta_id = v.id;

-- 4. Cerca del 80% de las entradas ya se usó: se valida en SU juego
WITH elegidas AS (
    SELECT e.id,
           e.juego_id,
           LEAST(e.creada_en + (5 + random() * 110) * INTERVAL '1 minute', e.valido_hasta, now()) AS t_uso
    FROM entradas e
    WHERE e.creada_en + INTERVAL '5 minutes' < now()
      AND random() < 0.8
),
usadas AS (
    UPDATE entradas e
    SET estado = 'usada', usada_en = x.t_uso
    FROM elegidas x
    WHERE e.id = x.id
    RETURNING e.id AS entrada_id, e.juego_id, x.t_uso
)
INSERT INTO validaciones (entrada_id, juego_id, operador_id, resultado, validada_en)
SELECT u.entrada_id, u.juego_id, o.id, 'aceptada', u.t_uso
FROM usadas u
JOIN usuarios o ON o.juego_asignado_id = u.juego_id;

-- 5. Algunos visitantes intentan reutilizar la entrada (rechazo "ya usada")
INSERT INTO validaciones (entrada_id, juego_id, operador_id, resultado, motivo, validada_en)
SELECT v.entrada_id, v.juego_id, v.operador_id, 'rechazada', 'ya usada',
       LEAST(v.validada_en + INTERVAL '3 minutes', now())
FROM validaciones v
WHERE v.resultado = 'aceptada'
  AND random() < 0.12;

-- 6. Algunos intentan entrar a OTRO juego con su entrada (rechazo "juego no incluido")
INSERT INTO validaciones (entrada_id, juego_id, operador_id, resultado, motivo, validada_en)
SELECT v.entrada_id, o.juego_asignado_id, o.id, 'rechazada', 'juego no incluido',
       LEAST(v.validada_en + INTERVAL '2 minutes', now())
FROM (
    SELECT va.entrada_id, va.juego_id, va.validada_en
    FROM validaciones va
    WHERE va.resultado = 'aceptada'
    ORDER BY random()
    LIMIT 6
) v
JOIN LATERAL (
    SELECT u.id, u.juego_asignado_id
    FROM usuarios u
    WHERE u.juego_asignado_id IS NOT NULL AND u.juego_asignado_id <> v.juego_id
    ORDER BY random()
    LIMIT 1
) o ON TRUE;

-- 7. Dos entradas anuladas por el supervisor
UPDATE entradas
SET estado = 'anulada'
WHERE id IN (SELECT id FROM entradas WHERE estado = 'activa' ORDER BY random() LIMIT 2);

-- 8. Cinco escaneos de QR falsificados
INSERT INTO validaciones (entrada_id, juego_id, operador_id, resultado, motivo, validada_en)
SELECT NULL::uuid, u.juego_asignado_id, u.id, 'rechazada', 'firma inválida',
       now() - random() * INTERVAL '3 days'
FROM usuarios u
WHERE u.juego_asignado_id IS NOT NULL
ORDER BY random()
LIMIT 5;

COMMIT;
