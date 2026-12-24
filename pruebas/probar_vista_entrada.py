"""Abre la ventana de entradas con una base temporal. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_vista_entrada

Lo que registres aqui se borra al cerrar la ventana.
"""

import tempfile
from pathlib import Path

from Modelo import database
from Vista.Vista_entrada import abrir_ventana

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        abrir_ventana()
