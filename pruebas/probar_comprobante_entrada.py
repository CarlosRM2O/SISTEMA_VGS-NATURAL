"""Prueba del comprobante y del historial. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_comprobante_entrada

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import tempfile
from pathlib import Path

from Controlador.Controlador_entrada import listar_entradas, preparar_comprobante, procesar_entrada
from Modelo import database

CACAO = {
    "producto_id": None,
    "sku": "MP-1",
    "nombre": "Cacao",
    "contenido_neto": "1",
    "tipo_item": "MATERIA_PRIMA",
    "unidad_contenido": "kg",
    "cantidad": "10.5",
    "costo": "1500.50",
    "responsable": "Carlos",
    "lote": "L-01",
    "fecha_caducidad": "31/12/2027",
}


def main():
    assert procesar_entrada(CACAO)["exito"]
    assert procesar_entrada(CACAO | {"producto_id": 1, "cantidad": "0.333", "costo": "0.05", "lote": ""})["exito"]

    comprobante = dict(preparar_comprobante(1))
    for etiqueta, valor in comprobante.items():
        print(f"{etiqueta}: {valor}")
    assert comprobante["Cantidad de entrada"] == "10.5 kg"
    assert comprobante["Total"] == "$15,755.25"
    assert comprobante["Stock anterior"] == "0 kg"
    assert comprobante["Stock actualizado"] == "10.5 kg"
    assert comprobante["Caducidad"] == "31/12/2027"

    # 0.333 x $0.05 = $0.01665, que se redondea a $0.02. Sin lote ni caducidad.
    segundo = dict(preparar_comprobante(2))
    assert segundo["Total"] == "$0.02"
    assert segundo["Stock actualizado"] == "10.833 kg"
    assert "Lote" not in segundo

    historial = listar_entradas()
    assert [entrada[0] for entrada in historial] == [2, 1]
    print("Historial: 2 entradas, la mas reciente primero")

    try:
        preparar_comprobante(99)
        raise AssertionError("Se acepto un folio inexistente")
    except ValueError as error:
        print("Folio inexistente:", error)
    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
