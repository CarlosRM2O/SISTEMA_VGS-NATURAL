import re
import sqlite3
import unicodedata
from datetime import datetime

from Modelo import Modelo_entrada

TIPOS_ITEM = ("PRODUCTO_TERMINADO", "MATERIA_PRIMA", "EMPAQUE_INSUMO")
# Unidades del contenido neto: lo que trae cada producto, por ejemplo 1 kg o 60 pza.
UNIDADES = ("pza", "frasco", "kg", "g", "L", "ml")
# De estas unidades no puede entrar una fraccion, por ejemplo 2.5 frascos.
# "caja" ya no se ofrece, pero puede estar en productos registrados antes.
UNIDADES_ENTERAS = ("pza", "frasco", "caja")
MAXIMO = 999_999_999
# Se muestra en los movimientos guardados antes de pedir este dato.
SIN_RESPONSABLE = "Sin registrar"


class DatosInvalidos(Exception):
    """Un dato del formulario no es valido. Su texto es el mensaje para el usuario."""


def leer_texto(formulario, campo, etiqueta):
    """Devuelve un texto obligatorio sin espacios sobrantes."""
    # split() y join() quitan los espacios de los extremos y los repetidos.
    texto = " ".join(formulario.get(campo, "").split())
    if not texto:
        raise DatosInvalidos(f"Falta completar: {etiqueta}.")
    return texto


def leer_opcional(formulario, campo):
    """Devuelve el texto, o None si el campo quedo vacio."""
    return " ".join(formulario.get(campo, "").split()) or None


def leer_numero(formulario, campo, etiqueta, decimales):
    """Convierte un texto a entero escalado: "150.50" con 2 decimales da 15050."""
    texto = leer_texto(formulario, campo, etiqueta)

    # Acepta un signo, digitos y, si hay punto, mas digitos: 10, 10.5, -3
    if not re.fullmatch(r"-?[0-9]+(\.[0-9]+)?", texto):
        raise DatosInvalidos(f"{etiqueta} debe ser un numero, por ejemplo 1500.50, sin comas.")

    # Se trabaja con texto y enteros para no pasar por float y perder exactitud.
    entero, _, fraccion = texto.partition(".")
    fraccion = fraccion.rstrip("0")
    if len(fraccion) > decimales:
        raise DatosInvalidos(f"{etiqueta} admite como maximo {decimales} decimales.")

    valor = int(entero + fraccion.ljust(decimales, "0"))
    if abs(valor) > MAXIMO * 10**decimales:
        raise DatosInvalidos(f"{etiqueta} es demasiado grande.")
    return valor


def leer_cantidad(formulario, etiqueta, unidad_medida):
    """Devuelve la cantidad en milesimas. Debe ser mayor que cero y acorde a la unidad."""
    cantidad_mil = leer_numero(formulario, "cantidad", etiqueta, 3)
    if cantidad_mil <= 0:
        raise DatosInvalidos(f"{etiqueta} debe ser mayor que cero.")
    if unidad_medida in UNIDADES_ENTERAS and cantidad_mil % 1000 != 0:
        raise DatosInvalidos(f"{etiqueta} debe ser un numero entero de {unidad_medida}.")
    return cantidad_mil


def leer_fecha(formulario, campo, etiqueta):
    """Convierte DD/MM/AAAA a AAAA-MM-DD, o devuelve None si esta vacia."""
    texto = leer_opcional(formulario, campo)
    if texto is None:
        return None
    try:
        return datetime.strptime(texto, "%d/%m/%Y").strftime("%Y-%m-%d")
    except ValueError:
        raise DatosInvalidos(f"{etiqueta} debe ser una fecha DD/MM/AAAA.") from None


def normalizar(texto):
    """Quita acentos y mayusculas para comparar: "PROTEÍNA" y "proteina" quedan iguales."""
    # NFD separa cada letra de su acento; luego se descartan los acentos ("Mn").
    separado = unicodedata.normalize("NFD", texto)
    sin_acentos = "".join(letra for letra in separado if unicodedata.category(letra) != "Mn")
    return sin_acentos.casefold()


