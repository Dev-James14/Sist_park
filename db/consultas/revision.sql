-- =====================================================================
-- Consultas para REVISAR la base de datos (ejecutar a mano, no se cargan solas)
-- docker compose exec db psql -U parque -d parque
-- =====================================================================

-- 1. ¿Cuántos registros hay en cada tabla?
SELECT 'roles' AS tabla, COUNT(*) FROM roles
UNION ALL SELECT 'usuarios', COUNT(*) FROM usuarios
UNION ALL SELECT 'tarifas', COUNT(*) FROM tarifas
UNION ALL SELECT 'juegos', COUNT(*) FROM juegos
UNION ALL SELECT 'ventas', COUNT(*) FROM ventas
UNION ALL SELECT 'entradas', COUNT(*) FROM entradas
UNION ALL SELECT 'validaciones', COUNT(*) FROM validaciones;

-- 2. Usuarios con su rol, puesto y juego asignado
SELECT u.nombre, u.email, r.nombre AS rol, u.puesto, j.nombre AS juego
FROM usuarios u
JOIN roles r ON r.id = u.rol_id
LEFT JOIN juegos j ON j.id = u.juego_asignado_id
ORDER BY r.id, u.id;

-- 3. Tarifas de cada juego (ejemplo: precio para 8 años en cada juego)
SELECT j.nombre AS juego, t.categoria, t.precio
FROM tarifas t JOIN juegos j ON j.id = t.juego_id
WHERE t.activa AND 8 BETWEEN t.edad_min AND t.edad_max
ORDER BY j.nombre;

-- 4. Dashboard (vistas)
SELECT * FROM v_ventas_diarias;
SELECT * FROM v_entradas_por_categoria;
SELECT * FROM v_ventas_por_juego;
SELECT * FROM v_estado_entradas;
SELECT * FROM v_ingresos_por_taquillero;
SELECT * FROM v_afluencia_por_hora_juego;

-- 5. Comprobación: el total de cada venta coincide con la suma de sus entradas (debe devolver 0 filas)
SELECT v.id, v.total, SUM(e.precio_pagado) AS suma_entradas
FROM ventas v JOIN entradas e ON e.venta_id = v.id
GROUP BY v.id, v.total
HAVING v.total <> SUM(e.precio_pagado);

-- 5b. Cada entrada debe tener una tarifa de SU juego (debe devolver 0 filas)
SELECT e.id FROM entradas e JOIN tarifas t ON t.id = e.tarifa_id WHERE t.juego_id <> e.juego_id;

-- 6. Validación de uso único (simula dos escaneos de la misma entrada)
--    Paso A: elige una entrada activa y copia su id
SELECT id FROM entradas WHERE estado = 'activa' AND valido_hasta >= now() LIMIT 1;
--    Paso B: primer escaneo (devuelve 1 fila = ACEPTADA). Reemplaza <ID>.
-- UPDATE entradas SET estado = 'usada', usada_en = now()
-- WHERE id = '<ID>' AND estado = 'activa' AND valido_hasta >= now() RETURNING id;
--    Paso C: segundo escaneo con la misma consulta (devuelve 0 filas = RECHAZADA, ya usada)

-- 7. Restricciones: estas sentencias DEBEN FALLAR
-- INSERT INTO tarifas (juego_id, categoria, edad_min, edad_max, precio) VALUES (1, 'prueba', 10, 20, 5);   -- rango cruzado en el juego 1
-- INSERT INTO ventas (taquillero_id, metodo_pago, total) VALUES (3, 'cheque', 10);           -- método de pago inválido
-- UPDATE entradas SET estado = 'usada' WHERE estado = 'activa';                               -- 'usada' sin fecha de uso
