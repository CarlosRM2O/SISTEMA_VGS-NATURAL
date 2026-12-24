"""Prueba del modelo de salidas. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_modelo_salida

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import sqlite3
import tempfile
from pathlib import Path

from Modelo import database
from Modelo.Modelo_entrada import obtener_productos, registrar_entrada
from Modelo.Modelo_salida import StockInsuficiente, registrar_salida

PROTEINA = {
    "sku": "PROT-1KG",
    "nombre": "Proteina",
    "contenido_neto": "1 kg",
    "tipo_item": "PRODUCTO_TERMINADO",
    "unidad_medida": "frasco",
}


def ultimo_movimiento():
    """Devuelve (tipo, costo, stock anterior, stock resultante) y el total de movimientos."""
    conexion = database.conector()
    try:
        fila = conexion.execute(
            "SELECT tipo_movimiento, costo_unitario_cent, stock_anterior_mil, stock_resultante_mil "
            "FROM movimientos ORDER BY folio DESC LIMIT 1"
        ).fetchone()
        return fila, conexion.execute("SELECT COUNT(*) FROM movimientos").fetchone()[0]
    finally:
        conexion.close()


def main():
    # 10 frascos a $100 y 10 a $200: el costo promedio es $150.
    registrar_entrada({"cantidad_mil": 10000, "costo_unitario_cent": 10000}, producto_nuevo=PROTEINA)
    registrar_entrada({"cantidad_mil": 10000, "costo_unitario_cent": 20000}, producto_id=1)

    folio = registrar_salida(1, {"cantidad_mil": 5000})
    assert ultimo_movimiento() == (("SALIDA", 15000, 20000, 15000), 3)
    assert obtener_productos()[0][4] == 15000
    print("1. Venta de 5: folio", folio, "- stock 15.0 - costo promedio $150.00")

    # Quedan 15 a $150 y entran 15 a $250: el nuevo promedio es $200.
    registrar_entrada({"cantidad_mil": 15000, "costo_unitario_cent": 25000}, producto_id=1)
    registrar_salida(1, {"cantidad_mil": 10000})
    assert ultimo_movimiento() == (("SALIDA", 20000, 30000, 20000), 5)
    print("2. Despues de otra entrada, el costo promedio es $200.00")

    try:
        registrar_salida(1, {"cantidad_mil": 20001})
        raise AssertionError("Se vendio mas de lo que hay")
    except StockInsuficiente as error:
        assert error.disponible_mil == 20000
        print("3. Venta mayor al stock rechazada: solo hay", error.disponible_mil / 1000)

    # El distribuidor no existe: falla DESPUES de restar el stock. rollback() lo deshace.
    try:
        registrar_salida(1, {"cantidad_mil": 1000, "distribuidor_id": 99})
        raise AssertionError("Se acepto un distribuidor inexistente")
    except sqlite3.IntegrityError as error:
        print("4. Distribuidor inexistente rechazado:", error)

    try:
        registrar_salida(1, {"cantidad_mil": -1000})
        raise AssertionError("Se acepto una cantidad negativa")
    except sqlite3.IntegrityError as error:
        print("5. Cantidad negativa rechazada:", error)
    assert obtener_productos()[0][4] == 20000
    assert ultimo_movimiento()[1] == 5
    print("   rollback: el stock sigue en 20.0 y hay 5 movimientos")

    # Al vender todo, los costos viejos dejan de contar.
    registrar_salida(1, {"cantidad_mil": 20000})
    registrar_entrada({"cantidad_mil": 1000, "costo_unitario_cent": 9900}, producto_id=1)
    registrar_salida(1, {"cantidad_mil": 1000})
    assert ultimo_movimiento() == (("SALIDA", 9900, 1000, 0), 8)
    print("6. Se puede vender todo; con stock nuevo el costo empieza de cero: $99.00")

    try:
        registrar_salida(1, {"cantidad_mil": 1000})
        raise AssertionError("Se vendio sin stock")
    except StockInsuficiente:
        print("7. Venta sin stock rechazada")

    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
