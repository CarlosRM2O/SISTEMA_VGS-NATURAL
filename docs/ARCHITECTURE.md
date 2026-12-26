# ARCHITECTURE — Sistema Local de Control de Inventario (MVP)

**Versión:** 1.0  
**Fecha:** 2026-12-23  
**Documentos relacionados:** [`PRD.md`](PRD.md) (qué hace el sistema) y [`STATE.md`](STATE.md) (avance)

Este documento define cómo se construye el sistema: tecnologías, capas, base de datos y empaquetado.

---

## 1. Decisiones principales

| Tema | Decisión | Motivo |
| :--- | :--- | :--- |
| Lenguaje | Python 3 | Es el que ya usa el proyecto. |
| Arquitectura | MVC: `Modelo`, `Vista`, `Controlador` | Es la estructura actual. |
| Interfaz | Tkinter | Viene con el instalador de Python para Windows. |
| Base de datos | SQLite, en lugar de MySQL | Es un archivo local y no requiere instalar un servidor. |
| Empaquetado | PyInstaller | Incluye Python y las librerías en la aplicación. |
| Hash de PIN | Argon2 (`argon2-cffi`) | Hash seguro y sin guardar el PIN en texto plano. |
| Salidas | Solo por venta | Acordado por Carlos y Leonardo el 2026-12-23. |
| PDF del corte | Por definir en su módulo | La entrada de productos no lo necesita. |

### Por qué SQLite

El instalador no debe tener dependencias. Con MySQL, la computadora de la fábrica necesitaría además XAMPP o MariaDB instalado y encendido.

| | SQLite | MySQL con XAMPP |
| :--- | :--- | :--- |
| Instalación en la fábrica | Solo la aplicación | La aplicación y un servidor |
| Módulo de Python | `sqlite3`, incluido en Python | `mysql-connector-python`, se instala aparte |
| Respaldo | Un solo archivo | Exportación con `mysqldump` |
| Transacciones | Sí | Sí |
| Varias computadoras en red | No es adecuado | Sí |

El PRD deja la red local para la Fase 2. Si llega ese momento, el cambio de motor se concentra en la carpeta `Modelo`.

Carlos confirmó el cambio el 2026-12-23.

---

## 2. Capas

```text
Usuario
   |
 Vista  ------>  Controlador  ------>  Modelo  ------>  inventario.db
(Tkinter)       (reglas)              (SQL)            (SQLite)
```

| Capa | Hace | No hace |
| :--- | :--- | :--- |
| `Vista` | Ventanas, formularios, botones y mensajes | SQL ni reglas de negocio |
| `Controlador` | Valida datos, convierte unidades y coordina Vista y Modelo | SQL ni ventanas |
| `Modelo` | Consultas, transacciones y conexión | Mostrar mensajes al usuario |

Equivalencia con los nombres del PRD: Interfaz es `Vista`, Servicios es `Controlador` y Repositorio es `Modelo`.

### Archivos

| Archivo | Estado | Contenido |
| :--- | :--- | :--- |
| `main.py` | Existe | Punto de entrada; crea las tablas y abre la aplicación con PIN |
| `requirements.txt` | Existe | Dependencias de Python (`argon2-cffi`) |
| `Modelo/database.py` | Existe | `conector()` y `crear_tablas()` |
| `Modelo/esquema.sql` | Existe | Las tablas de la sección 3 |
| `Modelo/Modelo_entrada.py` | Existe | SQL y transacción de las entradas |
| `Modelo/Modelo_salida.py` | Existe | SQL y transacción de las salidas, con el costo promedio |
| `Modelo/Modelo_pin.py` | Existe | Lectura y guardado del hash de PIN en `configuracion` |
| `pruebas/` | Existe | Pruebas de cada capa, con una base temporal |
| `Controlador/Controlador_entrada.py` | Existe | Validaciones de las entradas |
| `Controlador/Controlador_salida.py` | Existe | Validaciones de las salidas |
| `Controlador/Controlador_pin.py` | Existe | Validaciones y verificación Argon2 del PIN |
| `Vista/Vista_entrada.py` | Existe | Formulario, comprobante e historial |
| `Vista/Vista_salida.py` | Existe | Formulario de ventas, comprobante e historial |
| `Vista/Vista_pin.py` | Existe | Pantallas de PIN inicial, desbloqueo y cambio de PIN |
| `Vista/Vista_principal.py` | Existe | Ventana principal con menú lateral y botón de bloqueo |

Cada módulo nuevo sigue el mismo patrón: `Modelo_x.py`, `Controlador_x.py` y `Vista_x.py`.

