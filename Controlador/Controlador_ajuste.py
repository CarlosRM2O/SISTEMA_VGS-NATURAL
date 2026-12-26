import sqlite3

from Controlador.Controlador_entrada import (
    DatosInvalidos,
    calcular_total,
    formatear_cantidad,
    formatear_dinero,
    formatear_fecha,
    leer_cantidad,
    leer_texto,
)
from Modelo import Modelo_ajuste, Modelo_entrada
from Modelo.Modelo_salida import StockInsuficiente

# Texto que vera el usuario: valor que se guarda en la base de datos.
TIPOS_AJUSTE = {
    "Sumar al stock": "AJUSTE_POSITIVO",
    "Restar del stock": "AJUSTE_NEGATIVO",
}


def validar_ajuste(formulario, unidad_medida):
    """Revisa los datos del ajuste y los devuelve listos para el modelo."""
    if formulario.get("tipo_movimiento") not in TIPOS_AJUSTE.values():
        raise DatosInvalidos("Selecciona si el ajuste suma o resta stock.")
    return {
        "tipo_movimiento": formulario["tipo_movimiento"],
        "cantidad_mil": leer_cantidad(formulario, "Cantidad del ajuste", unidad_medida),
        "motivo_notas": leer_texto(formulario, "motivo_notas", "Motivo del ajuste"),
    }


def procesar_ajuste(formulario):
    """Valida el formulario y registra el ajuste. Es la funcion que llama la vista.

    Devuelve un diccionario con "exito", "mensaje" y "folio" (None si hubo error).
    """
    # Se define antes del try porque el mensaje de stock insuficiente la usa.
    unidad_medida = ""
    try:
        producto_id = formulario.get("producto_id")
        if producto_id is None:
            raise DatosInvalidos("Selecciona un producto de la lista.")

        unidades = {producto[0]: producto[5] for producto in Modelo_entrada.obtener_productos()}
        if producto_id not in unidades:
            raise DatosInvalidos("El producto seleccionado ya no esta disponible.")
        unidad_medida = unidades[producto_id]

        ajuste = validar_ajuste(formulario, unidad_medida)
        folio = Modelo_ajuste.registrar_ajuste(producto_id, ajuste)
    except DatosInvalidos as error:
        return {"exito": False, "mensaje": str(error), "folio": None}
    except StockInsuficiente as error:
        disponible = formatear_cantidad(error.disponible_mil)
        return {
            "exito": False,
            "mensaje": f"No se puede restar esa cantidad: solo hay {disponible} {unidad_medida}.",
            "folio": None,
        }
    except (sqlite3.Error, OSError, ValueError) as error:
        return {"exito": False, "mensaje": f"No se pudo guardar el ajuste: {error}", "folio": None}

    return {"exito": True, "mensaje": f"Ajuste registrado con el folio {folio}.", "folio": folio}


def formatear_cambio(ajuste):
    """Devuelve la cantidad con su signo: "+5 pza" si sumo o "-2 pza" si resto."""
    signo = "+" if ajuste["tipo_movimiento"] == "AJUSTE_POSITIVO" else "-"
    return f"{signo}{formatear_cantidad(ajuste['cantidad_mil'])} {ajuste['unidad_medida']}"


def listar_ajustes():
    """Devuelve las filas del historial listas para mostrar. El folio va primero."""
    return [
        (
            ajuste["folio"],
            formatear_fecha(ajuste["fecha_hora"], "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M"),
            f"{ajuste['nombre']} {ajuste['contenido_neto']}",
            formatear_cambio(ajuste),
            f"{formatear_cantidad(ajuste['stock_resultante_mil'])} {ajuste['unidad_medida']}",
            ajuste["motivo_notas"],
        )
        for ajuste in Modelo_ajuste.obtener_ajustes()
    ]


def preparar_comprobante_ajuste(folio):
    """Devuelve el comprobante como una lista de pares (etiqueta, valor)."""
    ajuste = Modelo_ajuste.obtener_ajuste(folio)
    if ajuste is None:
        raise ValueError(f"No existe un ajuste con el folio {folio}.")

    unidad = ajuste["unidad_medida"]
    return [
        ("Folio", str(ajuste["folio"])),
        ("Fecha y hora", formatear_fecha(ajuste["fecha_hora"], "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M:%S")),
        ("SKU", ajuste["sku"]),
        ("Producto", ajuste["nombre"]),
        ("Contenido neto", ajuste["contenido_neto"]),
        ("Cantidad del ajuste", formatear_cambio(ajuste)),
        ("Motivo", ajuste["motivo_notas"]),
        ("Costo por unidad", formatear_dinero(ajuste["costo_unitario_cent"])),
        ("Valor del ajuste", formatear_dinero(calcular_total(ajuste))),
        ("Stock anterior", f"{formatear_cantidad(ajuste['stock_anterior_mil'])} {unidad}"),
        ("Stock actualizado", f"{formatear_cantidad(ajuste['stock_resultante_mil'])} {unidad}"),
    ]
