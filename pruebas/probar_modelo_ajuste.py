"""Prueba del modelo de ajustes. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_modelo_ajuste

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import sqlite3
import tempfile
from pathlib import Path

from Modelo import database
from Modelo.Modelo_ajuste import registrar_ajuste
from Modelo.Modelo_entrada import obtener_productos, registrar_entrada
from Modelo.Modelo_salida import StockInsuficiente, registrar_salida

PROTEINA = {
    "sku": "PROT-1KG",
    "nombre": "Proteina",
    "contenido_neto": "1 kg",
    "tipo_item": "PRODUCTO_TERMINADO",
    "unidad_medida": "pza",
}


def crear_ajuste(tipo_movimiento, cantidad_mil, motivo="Conteo fisico"):
    return {
        "tipo_movimiento": tipo_movimiento,
        "cantidad_mil": cantidad_mil,
        "motivo_notas": motivo,
    }


def ultimo_movimiento():
    """Devuelve (tipo, costo, stock anterior, stock resultante, motivo) y el total de movimientos."""
    conexion = database.conector()
    try:
        fila = conexion.execute(
            "SELECT tipo_movimiento, costo_unitario_cent, stock_anterior_mil, "
            "stock_resultante_mil, motivo_notas FROM movimientos ORDER BY folio DESC LIMIT 1"
        ).fetchone()
        return fila, conexion.execute("SELECT COUNT(*) FROM movimientos").fetchone()[0]
    finally:
        conexion.close()


def main():
    # 10 piezas a $100 y 10 a $200: el costo promedio es $150.
    registrar_entrada({"cantidad_mil": 10000, "costo_unitario_cent": 10000}, producto_nuevo=PROTEINA)
    registrar_entrada({"cantidad_mil": 10000, "costo_unitario_cent": 20000}, producto_id=1)

    folio = registrar_ajuste(1, crear_ajuste("AJUSTE_NEGATIVO", 2000, "2 frascos rotos"))
    assert ultimo_movimiento() == (("AJUSTE_NEGATIVO", 15000, 20000, 18000, "2 frascos rotos"), 3)
    assert obtener_productos()[0][4] == 18000
    print("1. Ajuste que resta 2: folio", folio, "- stock 18.0")

    registrar_ajuste(1, crear_ajuste("AJUSTE_POSITIVO", 5000))
    assert ultimo_movimiento() == (("AJUSTE_POSITIVO", 15000, 18000, 23000, "Conteo fisico"), 4)
    print("2. Ajuste que suma 5: stock 23.0")

    registrar_salida(1, {"cantidad_mil": 3000})
    assert ultimo_movimiento()[0][:4] == ("SALIDA", 15000, 23000, 20000)
    print("3. Los ajustes no cambian el costo promedio: la venta sale a $150.00")

    try:
        registrar_ajuste(1, crear_ajuste("AJUSTE_NEGATIVO", 20001))
        raise AssertionError("Se resto mas de lo que hay")
    except StockInsuficiente as error:
        assert error.disponible_mil == 20000
        print("4. Restar mas del stock rechazado: solo hay", error.disponible_mil / 1000)

    # El motivo vacio falla DESPUES de cambiar el stock. rollback() lo deshace.
    for motivo in ("", "   ", None):
        try:
            registrar_ajuste(1, crear_ajuste("AJUSTE_NEGATIVO", 1000, motivo))
            raise AssertionError("Se acepto un ajuste sin motivo")
        except sqlite3.IntegrityError:
            pass
    print("5. Ajuste sin motivo rechazado")

    for tipo_movimiento, cantidad_mil in (("AJUSTE_POSITIVO", -1000), ("AJUSTE_NEGATIVO", 0)):
        try:
            registrar_ajuste(1, crear_ajuste(tipo_movimiento, cantidad_mil))
            raise AssertionError("Se acepto una cantidad que no es mayor que cero")
        except sqlite3.IntegrityError:
            pass
    for producto_id, tipo_movimiento in ((1, "ENTRADA"), (99, "AJUSTE_POSITIVO")):
        try:
            registrar_ajuste(producto_id, crear_ajuste(tipo_movimiento, 1000))
        except ValueError:
            continue
        raise AssertionError("Se acepto un tipo o un producto invalido")
    print("6. Cantidad, tipo y producto invalidos rechazados")

    assert obtener_productos()[0][4] == 20000
    assert ultimo_movimiento()[1] == 5
    print("   rollback: el stock sigue en 20.0 y hay 5 movimientos")

    # Sin stock no hay promedio: el ajuste usa el ultimo costo conocido.
    registrar_ajuste(1, crear_ajuste("AJUSTE_NEGATIVO", 20000))
    registrar_ajuste(1, crear_ajuste("AJUSTE_POSITIVO", 1000, "Aparecio una pieza"))
    assert ultimo_movimiento() == (("AJUSTE_POSITIVO", 15000, 0, 1000, "Aparecio una pieza"), 7)
    registrar_salida(1, {"cantidad_mil": 1000})
    assert ultimo_movimiento()[0][:4] == ("SALIDA", 15000, 1000, 0)
    print("7. Con stock en cero, el ajuste usa el ultimo costo: $150.00")

    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
