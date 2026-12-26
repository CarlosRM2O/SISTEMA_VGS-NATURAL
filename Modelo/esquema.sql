-- Tablas del sistema de inventario (SQLite).
-- IF NOT EXISTS permite ejecutar este archivo varias veces sin borrar datos.
-- _mil  = milesimas: 10.5 se guarda como 10500
-- _cent = centavos: $150.50 se guarda como 15050

CREATE TABLE IF NOT EXISTS productos (
    id                INTEGER PRIMARY KEY,
    sku               TEXT    NOT NULL COLLATE NOCASE UNIQUE,
    nombre            TEXT    NOT NULL COLLATE NOCASE,
    contenido_neto    TEXT    NOT NULL COLLATE NOCASE,
    tipo_item         TEXT    NOT NULL DEFAULT 'PRODUCTO_TERMINADO'
                      CHECK (tipo_item IN ('PRODUCTO_TERMINADO', 'MATERIA_PRIMA', 'EMPAQUE_INSUMO')),
    unidad_medida     TEXT    NOT NULL DEFAULT 'pza',
    stock_actual_mil  INTEGER NOT NULL DEFAULT 0 CHECK (stock_actual_mil >= 0),
    stock_minimo_mil  INTEGER CHECK (stock_minimo_mil >= 0),
    descripcion       TEXT,
    activo            INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    UNIQUE (nombre, contenido_neto)
) STRICT;

CREATE TABLE IF NOT EXISTS proveedores (
    id       INTEGER PRIMARY KEY,
    nombre   TEXT    NOT NULL,
    contacto TEXT,
    telefono TEXT,
    notas    TEXT,
    activo   INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
) STRICT;

CREATE TABLE IF NOT EXISTS distribuidores (
    id       INTEGER PRIMARY KEY,
    nombre   TEXT    NOT NULL,
    contacto TEXT,
    telefono TEXT,
    notas    TEXT,
    activo   INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
) STRICT;

CREATE TABLE IF NOT EXISTS cortes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha_hora TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
) STRICT;

CREATE TABLE IF NOT EXISTS configuracion (
    id       INTEGER PRIMARY KEY CHECK (id = 1),
    pin_hash TEXT    NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS movimientos (
    folio                INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo_movimiento      TEXT    NOT NULL
                         CHECK (tipo_movimiento IN ('ENTRADA', 'SALIDA', 'AJUSTE_POSITIVO', 'AJUSTE_NEGATIVO')),
    producto_id          INTEGER NOT NULL REFERENCES productos(id),
    cantidad_mil         INTEGER NOT NULL CHECK (cantidad_mil > 0),
    costo_unitario_cent  INTEGER CHECK (costo_unitario_cent >= 0),
    stock_anterior_mil   INTEGER NOT NULL,
    stock_resultante_mil INTEGER NOT NULL CHECK (stock_resultante_mil >= 0),
    fecha_hora           TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    proveedor_id         INTEGER REFERENCES proveedores(id),
    distribuidor_id      INTEGER REFERENCES distribuidores(id),
    lote                 TEXT,
    fecha_caducidad      TEXT,
    motivo_notas         TEXT,
    corte_id             INTEGER REFERENCES cortes(id),
    responsable          TEXT,
    CHECK (tipo_movimiento <> 'ENTRADA' OR costo_unitario_cent IS NOT NULL),
    CHECK (tipo_movimiento NOT LIKE 'AJUSTE%' OR length(trim(coalesce(motivo_notas, ''))) > 0)
) STRICT;
