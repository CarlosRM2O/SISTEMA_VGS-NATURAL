"""Prueba del modelo de PIN. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_modelo_pin

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import tempfile
from pathlib import Path

from Modelo import database
from Modelo.Modelo_pin import guardar_pin_hash, obtener_pin_hash


def main():
    assert obtener_pin_hash() is None
    print("1. Estado inicial sin PIN: None")

    guardar_pin_hash("$argon2id$hash-inicial")
    assert obtener_pin_hash() == "$argon2id$hash-inicial"
    print("2. Hash inicial guardado correctamente")

    guardar_pin_hash("$argon2id$hash-actualizado")
    assert obtener_pin_hash() == "$argon2id$hash-actualizado"
    print("3. Hash actualizado sobre el mismo registro (id = 1)")

    try:
        guardar_pin_hash("")
        raise AssertionError("Se acepto un hash vacio")
    except ValueError as error:
        print("4. Hash vacio rechazado:", error)

    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
