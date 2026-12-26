#Consultas CRUD + soft delete a la BD, las pasa a controlador para la preparacion
import sqlite3

from Modelo.database import conector

CONSULTA_SALIDAS_DISTRIBUIDOR = (
    "SELECT m.folio, m.fecha_hora, p.sku, p.nombre, p.contenido_neto, p.unidad_medida, "
    "m.cantidad_mil, m.costo_unitario_cent, m.stock_anterior_mil, m.stock_resultante_mil, "
    "d.nombre AS distribuidor, m.motivo_notas "
    "FROM movimientos AS m "
    "JOIN productos AS p ON p.id = m.producto_id "
    "JOIN distribuidores AS d ON d.id = m.distribuidor_id "
    "WHERE m.tipo_movimiento = 'SALIDA' AND m.distribuidor_id = ? "
)


def obtener_distribuidores(incluir_inactivos=False):
    """Devuelve los distribuidores como diccionarios.

    Por defecto solo trae los activos. Con incluir_inactivos=True trae todos,
    mostrando primero los activos en orden alfabetico.
    """
    conexion = conector()
    conexion.row_factory = sqlite3.Row
    try:
        if incluir_inactivos:
            filas = conexion.execute(
                "SELECT id, nombre, contacto, telefono, notas, activo "
                "FROM distribuidores ORDER BY activo DESC, nombre COLLATE NOCASE"
            ).fetchall()
        else:
            filas = conexion.execute(
                "SELECT id, nombre, contacto, telefono, notas, activo "
                "FROM distribuidores WHERE activo = 1 ORDER BY nombre COLLATE NOCASE"
            ).fetchall()
    finally:
        conexion.close()
    return [dict(fila) for fila in filas]


def obtener_distribuidor(distribuidor_id):
    """Devuelve el distribuidor con ese id como diccionario, o None si no existe."""
    conexion = conector()
    conexion.row_factory = sqlite3.Row
    try:
        fila = conexion.execute(
            "SELECT id, nombre, contacto, telefono, notas, activo "
            "FROM distribuidores WHERE id = ?",
            (distribuidor_id,),
        ).fetchone()
    finally:
        conexion.close()
    return dict(fila) if fila else None


def crear_distribuidor(distribuidor):
    """Inserta un distribuidor activo y devuelve su id."""
    conexion = conector()
    try:
        cursor = conexion.execute(
            "INSERT INTO distribuidores (nombre, contacto, telefono, notas) "
            "VALUES (?, ?, ?, ?)",
            (
                distribuidor["nombre"],
                distribuidor.get("contacto"),
                distribuidor.get("telefono"),
                distribuidor.get("notas"),
            ),
        )
        conexion.commit()
        return cursor.lastrowid
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def actualizar_distribuidor(distribuidor_id, distribuidor):
    """Actualiza los datos de un distribuidor existente."""
    conexion = conector()
    try:
        cursor = conexion.execute(
            "UPDATE distribuidores "
            "SET nombre = ?, contacto = ?, telefono = ?, notas = ? "
            "WHERE id = ?",
            (
                distribuidor["nombre"],
                distribuidor.get("contacto"),
                distribuidor.get("telefono"),
                distribuidor.get("notas"),
                distribuidor_id,
            ),
        )
        if cursor.rowcount == 0:
            raise ValueError("El distribuidor no existe.")
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def cambiar_estado_distribuidor(distribuidor_id, activo):
    """Desactiva (0) o reactiva (1) un distribuidor sin borrar su historial."""
    estado = 1 if activo else 0
    conexion = conector()
    try:
        cursor = conexion.execute(
            "UPDATE distribuidores SET activo = ? WHERE id = ?",
            (estado, distribuidor_id),
        )
        if cursor.rowcount == 0:
            raise ValueError("El distribuidor no existe.")
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def obtener_salidas_por_distribuidor(distribuidor_id, fecha_desde=None, fecha_hasta=None):
    """Devuelve las salidas de un distribuidor, opcionalmente filtradas por fechas.

    fecha_desde y fecha_hasta deben venir en formato AAAA-MM-DD (incluyentes).
    """
    consulta = CONSULTA_SALIDAS_DISTRIBUIDOR
    parametros = [distribuidor_id]

    if fecha_desde is not None:
        consulta += "AND date(m.fecha_hora) >= ? "
        parametros.append(fecha_desde)
    if fecha_hasta is not None:
        consulta += "AND date(m.fecha_hora) <= ? "
        parametros.append(fecha_hasta)

    consulta += "ORDER BY m.folio DESC"

    conexion = conector()
    conexion.row_factory = sqlite3.Row
    try:
        filas = conexion.execute(consulta, parametros).fetchall()
    finally:
        conexion.close()
    return [dict(fila) for fila in filas]
