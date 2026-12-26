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


def agregar_columnas_nuevas(conexion):
    """Agrega a una base ya creada las columnas que se inventaron despues.

    CREATE TABLE IF NOT EXISTS no cambia una tabla que ya existe. ALTER TABLE si
    puede agregarle una columna, y los movimientos guardados se conservan.
    """
    # Cada fila de table_info describe una columna; su nombre esta en la posicion 1.
    columnas = [fila[1] for fila in conexion.execute("PRAGMA table_info(movimientos)")]
    if "responsable" not in columnas:
        conexion.execute("ALTER TABLE movimientos ADD COLUMN responsable TEXT")


def crear_tablas():
    """Crea las tablas y columnas que falten. No borra datos."""
    esquema = RUTA_ESQUEMA.read_text(encoding="utf-8")

    conexion = conector()
    try:
        conexion.executescript(esquema)
        agregar_columnas_nuevas(conexion)
    finally:
        conexion.close()