---

## 3. Base de datos

### Reglas de almacenamiento

- **Dinero en centavos y cantidades en milésimas, como enteros.** SQLite no tiene un tipo decimal exacto. $150.50 se guarda como `15050` y 10.5 kg como `10500`. Los sufijos `_cent` y `_mil` lo indican. El Controlador hace la conversión.
- **Fecha y hora automáticas.** Las pone la base con la hora local de la computadora.
- **Claves foráneas activas.** SQLite las trae apagadas; `conector()` ejecuta `PRAGMA foreign_keys = ON` en cada conexión.
- **Unidad del stock.** `contenido_neto` guarda el texto completo, por ejemplo `1 kg`. `unidad_medida` es la unidad en que se cuenta el stock, y la elige el Controlador: `pza`, o la unidad del contenido si es materia prima. No se usa `caja`, porque el sistema tendría que saber cuántas unidades caben en cada una.
- **Duplicados con acentos.** La base no distingue mayúsculas de minúsculas, excepto en letras acentuadas: `Proteína` y `PROTEÍNA` serían distintos. El Controlador los compara sin acentos antes de guardar.

### Tablas

| Tabla | Contenido |
| :--- | :--- |
| `productos` | Catálogo y stock actual |
| `movimientos` | Entradas, salidas y ajustes (kardex) |
| `proveedores` | De quién llega la mercancía |
| `distribuidores` | A quién se vende |
| `cortes` | Cortes diarios |
| `configuracion` | Hash del PIN |

El esquema vigente es [`Modelo/esquema.sql`](../Modelo/esquema.sql). Esta es su versión 1.0:

```sql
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
```

El folio, el contenido neto y el costo por unidad cubren lo que pidió Carlos. SKU, tipo de ítem, unidad, lote, caducidad y corte cubren el PRD.

---

## 4. Flujo de una entrada

1. La Vista recoge los datos y se los pasa al Controlador.
2. El Controlador valida: campos completos, cantidad mayor que cero, costo sin negativos y producto no duplicado.
3. El Modelo abre una transacción con `BEGIN IMMEDIATE`.
4. Dentro de ella guarda el producto si es nuevo, lee el stock, actualiza el stock e inserta el movimiento.
5. Si todo sale bien hace `commit()`. Si algo falla hace `rollback()` y nada cambia.
6. El Controlador recibe el folio y la Vista muestra el comprobante.

Las salidas y los ajustes seguirán el mismo flujo.

### Reglas que siempre se cumplen

- El stock solo cambia junto con un movimiento, en la misma transacción.
- Cada salida guarda el costo promedio del stock que había en ese momento. Los ajustes también lo guardan, así que no lo alteran; si el stock está en cero, usan el último costo conocido.
- Cada entrada y cada salida guarda en `responsable` el nombre de quien la registró. Es obligatorio en la ventana; en los movimientos anteriores a este campo queda vacío.
- Un movimiento guardado no se edita ni se borra. Los errores se corrigen con un ajuste y su motivo.
- Una salida es siempre una venta. Se rechaza si supera el stock disponible.
- Todo valor llega al SQL como parámetro (`?`), nunca unido al texto de la consulta.

---

## 5. Instalación en Windows

- PyInstaller genera la aplicación con Python incluido. La computadora de la fábrica no necesita Python ni XAMPP.
- La aplicación se genera en Windows, porque PyInstaller no crea ejecutables para otro sistema operativo.
- La base se guarda fuera de la carpeta del programa, en `%LOCALAPPDATA%\VGS-NATURAL\inventario.db`. Así, reinstalar la aplicación no borra los datos.
- En cada arranque la aplicación ejecuta `esquema.sql`, que crea las tablas que falten y no toca las existentes. Después, `agregar_columnas_nuevas()` agrega las columnas que falten a una base creada con una versión anterior, sin borrar datos.
- PyInstaller debe incluir `Modelo/esquema.sql`, porque no agrega solo los archivos que no son de Python.
- Los respaldos usan la función `backup()` de `sqlite3`, que copia la base de forma segura aunque esté abierta.

---

## 6. Pendientes

- [x] Leonardo: revisar el esquema (BLOCKER-02 de `STATE.md`).
- [x] Actualizar en `PRD.md` el tipo `SALIDA`, que todavía permite consumo interno.
- [ ] Elegir la librería de PDF al llegar al corte diario.
- [x] Elegir bcrypt o Argon2 al llegar al PIN (se eligió Argon2 con `argon2-cffi`).
- [ ] Probar la aplicación empaquetada en una computadora con Windows sin Python.