def elegir_unidad_de_stock(tipo_item, unidad_contenido):
    """Decide en que unidad se cuenta el stock, para no preguntarselo al usuario.

    La materia prima se cuenta en la unidad de su contenido: 2.5 kg de cacao.
    Lo demas se cuenta por piezas: 10 pza de Proteina 1 kg.
    """
    return unidad_contenido if tipo_item == "MATERIA_PRIMA" else "pza"


def leer_contenido_neto(formulario):
    """Une el numero y su unidad en un solo texto: "1" y "kg" dan "1 kg"."""
    contenido_mil = leer_numero(formulario, "contenido_neto", "Contenido neto", 3)
    if contenido_mil <= 0:
        raise DatosInvalidos("Contenido neto debe ser mayor que cero.")
    if formulario.get("unidad_contenido") not in UNIDADES:
        raise DatosInvalidos("Selecciona la unidad del contenido neto.")
    return f"{formatear_cantidad(contenido_mil)} {formulario['unidad_contenido']}"


def validar_producto_nuevo(formulario, productos):
    """Revisa los datos de un producto nuevo y los devuelve listos para el modelo."""
    producto = {
        "sku": leer_texto(formulario, "sku", "SKU"),
        "nombre": leer_texto(formulario, "nombre", "Nombre del producto"),
        "contenido_neto": leer_contenido_neto(formulario),
        "tipo_item": formulario.get("tipo_item"),
    }
    if producto["tipo_item"] not in TIPOS_ITEM:
        raise DatosInvalidos("Selecciona un tipo de item de la lista.")
    producto["unidad_medida"] = elegir_unidad_de_stock(
        producto["tipo_item"], formulario["unidad_contenido"]
    )

    for _, sku, nombre, contenido_neto, _, _ in productos:
        if normalizar(sku) == normalizar(producto["sku"]):
            raise DatosInvalidos(f"El SKU {sku} ya pertenece a {nombre} {contenido_neto}.")
        if (normalizar(nombre), normalizar(contenido_neto)) == (
            normalizar(producto["nombre"]),
            normalizar(producto["contenido_neto"]),
        ):
            raise DatosInvalidos(f"{nombre} {contenido_neto} ya existe. Seleccionalo de la lista.")
    return producto


def validar_entrada(formulario, unidad_medida):
    """Revisa los datos del movimiento y los devuelve listos para el modelo."""
    cantidad_mil = leer_cantidad(formulario, "Cantidad de entrada", unidad_medida)
    costo_unitario_cent = leer_numero(formulario, "costo", "Costo por unidad", 2)
    if costo_unitario_cent < 0:
        raise DatosInvalidos("Costo por unidad no puede ser negativo.")

    return {
        "cantidad_mil": cantidad_mil,
        "costo_unitario_cent": costo_unitario_cent,
        "lote": leer_opcional(formulario, "lote"),
        "fecha_caducidad": leer_fecha(formulario, "fecha_caducidad", "Fecha de caducidad"),
        "motivo_notas": leer_opcional(formulario, "motivo_notas"),
        "responsable": leer_texto(formulario, "responsable", "Quien ingresa la entrada"),
    }


def formatear_cantidad(cantidad_mil):
    """Convierte milesimas a texto sin ceros sobrantes: 10500 da "10.5"."""
    return f"{cantidad_mil // 1000}.{cantidad_mil % 1000:03d}".rstrip("0").rstrip(".")


def formatear_dinero(centavos):
    """Convierte centavos a texto: 150050 da "$1,500.50"."""
    return f"${centavos // 100:,}.{centavos % 100:02d}"


def formatear_fecha(texto, formato_guardado, formato_visible):
    """Cambia el formato de una fecha guardada en la base de datos."""
    return datetime.strptime(texto, formato_guardado).strftime(formato_visible)


def calcular_total(entrada):
    """Devuelve cantidad por costo en centavos, redondeado al centavo mas cercano."""
    # La cantidad esta en milesimas, por eso se divide entre 1000. Sumar 500 redondea.
    return (entrada["cantidad_mil"] * entrada["costo_unitario_cent"] + 500) // 1000


