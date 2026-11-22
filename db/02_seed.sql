-- =====================================================================
-- Datos iniciales (SOLO DESARROLLO: las contraseñas son de prueba)
-- =====================================================================

BEGIN;   -- todo o nada: si algo falla, no queda el seed a medias

-- Necesario para crypt() y gen_salt(). Es idempotente.
CREATE EXTENSION IF NOT EXISTS pgcrypto;

INSERT INTO roles (nombre) VALUES ('admin'), ('supervisor'), ('taquillero'), ('operador');

-- Juegos promocionados por Pleyling Park
INSERT INTO juegos (nombre) VALUES
    ('Tagada'), ('Gusanito'), ('Carritos chocones'), ('Barco Pirata'), ('Carrusel'), ('Spin Out');

-- Tarifas de EJEMPLO por juego (el administrador las edita desde el sistema).
-- Precio del adulto de cada juego; las otras categorías salen de un factor sobre ese precio.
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

-- Usuarios de prueba (hash bcrypt generado con pgcrypto)
INSERT INTO usuarios (nombre, email, password_hash, rol_id) VALUES
    ('Administrador Pleyling', 'admin@pleylingpark.pe',      crypt('admin123',      gen_salt('bf')), (SELECT id FROM roles WHERE nombre = 'admin')),
    ('Carmen Torres',          'supervisor@pleylingpark.pe', crypt('supervisor123', gen_salt('bf')), (SELECT id FROM roles WHERE nombre = 'supervisor'));

INSERT INTO usuarios (nombre, email, password_hash, rol_id, puesto) VALUES
    ('Rosa Quispe', 'rquispe@pleylingpark.pe', crypt('taquilla123', gen_salt('bf')), (SELECT id FROM roles WHERE nombre = 'taquillero'), 'Caseta 1'),
    ('Pedro Salas', 'psalas@pleylingpark.pe',  crypt('taquilla123', gen_salt('bf')), (SELECT id FROM roles WHERE nombre = 'taquillero'), 'Caseta 2');

-- Un operador por cada juego
INSERT INTO usuarios (nombre, email, password_hash, rol_id, juego_asignado_id)
SELECT 'Operador ' || j.nombre,
       'operador' || j.id || '@pleylingpark.pe',
       crypt('operador123', gen_salt('bf')),
       (SELECT id FROM roles WHERE nombre = 'operador'),
       j.id
FROM juegos j;

COMMIT;
