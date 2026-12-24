import re
import sqlite3

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from Modelo import Modelo_pin

LONGITUD_PIN = 4
_HASHER = PasswordHasher()


class PinInvalido(Exception):
    """Error de validacion de PIN cuyo texto se muestra directo al usuario."""


def validar_formato_pin(pin, etiqueta="PIN"):
    """Valida que el PIN tenga exactamente 4 digitos numericos sin espacios."""
    if not isinstance(pin, str) or pin == "":
        raise PinInvalido(f"Falta completar: {etiqueta}.")
    if not re.fullmatch(rf"[0-9]{{{LONGITUD_PIN}}}", pin):
        raise PinInvalido(
            f"{etiqueta} debe tener exactamente {LONGITUD_PIN} digitos numericos."
        )
    return pin


def tiene_pin_configurado():
    """Devuelve True si ya existe un PIN guardado en la base de datos."""
    return Modelo_pin.obtener_pin_hash() is not None


def configurar_pin_inicial(pin, confirmacion):
    """Configura el PIN por primera vez y lo guarda con hash Argon2."""
    try:
        if tiene_pin_configurado():
            raise PinInvalido("Ya existe un PIN configurado.")

        pin_valido = validar_formato_pin(pin, "PIN")
        confirmacion_valida = validar_formato_pin(confirmacion, "Confirmar PIN")
        if pin_valido != confirmacion_valida:
            raise PinInvalido("Los PIN ingresados no coinciden.")

        pin_hash = _HASHER.hash(pin_valido)
        Modelo_pin.guardar_pin_hash(pin_hash)
    except PinInvalido as error:
        return {"exito": False, "mensaje": str(error)}
    except (sqlite3.Error, OSError, ValueError) as error:
        return {"exito": False, "mensaje": f"No se pudo guardar el PIN: {error}"}

    return {"exito": True, "mensaje": "PIN configurado correctamente."}


def verificar_pin(pin):
    """Verifica el PIN ingresado contra el hash guardado en la base de datos."""
    try:
        pin_valido = validar_formato_pin(pin, "PIN")
        pin_hash = Modelo_pin.obtener_pin_hash()
        if pin_hash is None:
            raise PinInvalido("No hay un PIN configurado.")

        _HASHER.verify(pin_hash, pin_valido)
        if _HASHER.check_needs_rehash(pin_hash):
            Modelo_pin.guardar_pin_hash(_HASHER.hash(pin_valido))
    except PinInvalido as error:
        return {"exito": False, "mensaje": str(error)}
    except VerifyMismatchError:
        return {"exito": False, "mensaje": "PIN incorrecto."}
    except (InvalidHashError, VerificationError):
        return {"exito": False, "mensaje": "No se pudo verificar el PIN almacenado."}
    except (sqlite3.Error, OSError) as error:
        return {"exito": False, "mensaje": f"Error al consultar el PIN: {error}"}

    return {"exito": True, "mensaje": "Acceso concedido."}


def cambiar_pin(pin_actual, pin_nuevo, confirmacion):
    """Cambia el PIN tras verificar el PIN actual."""
    try:
        actual_valido = validar_formato_pin(pin_actual, "PIN actual")
        nuevo_valido = validar_formato_pin(pin_nuevo, "PIN nuevo")
        confirmacion_valida = validar_formato_pin(confirmacion, "Confirmar PIN nuevo")

        pin_hash = Modelo_pin.obtener_pin_hash()
        if pin_hash is None:
            raise PinInvalido("No hay un PIN configurado.")

        try:
            _HASHER.verify(pin_hash, actual_valido)
        except VerifyMismatchError:
            raise PinInvalido("El PIN actual es incorrecto.") from None
        except (InvalidHashError, VerificationError):
            raise PinInvalido("No se pudo verificar el PIN actual.") from None

        if nuevo_valido != confirmacion_valida:
            raise PinInvalido("El nuevo PIN y su confirmacion no coinciden.")
        if nuevo_valido == actual_valido:
            raise PinInvalido("El nuevo PIN debe ser diferente al PIN actual.")

        Modelo_pin.guardar_pin_hash(_HASHER.hash(nuevo_valido))
    except PinInvalido as error:
        return {"exito": False, "mensaje": str(error)}
    except (sqlite3.Error, OSError, ValueError) as error:
        return {"exito": False, "mensaje": f"No se pudo actualizar el PIN: {error}"}

    return {"exito": True, "mensaje": "PIN actualizado correctamente."}
