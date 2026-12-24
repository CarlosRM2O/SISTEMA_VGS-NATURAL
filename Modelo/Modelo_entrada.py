from Modelo.database import conector


def obtener_productos():
    """Devuelve los productos activos.

    Cada uno es una tupla: (id, sku, nombre, contenido_neto, stock_actual_mil, unidad_medida).
    """
    conexion = conector()
    try:
        return conexion.execute(
            "SELECT id, sku, nombre, contenido_neto, stock_actual_mil, unidad_medida "
            "FROM productos WHERE activo = 1 ORDER BY nombre, contenido_neto"
        ).fetchall()
    finally:
        conexion.close()


def insertar_producto(conexion, producto):
    """Inserta un producto con stock 0 y devuelve su id.

    Recibe la conexion abierta para formar parte de la transaccion de quien la llama.
    """
    cursor = conexion.execute(
        "INSERT INTO productos (sku, nombre, contenido_neto, tipo_item, unidad_medida) "
        "VALUES (?, ?, ?, ?, ?)",
        (
            producto["sku"],
            producto["nombre"],
            producto["contenido_neto"],
            producto["tipo_item"],
            producto["unidad_medida"],
        ),
    )
    return cursor.lastrowid


def insertar_entrada(conexion, producto_id, entrada):
    """Suma la cantidad al stock, guarda el movimiento y devuelve su folio."""
    fila = conexion.execute(
        "SELECT stock_actual_mil FROM productos WHERE id = ? AND activo = 1",
        (producto_id,),
    ).fetchone()
    if fila is None:
        raise ValueError("El producto no existe o esta desactivado.")

    stock_anterior = fila[0]
    stock_resultante = stock_anterior + entrada["cantidad_mil"]

    conexion.execute(
        "UPDATE productos SET stock_actual_mil = ? WHERE id = ?",
        (stock_resultante, producto_id),
    )
    # La base de datos pone sola el folio y la fecha_hora.
    cursor = conexion.execute(
        "INSERT INTO movimientos (tipo_movimiento, producto_id, cantidad_mil, "
        "costo_unitario_cent, stock_anterior_mil, stock_resultante_mil, "
        "lote, fecha_caducidad, motivo_notas) "
        "VALUES ('ENTRADA', ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            producto_id,
            entrada["cantidad_mil"],
            entrada["costo_unitario_cent"],
            stock_anterior,
            stock_resultante,
            # get() devuelve None si falta el dato, porque estos tres son opcionales.
            entrada.get("lote"),
            entrada.get("fecha_caducidad"),
            entrada.get("motivo_notas"),
        ),
    )
    return cursor.lastrowid


def registrar_entrada(entrada, producto_id=None, producto_nuevo=None):
    """Registra una entrada completa y devuelve su folio.

    Se usa producto_id para un producto existente, o producto_nuevo para crearlo.
    Si algo falla no se guarda nada: ni el producto, ni el stock, ni el movimiento.
    """
    if (producto_id is None) == (producto_nuevo is None):
        raise ValueError("Indica un producto existente o uno nuevo, no ambos.")

    conexion = conector()
    try:
        conexion.execute("BEGIN IMMEDIATE")
        if producto_nuevo is not None:
            producto_id = insertar_producto(conexion, producto_nuevo)
        folio = insertar_entrada(conexion, producto_id, entrada)
        conexion.commit()
        return folio
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
