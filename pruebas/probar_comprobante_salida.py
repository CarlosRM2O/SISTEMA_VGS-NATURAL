"""Prueba del comprobante y del historial de salidas. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_comprobante_salida

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import tempfile
from pathlib import Path

from Controlador.Controlador_entrada import listar_entradas, procesar_entrada
from Controlador.Controlador_salida import (
    listar_salidas,
    preparar_comprobante_salida,
    procesar_salida,
)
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


def main():
    assert procesar_entrada(PROTEINA)["exito"]

    # El modulo de distribuidores aun no existe, asi que la prueba lo inserta directo.
    conexion = database.conector()
    conexion.execute("INSERT INTO distribuidores (nombre) VALUES ('Distribuidora Norte')")
    conexion.commit()
    conexion.close()

    venta = {"producto_id": 1, "cantidad": "4", "distribuidor_id": 1, "motivo_notas": "Pedido 7"}
    venta["responsable"] = "Leo"
    assert procesar_salida(venta)["folio"] == 2
    assert procesar_salida({"producto_id": 1, "cantidad": "1", "responsable": "Leo"})["folio"] == 3

    comprobante = dict(preparar_comprobante_salida(2))
    for etiqueta, valor in comprobante.items():
        print(f"{etiqueta}: {valor}")
    assert comprobante["Distribuidor"] == "Distribuidora Norte"
    assert comprobante["Cantidad de salida"] == "4 pza"
    assert comprobante["Costo promedio por unidad"] == "$150.50"
    assert comprobante["Costo total"] == "$602.00"
    assert comprobante["Stock actualizado"] == "6 pza"
    assert comprobante["Notas"] == "Pedido 7"
    assert dict(preparar_comprobante_salida(3))["Distribuidor"] == "Sin distribuidor"

    # Cada historial muestra solo sus movimientos.
    assert [salida[0] for salida in listar_salidas()] == [3, 2]
    assert [entrada[0] for entrada in listar_entradas()] == [1]
    print("Historial: 2 salidas, la mas reciente primero, sin mezclar entradas")

    try:
        preparar_comprobante_salida(1)
        raise AssertionError("Se mostro una entrada como salida")
    except ValueError as error:
        print("Folio de una entrada:", error)
    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
