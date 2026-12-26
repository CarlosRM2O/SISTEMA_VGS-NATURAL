import sqlite3

from Modelo.database import conector
from Modelo.Modelo_salida import StockInsuficiente, calcular_costo_promedio

# LIKE 'AJUSTE%' incluye los dos tipos: AJUSTE_POSITIVO y AJUSTE_NEGATIVO.
CONSULTA_AJUSTES = (
    "SELECT m.folio, m.fecha_hora, m.tipo_movimiento, p.sku, p.nombre, p.contenido_neto, "
    "p.unidad_medida, m.cantidad_mil, m.costo_unitario_cent, m.stock_anterior_mil, "
    "m.stock_resultante_mil, m.motivo_notas "
    "FROM movimientos AS m JOIN productos AS p ON p.id = m.producto_id "
    "WHERE m.tipo_movimiento LIKE 'AJUSTE%' "
)


def obtener_ultimo_costo(conexion, producto_id):
    """Devuelve el costo por unidad del movimiento mas reciente, o 0 si no hay ninguno."""
    fila = conexion.execute(
        "SELECT costo_unitario_cent FROM movimientos "
        "WHERE producto_id = ? AND costo_unitario_cent IS NOT NULL "
        "ORDER BY folio DESC LIMIT 1",
        (producto_id,),
    ).fetchone()
    return fila[0] if fila else 0


def registrar_ajuste(producto_id, ajuste):
    """Corrige el stock con un movimiento nuevo y devuelve su folio.

    ajuste["tipo_movimiento"] es 'AJUSTE_POSITIVO' (suma) o 'AJUSTE_NEGATIVO' (resta).
    Cambia el stock y guarda el movimiento juntos. Si algo falla no se guarda nada.
    """
    tipo_movimiento = ajuste["tipo_movimiento"]
    if tipo_movimiento not in ("AJUSTE_POSITIVO", "AJUSTE_NEGATIVO"):
        raise ValueError("El tipo de ajuste no es valido.")

    conexion = conector()
    try:
        # IMMEDIATE evita que otra operacion cambie el stock mientras se revisa.
        conexion.execute("BEGIN IMMEDIATE")

        fila = conexion.execute(
            "SELECT stock_actual_mil FROM productos WHERE id = ? AND activo = 1",
            (producto_id,),
        ).fetchone()
        if fila is None:
            raise ValueError("El producto no existe o esta desactivado.")

        stock_anterior = fila[0]
        if tipo_movimiento == "AJUSTE_POSITIVO":
            stock_resultante = stock_anterior + ajuste["cantidad_mil"]
        else:
            if ajuste["cantidad_mil"] > stock_anterior:
                raise StockInsuficiente(stock_anterior)
            stock_resultante = stock_anterior - ajuste["cantidad_mil"]

        # Usar el costo promedio hace que el ajuste no altere ese promedio.
        # Sin stock no hay promedio que calcular: se toma el ultimo costo conocido.
        if stock_anterior > 0:
            costo_unitario_cent = calcular_costo_promedio(conexion, producto_id, stock_anterior)
        else:
            costo_unitario_cent = obtener_ultimo_costo(conexion, producto_id)

        conexion.execute(
            "UPDATE productos SET stock_actual_mil = ? WHERE id = ?",
            (stock_resultante, producto_id),
        )
        # La base de datos pone sola el folio y la fecha_hora, y rechaza un motivo vacio.
        cursor = conexion.execute(
            "INSERT INTO movimientos (tipo_movimiento, producto_id, cantidad_mil, "
            "costo_unitario_cent, stock_anterior_mil, stock_resultante_mil, motivo_notas) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                tipo_movimiento,
                producto_id,
                ajuste["cantidad_mil"],
                costo_unitario_cent,
                stock_anterior,
                stock_resultante,
                ajuste["motivo_notas"],
            ),
        )
        conexion.commit()
        return cursor.lastrowid
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def obtener_ajustes():
    """Devuelve todos los ajustes como diccionarios, del mas reciente al mas antiguo."""
    conexion = conector()
    conexion.row_factory = sqlite3.Row
    try:
        filas = conexion.execute(CONSULTA_AJUSTES + "ORDER BY m.folio DESC").fetchall()
    finally:
        conexion.close()
    return [dict(fila) for fila in filas]


def obtener_ajuste(folio):
    """Devuelve el ajuste con ese folio como diccionario, o None si no existe."""
    conexion = conector()
    conexion.row_factory = sqlite3.Row
    try:
        fila = conexion.execute(CONSULTA_AJUSTES + "AND m.folio = ?", (folio,)).fetchone()
    finally:
        conexion.close()
    return dict(fila) if fila else None
