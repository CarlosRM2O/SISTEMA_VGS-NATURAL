"""Prueba del modelo de entradas. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_modelo_entrada

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import sqlite3
import tempfile
from pathlib import Path

from Modelo import database
from Modelo.Modelo_entrada import obtener_productos, registrar_entrada


def contar_movimientos():
    conexion = database.conector()
    try:
        return conexion.execute("SELECT COUNT(*) FROM movimientos").fetchone()[0]
    finally:
        conexion.close()


def main():
    proteina = {
        "sku": "PROT-1KG",
        "nombre": "Proteina",
        "contenido_neto": "1 kg",
        "tipo_item": "PRODUCTO_TERMINADO",
        "unidad_medida": "frasco",
    }

    # 10 frascos a $150.50 cada uno: milesimas y centavos.
    folio = registrar_entrada(
        {"cantidad_mil": 10000, "costo_unitario_cent": 15050}, producto_nuevo=proteina
    )
    producto = obtener_productos()[0]
    assert producto[4] == 10000
    print("1. Producto nuevo con entrada: folio", folio, "- stock", producto[4] / 1000)

    folio = registrar_entrada(
        {"cantidad_mil": 5000, "costo_unitario_cent": 16000}, producto_id=producto[0]
    )
    producto = obtener_productos()[0]
    assert producto[4] == 15000
    print("2. Producto existente: folio", folio, "- stock", producto[4] / 1000)

    # El costo negativo falla DESPUES de actualizar el stock. rollback() lo deshace.
    try:
        registrar_entrada(
            {"cantidad_mil": 5000, "costo_unitario_cent": -1}, producto_id=producto[0]
        )
        raise AssertionError("Se acepto un costo negativo")
    except sqlite3.IntegrityError as error:
        print("3. Costo negativo rechazado:", error)
    assert obtener_productos()[0][4] == 15000
    assert contar_movimientos() == 2
    print("   rollback: el stock sigue en 15.0 y hay 2 movimientos")

    # Si falla la entrada, tampoco debe quedar guardado el producto nuevo.
    creatina = dict(proteina, sku="CREA-300", nombre="Creatina", contenido_neto="300 g")
    try:
        registrar_entrada(
            {"cantidad_mil": 0, "costo_unitario_cent": 9000}, producto_nuevo=creatina
        )
        raise AssertionError("Se acepto una cantidad cero")
    except sqlite3.IntegrityError as error:
        print("4. Cantidad cero rechazada:", error)
    assert len(obtener_productos()) == 1
    print("   rollback: Creatina no quedo guardada")

    try:
        registrar_entrada(
            {"cantidad_mil": 1000, "costo_unitario_cent": 100}, producto_nuevo=proteina
        )
        raise AssertionError("Se acepto un producto repetido")
    except sqlite3.IntegrityError as error:
        print("5. Producto repetido rechazado:", error)

    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
