import sqlite3

from Controlador.Controlador_entrada import (
    DatosInvalidos,
    formatear_cantidad,
    formatear_fecha,
    leer_fecha,
)
from Modelo import Modelo_historial

OPCION_TODOS = "Todos"
SIN_DISTRIBUIDOR = "—"

# Texto visible en el filtro -> valor almacenado en la base de datos.
TIPOS_MOVIMIENTO = {
    OPCION_TODOS: None,
    "Entrada": "ENTRADA",
    "Salida": "SALIDA",
    "Ajuste positivo": "AJUSTE_POSITIVO",
    "Ajuste negativo": "AJUSTE_NEGATIVO",
}

# Valor en la base de datos -> etiqueta compacta para la tabla del kardex.
ETIQUETAS_TIPO = {
    "ENTRADA": "Entrada",
    "SALIDA": "Salida",
    "AJUSTE_POSITIVO": "Ajuste +",
    "AJUSTE_NEGATIVO": "Ajuste -",
}

TIPOS_POSITIVOS = frozenset(("ENTRADA", "AJUSTE_POSITIVO"))


def listar_productos_filtro():
    """Devuelve {texto para mostrar: id} incluyendo 'Todos' y productos inactivos."""
    opciones = {OPCION_TODOS: None}
    for prod in Modelo_historial.obtener_productos_filtro():
        sufijo = "" if prod["activo"] else " (inactivo)"
        etiqueta = f"{prod['sku']} - {prod['nombre']} {prod['contenido_neto']}{sufijo}"
        opciones[etiqueta] = prod["id"]
    return opciones


def listar_distribuidores_filtro():
    """Devuelve {texto para mostrar: id} incluyendo 'Todos' y distribuidores inactivos."""
    opciones = {OPCION_TODOS: None}
    for dist in Modelo_historial.obtener_distribuidores_filtro():
        sufijo = "" if dist["activo"] else " (inactivo)"
        opciones[f"{dist['nombre']}{sufijo}"] = dist["id"]
    return opciones


def formatear_cantidad_movimiento(movimiento):
    """Devuelve la cantidad con signo (+ para entradas/ajustes positivos, - para salidas/negativos)."""
    signo = "+" if movimiento["tipo_movimiento"] in TIPOS_POSITIVOS else "-"
    return f"{signo}{formatear_cantidad(movimiento['cantidad_mil'])} {movimiento['unidad_medida']}"


def consultar_historial(
    fecha_desde="",
    fecha_hasta="",
    tipo_movimiento=None,
    producto_id=None,
    distribuidor_id=None,
):
    """Valida los filtros y devuelve las filas formateadas del Kardex unificado."""
    try:
        desde = leer_fecha({"desde": fecha_desde}, "desde", "Fecha desde")
        hasta = leer_fecha({"hasta": fecha_hasta}, "hasta", "Fecha hasta")
        if desde and hasta and desde > hasta:
            raise DatosInvalidos(
                "La fecha 'Desde' no puede ser mayor que la fecha 'Hasta'."
            )
        if tipo_movimiento is not None and tipo_movimiento not in ETIQUETAS_TIPO:
            raise DatosInvalidos("El tipo de movimiento seleccionado no es valido.")

        movimientos = Modelo_historial.obtener_movimientos(
            fecha_desde=desde,
            fecha_hasta=hasta,
            tipo_movimiento=tipo_movimiento,
            producto_id=producto_id,
            distribuidor_id=distribuidor_id,
        )
    except DatosInvalidos as error:
        return {
            "exito": False,
            "mensaje": str(error),
            "filas": [],
            "tipos_por_folio": {},
            "total": 0,
        }
    except (sqlite3.Error, OSError, ValueError) as error:
        return {
            "exito": False,
            "mensaje": f"No se pudo consultar el historial: {error}",
            "filas": [],
            "tipos_por_folio": {},
            "total": 0,
        }

    filas = []
    tipos_por_folio = {}
    for mov in movimientos:
        unidad = mov["unidad_medida"]
        tipos_por_folio[mov["folio"]] = mov["tipo_movimiento"]
        filas.append(
            (
                mov["folio"],
                formatear_fecha(
                    mov["fecha_hora"], "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M"
                ),
                ETIQUETAS_TIPO[mov["tipo_movimiento"]],
                f"{mov['nombre']} {mov['contenido_neto']}",
                formatear_cantidad_movimiento(mov),
                f"{formatear_cantidad(mov['stock_anterior_mil'])} {unidad}",
                f"{formatear_cantidad(mov['stock_resultante_mil'])} {unidad}",
                mov["distribuidor"] or SIN_DISTRIBUIDOR,
                mov["motivo_notas"] or "",
            )
        )

    return {
        "exito": True,
        "mensaje": f"{len(filas)} movimiento(s) encontrado(s).",
        "filas": filas,
        "tipos_por_folio": tipos_por_folio,
        "total": len(filas),
    }
