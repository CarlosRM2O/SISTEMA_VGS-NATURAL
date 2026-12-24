import os
import sqlite3
from pathlib import Path

# LOCALAPPDATA es la carpeta de Windows para los datos de cada usuario.
CARPETA_DATOS = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "VGS-NATURAL"
RUTA_BASE = CARPETA_DATOS / "inventario.db"
RUTA_ESQUEMA = Path(__file__).parent / "esquema.sql"


def conector():
    """Abre la base de datos y devuelve la conexion. Quien la pide debe cerrarla."""
    CARPETA_DATOS.mkdir(parents=True, exist_ok=True)

    # Si el archivo inventario.db no existe, connect() lo crea vacio.
    conexion = sqlite3.connect(RUTA_BASE)

    # SQLite no revisa las claves foraneas si no se le pide en cada conexion.
    conexion.execute("PRAGMA foreign_keys = ON")

    return conexion


def crear_tablas():
    """Crea las tablas que falten. No modifica las que ya existen."""
    esquema = RUTA_ESQUEMA.read_text(encoding="utf-8")

    conexion = conector()
    try:
        conexion.executescript(esquema)
    finally:
        conexion.close()


def obtener_tablas():
    """Devuelve una lista con los nombres de las tablas."""
    conexion = conector()
    try:
        filas = conexion.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name"
        ).fetchall()
    finally:
        conexion.close()

    # Cada fila es una tupla, por ejemplo ("productos",). Tomamos el primer valor.
    return [fila[0] for fila in filas]
