"""Prueba del controlador de salidas. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_controlador_salida

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import tempfile
from pathlib import Path

from Controlador.Controlador_entrada import procesar_entrada
from Controlador.Controlador_salida import (
    listar_distribuidores,
    listar_productos_vendibles,
    procesar_salida,
)
from Modelo import database
from Modelo.Modelo_entrada import obtener_productos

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
CACAO = PROTEINA | {
    "sku": "MP-1",
    "nombre": "Cacao",
    "tipo_item": "MATERIA_PRIMA",
    "cantidad": "2.5",
}
VENTA = {"producto_id": 1, "cantidad": "4", "responsable": "Carlos"}


def crear_distribuidor(nombre):
    """El modulo de distribuidores aun no existe, asi que la prueba lo inserta directo."""
    conexion = database.conector()
    try:
        conexion.execute("INSERT INTO distribuidores (nombre) VALUES (?)", (nombre,))
        conexion.commit()
    finally:
        conexion.close()


def probar(titulo, cambios, debe_guardar, texto_esperado):
    resultado = procesar_salida(VENTA | cambios)
    assert resultado["exito"] == debe_guardar, resultado
    assert texto_esperado in resultado["mensaje"], resultado
    print(f"{titulo}: {resultado['mensaje']}")


def main():
    assert procesar_entrada(PROTEINA)["exito"]
    assert procesar_entrada(CACAO)["exito"]
    crear_distribuidor("Distribuidora Norte")
    assert listar_distribuidores() == [(1, "Distribuidora Norte")]

    print("--- Deben guardarse ---")
    probar("Venta sin distribuidor", {}, True, "folio 3")
    probar("Venta con distribuidor", {"cantidad": "1", "distribuidor_id": 1}, True, "folio 4")
    probar("Kilos con decimales", {"producto_id": 2, "cantidad": "0.75"}, True, "folio 5")

    print("--- Deben rechazarse ---")
    probar("Sin producto", {"producto_id": None}, False, "Selecciona un producto")
    probar("Producto inexistente", {"producto_id": 99}, False, "ya no esta disponible")
    probar("Cantidad vacia", {"cantidad": ""}, False, "Falta completar: Cantidad de salida")
    probar("Cantidad cero", {"cantidad": "0"}, False, "mayor que cero")
    probar("Cantidad negativa", {"cantidad": "-2"}, False, "mayor que cero")
    probar("Cantidad con letras", {"cantidad": "dos"}, False, "debe ser un numero")
    probar("Media pieza", {"cantidad": "1.5"}, False, "numero entero de pza")
    probar("Mas de lo que hay", {"cantidad": "6"}, False, "solo hay 5 pza")
    probar("Mas kilos de los que hay", {"producto_id": 2, "cantidad": "1.751"}, False, "solo hay 1.75 kg")
    probar("Distribuidor inexistente", {"distribuidor_id": 99}, False, "Revisa el distribuidor")

    # Ningun rechazo debe haber cambiado el inventario.
    stock = {producto[1]: producto[4] for producto in obtener_productos()}
    assert stock == {"PROT-1KG": 5000, "MP-1": 1750}, stock
    print("El inventario solo refleja las tres ventas validas")

    probar("Vender todo el stock", {"cantidad": "5"}, True, "folio 6")
    assert list(listar_productos_vendibles().values()) == [2]
    print("Un producto sin stock ya no aparece en la lista de venta")
    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
