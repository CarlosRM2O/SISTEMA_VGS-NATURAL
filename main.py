import sqlite3
from tkinter import messagebox

from Modelo.database import crear_tablas
from Vista.Vista_entrada import abrir_ventana


def main():
    try:
        crear_tablas()
    except (sqlite3.Error, OSError) as error:
        messagebox.showerror("VGS-NATURAL", f"No se pudo abrir la base de datos:\n{error}")
        return
    abrir_ventana()


# Solo se cumple al ejecutar "python main.py", no cuando otro archivo lo importa.
if __name__ == "__main__":
    main()
