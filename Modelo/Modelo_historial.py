import sqlite3

from Modelo.database import conector

# LEFT JOIN conserva los movimientos sin distribuidor (entradas, ajustes o ventas sin distribuidor).
CONSULTA_MOVIMIENTOS = (
    "SELECT m.folio, m.tipo_movimiento, m.fecha_hora, "
    "m.producto_id, p.sku, p.nombre, p.contenido_neto, p.unidad_medida, "
    "m.cantidad_mil, m.costo_unitario_cent, "
    "m.stock_anterior_mil, m.stock_resultante_mil, "
    "m.distribuidor_id, d.nombre AS distribuidor, "
    "m.lote, m.fecha_caducidad, m.motivo_notas, m.corte_id "
    "FROM movimientos AS m "
    "JOIN productos AS p ON p.id = m.producto_id "
    "LEFT JOIN distribuidores AS d ON d.id = m.distribuidor_id "
    "WHERE 1 = 1 "
)


def obtener_movimientos(
    fecha_desde=None,
    fecha_hasta=None,
    tipo_movimiento=None,
    producto_id=None,
    distribuidor_id=None,
):
    """Devuelve movimientos del kardex aplicando filtros opcionales combinables.

    fecha_desde y fecha_hasta deben venir en formato AAAA-MM-DD (incluyentes).
    Ordena del movimiento mas reciente al mas antiguo (folio DESC).
    """
    consulta = CONSULTA_MOVIMIENTOS
    parametros = []

    if fecha_desde is not None:
        consulta += "AND date(m.fecha_hora) >= ? "
        parametros.append(fecha_desde)
    if fecha_hasta is not None:
        consulta += "AND date(m.fecha_hora) <= ? "
        parametros.append(fecha_hasta)
    if tipo_movimiento is not None:
        consulta += "AND m.tipo_movimiento = ? "
        parametros.append(tipo_movimiento)
    if producto_id is not None:
        consulta += "AND m.producto_id = ? "
        parametros.append(producto_id)
    if distribuidor_id is not None:
        consulta += "AND m.distribuidor_id = ? "
        parametros.append(distribuidor_id)

    consulta += "ORDER BY m.folio DESC"

    conexion = conector()
    conexion.row_factory = sqlite3.Row
    try:
        filas = conexion.execute(consulta, parametros).fetchall()
    finally:
        conexion.close()
    return [dict(fila) for fila in filas]


def obtener_productos_filtro():
    """Devuelve todos los productos (activos primero) para filtrar el historial."""
    conexion = conector()
    conexion.row_factory = sqlite3.Row
    try:
        filas = conexion.execute(
            "SELECT id, sku, nombre, contenido_neto, activo "
            "FROM productos "
            "ORDER BY activo DESC, nombre COLLATE NOCASE, contenido_neto COLLATE NOCASE"
        ).fetchall()
    finally:
        conexion.close()
    return [dict(fila) for fila in filas]


def obtener_distribuidores_filtro():
    """Devuelve todos los distribuidores (activos primero) para filtrar el historial."""
    conexion = conector()
    conexion.row_factory = sqlite3.Row
    try:
        filas = conexion.execute(
            "SELECT id, nombre, activo "
            "FROM distribuidores "
            "ORDER BY activo DESC, nombre COLLATE NOCASE"
        ).fetchall()
    finally:
        conexion.close()
    return [dict(fila) for fila in filas]
