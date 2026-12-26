import sqlite3

from Controlador.Controlador_entrada import (
    SIN_RESPONSABLE,
    DatosInvalidos,
    calcular_total,
    formatear_cantidad,
    formatear_dinero,
    formatear_fecha,
    leer_cantidad,
    leer_opcional,
    leer_texto,
    listar_productos,
)
from Modelo import Modelo_entrada, Modelo_salida


SIN_DISTRIBUIDOR = "Sin distribuidor"


def listar_productos_vendibles():
    """Devuelve {texto para mostrar: id} solo con los productos que tienen stock."""
    return listar_productos(solo_con_stock=True)


def listar_distribuidores():
    """Devuelve los distribuidores activos como tuplas (id, nombre)."""
    return Modelo_salida.obtener_distribuidores()


def validar_salida(formulario, unidad_medida):
    """Revisa los datos de la venta y los devuelve listos para el modelo."""
    return {
        "cantidad_mil": leer_cantidad(formulario, "Cantidad de salida", unidad_medida),
        # El distribuidor es opcional: None significa que no se eligio ninguno.
        "distribuidor_id": formulario.get("distribuidor_id"),
        "motivo_notas": leer_opcional(formulario, "motivo_notas"),
        "responsable": leer_texto(formulario, "responsable", "Quien registra la salida"),
    }


def procesar_salida(formulario):
    """Valida el formulario y registra la venta. Es la funcion que llama la vista.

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

        salida = validar_salida(formulario, unidad_medida)
        folio = Modelo_salida.registrar_salida(producto_id, salida)
    except DatosInvalidos as error:
        return {"exito": False, "mensaje": str(error), "folio": None}
    except Modelo_salida.StockInsuficiente as error:
        disponible = formatear_cantidad(error.disponible_mil)
        return {
            "exito": False,
            "mensaje": f"Stock insuficiente: solo hay {disponible} {unidad_medida}.",
            "folio": None,
        }
    except sqlite3.IntegrityError:
        return {
            "exito": False,
            "mensaje": "La base de datos rechazo la salida. Revisa el distribuidor seleccionado.",
            "folio": None,
        }
    except (sqlite3.Error, OSError, ValueError) as error:
        return {"exito": False, "mensaje": f"No se pudo guardar la salida: {error}", "folio": None}

    return {"exito": True, "mensaje": f"Salida registrada con el folio {folio}.", "folio": folio}


def listar_salidas():
    """Devuelve las filas del historial listas para mostrar. El folio va primero."""
    return [
        (
            salida["folio"],
            formatear_fecha(salida["fecha_hora"], "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M"),
            f"{salida['nombre']} {salida['contenido_neto']}",
            salida["distribuidor"] or SIN_DISTRIBUIDOR,
            f"{formatear_cantidad(salida['cantidad_mil'])} {salida['unidad_medida']}",
            formatear_dinero(salida["costo_unitario_cent"]),
            formatear_dinero(calcular_total(salida)),
            salida["responsable"] or SIN_RESPONSABLE,
        )
        for salida in Modelo_salida.obtener_salidas()
    ]


def preparar_comprobante_salida(folio):
    """Devuelve el comprobante como una lista de pares (etiqueta, valor)."""
    salida = Modelo_salida.obtener_salida(folio)
    if salida is None:
        raise ValueError(f"No existe una salida con el folio {folio}.")

    unidad = salida["unidad_medida"]
    lineas = [
        ("Folio", str(salida["folio"])),
        ("Fecha y hora", formatear_fecha(salida["fecha_hora"], "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M:%S")),
        ("Registrado por", salida["responsable"] or SIN_RESPONSABLE),
        ("Distribuidor", salida["distribuidor"] or SIN_DISTRIBUIDOR),
        ("SKU", salida["sku"]),
        ("Producto", salida["nombre"]),
        ("Contenido neto", salida["contenido_neto"]),
        ("Cantidad de salida", f"{formatear_cantidad(salida['cantidad_mil'])} {unidad}"),
        ("Costo promedio por unidad", formatear_dinero(salida["costo_unitario_cent"])),
        ("Costo total", formatear_dinero(calcular_total(salida))),
        ("Stock anterior", f"{formatear_cantidad(salida['stock_anterior_mil'])} {unidad}"),
        ("Stock actualizado", f"{formatear_cantidad(salida['stock_resultante_mil'])} {unidad}"),
    ]
    if salida["motivo_notas"]:
        lineas.append(("Notas", salida["motivo_notas"]))
    return lineas
