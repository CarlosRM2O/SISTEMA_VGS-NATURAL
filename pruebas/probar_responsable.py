"""Prueba de quien registra cada entrada y salida. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_responsable

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import tempfile
from pathlib import Path

from Controlador.Controlador_entrada import listar_entradas, preparar_comprobante, procesar_entrada
from Controlador.Controlador_salida import (
    listar_salidas,
    preparar_comprobante_salida,
    procesar_salida,
)
from Modelo import database

ENTRADA = {"producto_id": 1, "cantidad": "5", "costo": "150", "responsable": "Carlos"}
SALIDA = {"producto_id": 1, "cantidad": "2", "responsable": "Leo"}


def crear_base_anterior():
    """Crea una base como las de antes: sin la columna responsable y con una entrada."""
    lineas = database.RUTA_ESQUEMA.read_text(encoding="utf-8").splitlines()
    esquema_anterior = "\n".join(linea for linea in lineas if "responsable" not in linea)
    conexion = database.conector()
    try:
        conexion.executescript(esquema_anterior)
        conexion.execute(
            "INSERT INTO productos (sku, nombre, contenido_neto, stock_actual_mil) "
            "VALUES ('PROT-1KG', 'Proteína', '1 kg', 10000)"
        )
        conexion.execute(
            "INSERT INTO movimientos (tipo_movimiento, producto_id, cantidad_mil, "
            "costo_unitario_cent, stock_anterior_mil, stock_resultante_mil) "
            "VALUES ('ENTRADA', 1, 10000, 15000, 0, 10000)"
        )
        conexion.commit()
    finally:
        conexion.close()


def main():
    crear_base_anterior()
    # El programa llama a crear_tablas() en cada arranque: la segunda vez no debe fallar.
    database.crear_tablas()
    database.crear_tablas()
    assert dict(preparar_comprobante(1))["Registrado por"] == "Sin registrar"
    assert dict(preparar_comprobante(1))["Stock actualizado"] == "10 pza"
    print("1. Una base anterior se actualiza y conserva sus movimientos")

    assert procesar_entrada(ENTRADA)["folio"] == 2
    assert dict(preparar_comprobante(2))["Registrado por"] == "Carlos"
    assert [fila[-1] for fila in listar_entradas()] == ["Carlos", "Sin registrar"]
    print("2. La entrada guarda quien la ingreso: Carlos")

    assert procesar_salida(SALIDA)["folio"] == 3
    assert dict(preparar_comprobante_salida(3))["Registrado por"] == "Leo"
    assert [fila[-1] for fila in listar_salidas()] == ["Leo"]
    print("3. La salida guarda quien la registro: Leo")

    for procesar, formulario in ((procesar_entrada, ENTRADA), (procesar_salida, SALIDA)):
        resultado = procesar(formulario | {"responsable": "   "})
        assert not resultado["exito"] and "Falta completar: Quien" in resultado["mensaje"], resultado
        print("4. Sin nombre se rechaza:", resultado["mensaje"])
    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        main()
