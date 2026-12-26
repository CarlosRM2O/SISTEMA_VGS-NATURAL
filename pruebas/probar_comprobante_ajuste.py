"""Prueba del comprobante y del historial de ajustes. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_comprobante_ajuste

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import tempfile
from pathlib import Path

from Controlador.Controlador_ajuste import (
    listar_ajustes,
    preparar_comprobante_ajuste,
    procesar_ajuste,
)
from Controlador.Controlador_entrada import listar_entradas, procesar_entrada
from Controlador.Controlador_salida import listar_salidas, procesar_salida
from Modelo import database

PROTEINA = {
    "producto_id": None,
    "sku": "PROT-1KG",
    "nombre": "Proteína",
    "contenido_neto": "1",
    "tipo_item": "PRODUCTO_TERMINADO",
    "unidad_contenido": "kg",
    "cantidad": "10",
    "costo": "150.50",
    "responsable": "Carlos",
}
RESTA = {
    "producto_id": 1,
    "tipo_movimiento": "AJUSTE_NEGATIVO",
    "cantidad": "2",
    "motivo_notas": "2 frascos rotos",
}
SUMA = RESTA | {
    "tipo_movimiento": "AJUSTE_POSITIVO",
    "cantidad": "1",
    "motivo_notas": "Conteo físico",
}


def main():
    assert procesar_entrada(PROTEINA)["folio"] == 1
    assert procesar_ajuste(RESTA)["folio"] == 2
    assert procesar_salida({"producto_id": 1, "cantidad": "3", "responsable": "Leo"})["folio"] == 3
    assert procesar_ajuste(SUMA)["folio"] == 4

    comprobante = dict(preparar_comprobante_ajuste(2))
    for etiqueta, valor in comprobante.items():
        print(f"{etiqueta}: {valor}")
    assert comprobante["Cantidad del ajuste"] == "-2 pza"
    assert comprobante["Motivo"] == "2 frascos rotos"
    assert comprobante["Costo por unidad"] == "$150.50"
    assert comprobante["Valor del ajuste"] == "$301.00"
    assert comprobante["Stock anterior"] == "10 pza"
    assert comprobante["Stock actualizado"] == "8 pza"

    # Cada historial muestra solo sus movimientos.
    assert [(fila[0], fila[3], fila[4]) for fila in listar_ajustes()] == [
        (4, "+1 pza", "6 pza"),
        (2, "-2 pza", "8 pza"),
    ]
    assert [entrada[0] for entrada in listar_entradas()] == [1]
    assert [salida[0] for salida in listar_salidas()] == [3]
    print("Historial: 2 ajustes, el mas reciente primero, sin mezclar entradas ni salidas")

    try:
        preparar_comprobante_ajuste(3)
        raise AssertionError("Se mostro una salida como ajuste")
    except ValueError as error:
        print("Folio de una salida:", error)
    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
