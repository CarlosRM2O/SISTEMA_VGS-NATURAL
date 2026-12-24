"""Prueba del controlador de PIN. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_controlador_pin

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import tempfile
from pathlib import Path

from Controlador.Controlador_pin import (
    cambiar_pin,
    configurar_pin_inicial,
    tiene_pin_configurado,
    verificar_pin,
)
from Modelo import database
from Modelo.Modelo_pin import obtener_pin_hash


def probar(titulo, resultado, debe_pasar, texto_esperado):
    assert resultado["exito"] == debe_pasar, resultado
    assert texto_esperado in resultado["mensaje"], resultado
    print(f"{titulo}: {resultado['mensaje']}")


def main():
    assert not tiene_pin_configurado()
    probar("Verificar sin PIN", verificar_pin("1234"), False, "No hay un PIN")

    print("--- Configuracion inicial ---")
    probar("PIN vacio", configurar_pin_inicial("", ""), False, "Falta completar")
    probar("PIN corto", configurar_pin_inicial("123", "123"), False, "4 digitos")
    probar("PIN largo", configurar_pin_inicial("12345", "12345"), False, "4 digitos")
    probar("PIN con letras", configurar_pin_inicial("12a4", "12a4"), False, "4 digitos")
    probar("PIN con espacios", configurar_pin_inicial("12 4", "12 4"), False, "4 digitos")
    probar("No coinciden", configurar_pin_inicial("1234", "4321"), False, "no coinciden")
    probar("PIN valido", configurar_pin_inicial("1234", "1234"), True, "configurado")

    assert tiene_pin_configurado()
    hash_guardado = obtener_pin_hash()
    assert hash_guardado is not None and "1234" not in hash_guardado
    assert hash_guardado.startswith("$argon2")
    print("Hash almacenado con Argon2 (no texto plano)")

    probar("Reconfigurar inicial", configurar_pin_inicial("5678", "5678"), False, "Ya existe")

    print("--- Verificacion ---")
    probar("PIN correcto", verificar_pin("1234"), True, "Acceso concedido")
    probar("PIN incorrecto", verificar_pin("0000"), False, "PIN incorrecto")
    probar("Formato invalido", verificar_pin("12"), False, "4 digitos")

    print("--- Cambio de PIN ---")
    probar("Actual incorrecto", cambiar_pin("9999", "5678", "5678"), False, "actual es incorrecto")
    probar("Confirmacion distinta", cambiar_pin("1234", "5678", "5679"), False, "no coinciden")
    probar("Mismo PIN", cambiar_pin("1234", "1234", "1234"), False, "diferente")
    probar("Cambio valido", cambiar_pin("1234", "5678", "5678"), True, "actualizado")

    probar("PIN anterior rechazado", verificar_pin("1234"), False, "PIN incorrecto")
    probar("PIN nuevo aceptado", verificar_pin("5678"), True, "Acceso concedido")

    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
