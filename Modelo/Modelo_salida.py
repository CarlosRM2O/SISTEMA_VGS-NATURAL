import sqlite3

from Modelo.database import conector

# LEFT JOIN conserva las ventas sin distribuidor; en ellas su nombre es NULL.
CONSULTA_SALIDAS = (
    "SELECT m.folio, m.fecha_hora, p.sku, p.nombre, p.contenido_neto, p.unidad_medida, "
    "m.cantidad_mil, m.costo_unitario_cent, m.stock_anterior_mil, m.stock_resultante_mil, "
    "d.nombre AS distribuidor, m.motivo_notas, m.responsable "
    "FROM movimientos AS m JOIN productos AS p ON p.id = m.producto_id "
    "LEFT JOIN distribuidores AS d ON d.id = m.distribuidor_id "
    "WHERE m.tipo_movimiento = 'SALIDA' "
)


class StockInsuficiente(Exception):
    """La cantidad pedida supera el stock. Guarda cuanto hay disponible."""

    def __init__(self, disponible_mil):
        super().__init__("No hay stock suficiente.")
        self.disponible_mil = disponible_mil


def obtener_distribuidores():
    """Devuelve los distribuidores activos como tuplas (id, nombre)."""
    conexion = conector()
    try:
        return conexion.execute(
            "SELECT id, nombre FROM distribuidores WHERE activo = 1 ORDER BY nombre"
        ).fetchall()
    finally:
        conexion.close()


def calcular_costo_promedio(conexion, producto_id, stock_mil):
    """Devuelve el costo promedio por unidad, en centavos, del stock que hay ahora.

    Ejemplo: 10 frascos a $100 y 10 a $200 valen $3,000; el promedio es $150.
    """
    # Suma lo que valio cada entrada y resta lo que valio cada salida. Solo cuenta
    # desde la ultima vez que el stock llego a cero: lo anterior ya se vendio.
    valor = conexion.execute(
        "SELECT SUM(CASE WHEN stock_resultante_mil > stock_anterior_mil "
        "THEN cantidad_mil * costo_unitario_cent "
        "ELSE -cantidad_mil * costo_unitario_cent END) "
        "FROM movimientos WHERE producto_id = ? AND folio > ("
        "SELECT COALESCE(MAX(folio), 0) FROM movimientos "
        "WHERE producto_id = ? AND stock_resultante_mil = 0)",
        (producto_id, producto_id),
    ).fetchone()[0]

    # Sumar la mitad del divisor antes de dividir redondea al centavo mas cercano.
    promedio = (int(valor) + stock_mil // 2) // stock_mil
    # Los redondeos anteriores pueden dejar un residuo minimo por debajo de cero.
    return max(promedio, 0)


def registrar_salida(producto_id, salida):
    """Registra una venta completa y devuelve su folio.

    Resta el stock y guarda el movimiento juntos. Si algo falla no se guarda nada.
    """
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
        if salida["cantidad_mil"] > stock_anterior:
            raise StockInsuficiente(stock_anterior)

        stock_resultante = stock_anterior - salida["cantidad_mil"]
        costo_unitario_cent = calcular_costo_promedio(conexion, producto_id, stock_anterior)

        conexion.execute(
            "UPDATE productos SET stock_actual_mil = ? WHERE id = ?",
            (stock_resultante, producto_id),
        )
        # La base de datos pone sola el folio y la fecha_hora.
        cursor = conexion.execute(
            "INSERT INTO movimientos (tipo_movimiento, producto_id, cantidad_mil, "
            "costo_unitario_cent, stock_anterior_mil, stock_resultante_mil, "
            "distribuidor_id, motivo_notas, responsable) "
            "VALUES ('SALIDA', ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                producto_id,
                salida["cantidad_mil"],
                costo_unitario_cent,
                stock_anterior,
                stock_resultante,
                salida.get("distribuidor_id"),
                salida.get("motivo_notas"),
                salida.get("responsable"),
            ),
        )
        conexion.commit()
        return cursor.lastrowid
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def obtener_salidas():
    """Devuelve todas las salidas como diccionarios, de la mas reciente a la mas antigua."""
    conexion = conector()
    conexion.row_factory = sqlite3.Row
    try:
        filas = conexion.execute(CONSULTA_SALIDAS + "ORDER BY m.folio DESC").fetchall()
    finally:
        conexion.close()
    return [dict(fila) for fila in filas]


def obtener_salida(folio):
    """Devuelve la salida con ese folio como diccionario, o None si no existe."""
    conexion = conector()
    conexion.row_factory = sqlite3.Row
    try:
        fila = conexion.execute(CONSULTA_SALIDAS + "AND m.folio = ?", (folio,)).fetchone()
    finally:
        conexion.close()
    return dict(fila) if fila else None
