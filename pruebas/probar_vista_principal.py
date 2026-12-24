"""Abre la aplicacion completa (PIN + ventana principal) con una base temporal.

Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_vista_principal

Lo que registres aqui se borra al cerrar la ventana.
"""

import tempfile
from pathlib import Path

from Modelo import database
from Vista.Vista_principal import abrir_aplicacion

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        abrir_aplicacion()
