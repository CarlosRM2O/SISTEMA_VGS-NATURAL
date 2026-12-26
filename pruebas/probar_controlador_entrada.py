"""Prueba del controlador de entradas. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_controlador_entrada

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import tempfile
from pathlib import Path

from Controlador.Controlador_entrada import procesar_entrada
from Modelo import database
from Modelo.Modelo_entrada import obtener_productos

NUEVO = {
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


def probar(titulo, cambios, debe_guardar, texto_esperado):
    # NUEVO | cambios copia NUEVO y reemplaza solo los campos indicados.
    resultado = procesar_entrada(NUEVO | cambios)
    assert resultado["exito"] == debe_guardar, resultado
    assert texto_esperado in resultado["mensaje"], resultado
    print(f"{titulo}: {resultado['mensaje']}")


def main():
    print("--- Deben guardarse ---")
    probar("Producto nuevo", {}, True, "folio 1")
    probar("Producto existente", {"producto_id": 1, "cantidad": "5"}, True, "folio 2")
    granel = {"sku": "MP-1", "nombre": "Cacao", "tipo_item": "MATERIA_PRIMA"}
    probar("Kilos con decimales", granel | {"cantidad": "2.5", "costo": "0"}, True, "folio 3")

    print("--- Deben rechazarse ---")
    otro = {"sku": "CREA-300", "nombre": "Creatina", "contenido_neto": "300", "unidad_contenido": "g"}
    probar("Nombre vacio", otro | {"nombre": "   "}, False, "Falta completar: Nombre")
    probar("Contenido sin numero", otro | {"contenido_neto": "300 g"}, False, "Contenido neto debe ser un numero")
    probar("Contenido cero", otro | {"contenido_neto": "0"}, False, "Contenido neto debe ser mayor")
    probar("Contenido sin unidad", otro | {"unidad_contenido": ""}, False, "Selecciona la unidad")
    probar("Contenido en cajas", otro | {"unidad_contenido": "caja"}, False, "Selecciona la unidad")
    probar("Cantidad vacia", otro | {"cantidad": ""}, False, "Falta completar: Cantidad")
    probar("Cantidad cero", otro | {"cantidad": "0"}, False, "mayor que cero")
    probar("Cantidad negativa", otro | {"cantidad": "-5"}, False, "mayor que cero")
    probar("Cantidad con letras", otro | {"cantidad": "diez"}, False, "debe ser un numero")
    probar("Media pieza", otro | {"cantidad": "2.5"}, False, "numero entero de pza")
    probar("Cantidad enorme", otro | {"cantidad": "9" * 30}, False, "demasiado grande")
    probar("Costo negativo", otro | {"costo": "-0.50"}, False, "no puede ser negativo")
    probar("Costo con comas", otro | {"costo": "1,500"}, False, "sin comas")
    probar("Costo con 3 decimales", otro | {"costo": "1.505"}, False, "maximo 2 decimales")
    probar("Fecha imposible", otro | {"fecha_caducidad": "31/02/2027"}, False, "DD/MM/AAAA")
    probar("SKU repetido", otro | {"sku": "prot-1kg"}, False, "ya pertenece")
    probar("Producto repetido", otro | {"nombre": "PROTEINA", "contenido_neto": "1.0", "unidad_contenido": "kg"}, False, "ya existe")
    probar("Producto inexistente", {"producto_id": 99}, False, "ya no esta disponible")

    # Ningun rechazo debe haber cambiado el inventario.
    stock = {producto[1]: producto[4] for producto in obtener_productos()}
    assert stock == {"PROT-1KG": 15000, "MP-1": 2500}, stock
    # Un producto terminado se cuenta por piezas; la materia prima, en su unidad.
    unidades = {producto[1]: (producto[3], producto[5]) for producto in obtener_productos()}
    assert unidades == {"PROT-1KG": ("1 kg", "pza"), "MP-1": ("1 kg", "kg")}, unidades
    print("El inventario solo tiene las tres entradas validas")
    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
