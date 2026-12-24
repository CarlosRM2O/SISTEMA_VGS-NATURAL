import sqlite3

from Modelo.database import RUTA_BASE, crear_tablas, obtener_tablas

try:
    crear_tablas()
    print("Conexion exitosa con SQLite")
    print("Archivo:", RUTA_BASE)
    print("Tablas:", ", ".join(obtener_tablas()))
except (sqlite3.Error, OSError) as error:
    print("No se pudo abrir la base de datos:", error)