def listar_productos(solo_con_stock=False):
    """Devuelve un diccionario {texto para mostrar: id} para la lista de la vista."""
    return {
        f"{sku} - {nombre} {contenido_neto} (stock: {formatear_cantidad(stock)} {unidad})": producto_id
        for producto_id, sku, nombre, contenido_neto, stock, unidad in Modelo_entrada.obtener_productos()
        if stock > 0 or not solo_con_stock
    }


def procesar_entrada(formulario):
    """Valida el formulario y registra la entrada. Es la funcion que llama la vista.

    Devuelve un diccionario con "exito", "mensaje" y "folio" (None si hubo error).
    """
    try:
        productos = Modelo_entrada.obtener_productos()
        producto_id = formulario.get("producto_id")

        if producto_id is None:
            producto_nuevo = validar_producto_nuevo(formulario, productos)
            unidad_medida = producto_nuevo["unidad_medida"]
        else:
            producto_nuevo = None
            unidades = {producto[0]: producto[5] for producto in productos}
            if producto_id not in unidades:
                raise DatosInvalidos("El producto seleccionado ya no esta disponible.")
            unidad_medida = unidades[producto_id]

        entrada = validar_entrada(formulario, unidad_medida)
        folio = Modelo_entrada.registrar_entrada(entrada, producto_id, producto_nuevo)
    except DatosInvalidos as error:
        return {"exito": False, "mensaje": str(error), "folio": None}
    except sqlite3.IntegrityError:
        # Llega aqui, por ejemplo, si el SKU es de un producto desactivado.
        return {
            "exito": False,
            "mensaje": "La base de datos rechazo la entrada. Revisa si el SKU o el producto ya existen.",
            "folio": None,
        }
    except (sqlite3.Error, OSError, ValueError) as error:
        return {"exito": False, "mensaje": f"No se pudo guardar la entrada: {error}", "folio": None}

    return {"exito": True, "mensaje": f"Entrada registrada con el folio {folio}.", "folio": folio}


def listar_entradas():
    """Devuelve las filas del historial listas para mostrar. El folio va primero."""
    return [
        (
            entrada["folio"],
            formatear_fecha(entrada["fecha_hora"], "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M"),
            f"{entrada['nombre']} {entrada['contenido_neto']}",
            f"{formatear_cantidad(entrada['cantidad_mil'])} {entrada['unidad_medida']}",
            formatear_dinero(entrada["costo_unitario_cent"]),
            formatear_dinero(calcular_total(entrada)),
            entrada["responsable"] or SIN_RESPONSABLE,
        )
        for entrada in Modelo_entrada.obtener_entradas()
    ]


def preparar_comprobante(folio):
    """Devuelve el comprobante como una lista de pares (etiqueta, valor)."""
    entrada = Modelo_entrada.obtener_entrada(folio)
    if entrada is None:
        raise ValueError(f"No existe una entrada con el folio {folio}.")

    unidad = entrada["unidad_medida"]
    lineas = [
        ("Folio", str(entrada["folio"])),
        ("Fecha y hora", formatear_fecha(entrada["fecha_hora"], "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M:%S")),
        ("Registrado por", entrada["responsable"] or SIN_RESPONSABLE),
        ("SKU", entrada["sku"]),
        ("Producto", entrada["nombre"]),
        ("Contenido neto", entrada["contenido_neto"]),
        ("Cantidad de entrada", f"{formatear_cantidad(entrada['cantidad_mil'])} {unidad}"),
        ("Costo por unidad", formatear_dinero(entrada["costo_unitario_cent"])),
        ("Total", formatear_dinero(calcular_total(entrada))),
        ("Stock anterior", f"{formatear_cantidad(entrada['stock_anterior_mil'])} {unidad}"),
        ("Stock actualizado", f"{formatear_cantidad(entrada['stock_resultante_mil'])} {unidad}"),
    ]
    # Los datos opcionales solo aparecen si se capturaron.
    if entrada["lote"]:
        lineas.append(("Lote", entrada["lote"]))
    if entrada["fecha_caducidad"]:
        lineas.append(("Caducidad", formatear_fecha(entrada["fecha_caducidad"], "%Y-%m-%d", "%d/%m/%Y")))
    if entrada["motivo_notas"]:
        lineas.append(("Notas", entrada["motivo_notas"]))
    return lineas
