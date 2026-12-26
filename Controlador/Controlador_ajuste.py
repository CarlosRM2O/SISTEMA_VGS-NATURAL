import sqlite3

from Controlador.Controlador_entrada import (
    DatosInvalidos,
    formatear_cantidad,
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
