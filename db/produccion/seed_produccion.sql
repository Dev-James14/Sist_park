-- =====================================================================
-- Datos iniciales de PRODUCCIÓN (Neon). SIN usuarios de prueba.
-- Crea: roles, los 6 juegos con tarifas de ejemplo (editables desde el sistema) y UN administrador.
-- Los demás usuarios (supervisor, taquilleros, operadores) los crea el administrador desde la pantalla "Usuarios".
--
-- Uso (psql). Las 3 variables son OBLIGATORIAS:
--   psql "<cadena directa de Neon>" -v ON_ERROR_STOP=1 \
--        -v admin_nombre="Nombre Apellido" -v admin_email="correo@dominio.pe" -v admin_password="UNA-CLAVE-LARGA" \
--        -f seed_produccion.sql
--
-- La contraseña debe tener al menos 10 caracteres; si no, el script se detiene con "division by zero" (es a propósito).
-- =====================================================================

BEGIN;

-- Detiene el script si la contraseña es demasiado corta (la división por cero provoca el error)
SELECT 1 / (CASE WHEN length(:'admin_password') >= 10 THEN 1 ELSE 0 END) AS contrasena_suficiente;

INSERT INTO roles (nombre) VALUES ('admin'), ('supervisor'), ('taquillero'), ('operador');

INSERT INTO juegos (nombre) VALUES
    ('Tagada'), ('Gusanito'), ('Carritos chocones'), ('Barco Pirata'), ('Carrusel'), ('Spin Out');

-- Tarifas de EJEMPLO por juego (el administrador las edita desde "Juegos y tarifas")
INSERT INTO tarifas (juego_id, categoria, edad_min, edad_max, precio)
SELECT j.id, c.categoria, c.edad_min, c.edad_max, round(b.adulto * c.factor, 2)
FROM juegos j
JOIN (VALUES ('Tagada', 8.00), ('Gusanito', 5.00), ('Carritos chocones', 6.00),
             ('Barco Pirata', 7.00), ('Carrusel', 4.00), ('Spin Out', 9.00)) AS b(nombre, adulto)
  ON b.nombre = j.nombre
CROSS JOIN (VALUES ('infante',      0,   2, 0.00),
                   ('niño',         3,  12, 0.75),
                   ('adulto',      13,  59, 1.00),
                   ('adulto mayor', 60, 120, 0.50)) AS c(categoria, edad_min, edad_max, factor);

INSERT INTO usuarios (nombre, email, password_hash, rol_id)
VALUES (:'admin_nombre', lower(:'admin_email'), crypt(:'admin_password', gen_salt('bf')),
        (SELECT id FROM roles WHERE nombre = 'admin'));

COMMIT;
