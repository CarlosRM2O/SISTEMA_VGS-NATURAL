"""Prueba del controlador de ajustes. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_controlador_ajuste

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import tempfile
from pathlib import Path

from Controlador.Controlador_ajuste import TIPOS_AJUSTE, procesar_ajuste
from Controlador.Controlador_entrada import procesar_entrada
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
SUMAR = TIPOS_AJUSTE["Sumar al stock"]
RESTAR = TIPOS_AJUSTE["Restar del stock"]
AJUSTE = {
    "producto_id": 1,
    "tipo_movimiento": RESTAR,
    "cantidad": "2",
    "motivo_notas": "2 piezas rotas",
}


def probar(titulo, cambios, debe_guardar, texto_esperado):
    resultado = procesar_ajuste(AJUSTE | cambios)
    assert resultado["exito"] == debe_guardar, resultado
    assert texto_esperado in resultado["mensaje"], resultado
    print(f"{titulo}: {resultado['mensaje']}")


def main():
    assert procesar_entrada(PROTEINA)["exito"]
    assert procesar_entrada(CACAO)["exito"]

    print("--- Deben guardarse ---")
    probar("Restar piezas", {}, True, "folio 3")
    probar("Sumar piezas", {"tipo_movimiento": SUMAR, "cantidad": "1"}, True, "folio 4")
    probar("Restar kilos con decimales", {"producto_id": 2, "cantidad": "0.75"}, True, "folio 5")

    print("--- Deben rechazarse ---")
    probar("Sin producto", {"producto_id": None}, False, "Selecciona un producto")
    probar("Producto inexistente", {"producto_id": 99}, False, "ya no esta disponible")
    probar("Sin elegir sumar o restar", {"tipo_movimiento": None}, False, "suma o resta")
    probar("Tipo que no es ajuste", {"tipo_movimiento": "SALIDA"}, False, "suma o resta")
    probar("Cantidad vacia", {"cantidad": ""}, False, "Falta completar: Cantidad del ajuste")
    probar("Cantidad cero", {"cantidad": "0"}, False, "mayor que cero")
    probar("Cantidad negativa", {"cantidad": "-2"}, False, "mayor que cero")
    probar("Media pieza", {"cantidad": "1.5"}, False, "numero entero de pza")
    probar("Motivo vacio", {"motivo_notas": ""}, False, "Falta completar: Motivo")
    probar("Motivo con solo espacios", {"motivo_notas": "   "}, False, "Falta completar: Motivo")
    probar("Restar mas de lo que hay", {"cantidad": "10"}, False, "solo hay 9 pza")

    # Ningun rechazo debe haber cambiado el inventario.
    stock = {producto[1]: producto[4] for producto in obtener_productos()}
    assert stock == {"PROT-1KG": 9000, "MP-1": 1750}, stock
    print("El inventario solo refleja los tres ajustes validos")
    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
