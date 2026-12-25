import sqlite3

from Controlador.Controlador_entrada import (
    DatosInvalidos,
    calcular_total,
    formatear_cantidad,
    formatear_dinero,
    formatear_fecha,
    leer_fecha,
    leer_opcional,
    leer_texto,
    normalizar,
)
from Modelo import Modelo_distribuidor


def validar_distribuidor(formulario, distribuidores, excluir_id=None):
    """Revisa los datos del distribuidor y los devuelve listos para el modelo."""
    datos = {
        "nombre": leer_texto(formulario, "nombre", "Nombre del distribuidor"),
        "contacto": leer_opcional(formulario, "contacto"),
        "telefono": leer_opcional(formulario, "telefono"),
        "notas": leer_opcional(formulario, "notas"),
    }

    nombre_normalizado = normalizar(datos["nombre"])
    for existente in distribuidores:
        if excluir_id is not None and existente["id"] == excluir_id:
            continue
        if normalizar(existente["nombre"]) == nombre_normalizado:
            if existente["activo"]:
                raise DatosInvalidos(
                    f"El distribuidor '{existente['nombre']}' ya existe."
                )
            raise DatosInvalidos(
                f"El distribuidor '{existente['nombre']}' ya existe pero esta inactivo. "
                "Activa 'Mostrar inactivos' para reactivarlo."
            )

    return datos


def listar_distribuidores(incluir_inactivos=False, busqueda=""):
    """Devuelve los distribuidores filtrados opcionalmente por texto."""
    distribuidores = Modelo_distribuidor.obtener_distribuidores(
        incluir_inactivos=incluir_inactivos
    )
    termino = normalizar(" ".join(busqueda.split()))
    if not termino:
        return distribuidores

    filtrados = []
    for dist in distribuidores:
        campos = " ".join(
            valor for valor in (dist["nombre"], dist["contacto"], dist["telefono"]) if valor
        )
        if termino in normalizar(campos):
            filtrados.append(dist)
    return filtrados


def obtener_distribuidor(distribuidor_id):
    """Devuelve un distribuidor por su id, o None si no existe."""
    return Modelo_distribuidor.obtener_distribuidor(distribuidor_id)


def crear_distribuidor(formulario):
    """Valida el formulario y crea un distribuidor nuevo."""
    try:
        existentes = Modelo_distribuidor.obtener_distribuidores(incluir_inactivos=True)
        datos = validar_distribuidor(formulario, existentes)
        nuevo_id = Modelo_distribuidor.crear_distribuidor(datos)
    except DatosInvalidos as error:
        return {"exito": False, "mensaje": str(error), "id": None}
    except (sqlite3.Error, OSError, ValueError) as error:
        return {
            "exito": False,
            "mensaje": f"No se pudo guardar el distribuidor: {error}",
            "id": None,
        }

    return {
        "exito": True,
        "mensaje": f"Distribuidor '{datos['nombre']}' guardado correctamente.",
        "id": nuevo_id,
    }


def editar_distribuidor(distribuidor_id, formulario):
    """Valida el formulario y actualiza un distribuidor existente."""
    try:
        actual = Modelo_distribuidor.obtener_distribuidor(distribuidor_id)
        if actual is None:
            raise DatosInvalidos("El distribuidor seleccionado ya no existe.")

        existentes = Modelo_distribuidor.obtener_distribuidores(incluir_inactivos=True)
        datos = validar_distribuidor(formulario, existentes, excluir_id=distribuidor_id)
        Modelo_distribuidor.actualizar_distribuidor(distribuidor_id, datos)
    except DatosInvalidos as error:
        return {"exito": False, "mensaje": str(error)}
    except (sqlite3.Error, OSError, ValueError) as error:
        return {
            "exito": False,
            "mensaje": f"No se pudo actualizar el distribuidor: {error}",
        }

    return {
        "exito": True,
        "mensaje": f"Distribuidor '{datos['nombre']}' actualizado correctamente.",
    }


def cambiar_estado_distribuidor(distribuidor_id, activo):
    """Desactiva (soft-delete) o reactiva un distribuidor."""
    try:
        actual = Modelo_distribuidor.obtener_distribuidor(distribuidor_id)
        if actual is None:
            raise DatosInvalidos("El distribuidor seleccionado ya no existe.")
        Modelo_distribuidor.cambiar_estado_distribuidor(distribuidor_id, activo)
    except DatosInvalidos as error:
        return {"exito": False, "mensaje": str(error)}
    except (sqlite3.Error, OSError, ValueError) as error:
        return {
            "exito": False,
            "mensaje": f"No se pudo cambiar el estado del distribuidor: {error}",
        }

    accion = "reactivado" if activo else "desactivado"
    return {
        "exito": True,
        "mensaje": f"Distribuidor '{actual['nombre']}' {accion}.",
    }


def consultar_salidas_distribuidor(distribuidor_id, fecha_desde="", fecha_hasta=""):
    """Devuelve las salidas de un distribuidor formateadas para la tabla de historial."""
    try:
        actual = Modelo_distribuidor.obtener_distribuidor(distribuidor_id)
        if actual is None:
            raise DatosInvalidos("El distribuidor seleccionado no existe.")

        desde = leer_fecha({"desde": fecha_desde}, "desde", "Fecha desde")
        hasta = leer_fecha({"hasta": fecha_hasta}, "hasta", "Fecha hasta")
        if desde and hasta and desde > hasta:
            raise DatosInvalidos(
                "La fecha 'Desde' no puede ser mayor que la fecha 'Hasta'."
            )

        salidas = Modelo_distribuidor.obtener_salidas_por_distribuidor(
            distribuidor_id, fecha_desde=desde, fecha_hasta=hasta
        )
    except DatosInvalidos as error:
        return {
            "exito": False,
            "mensaje": str(error),
            "filas": [],
            "total_ventas": 0,
            "total_costo": formatear_dinero(0),
        }
    except (sqlite3.Error, OSError, ValueError) as error:
        return {
            "exito": False,
            "mensaje": f"No se pudo consultar el historial: {error}",
            "filas": [],
            "total_ventas": 0,
            "total_costo": formatear_dinero(0),
        }

    filas = []
    total_costo_cent = 0
    for salida in salidas:
        costo_total_cent = calcular_total(salida)
        total_costo_cent += costo_total_cent
        filas.append(
            (
                salida["folio"],
                formatear_fecha(
                    salida["fecha_hora"], "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M"
                ),
                f"{salida['nombre']} {salida['contenido_neto']}",
                f"{formatear_cantidad(salida['cantidad_mil'])} {salida['unidad_medida']}",
                formatear_dinero(salida["costo_unitario_cent"]),
                formatear_dinero(costo_total_cent),
            )
        )

    return {
        "exito": True,
        "mensaje": f"{len(filas)} salida(s) encontrada(s).",
        "filas": filas,
        "total_ventas": len(filas),
        "total_costo": formatear_dinero(total_costo_cent),
    }
