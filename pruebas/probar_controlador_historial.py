"""Prueba del controlador de historial / kardex. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_controlador_historial

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import tempfile
from pathlib import Path

from Controlador.Controlador_ajuste import procesar_ajuste
from Controlador.Controlador_distribuidor import (
    cambiar_estado_distribuidor,
    crear_distribuidor,
)
from Controlador.Controlador_entrada import procesar_entrada
from Controlador.Controlador_historial import (
    OPCION_TODOS,
    SIN_DISTRIBUIDOR,
    consultar_historial,
    listar_distribuidores_filtro,
    listar_productos_filtro,
)
from Controlador.Controlador_salida import procesar_salida
from Modelo import database

PROTEINA = {
    "producto_id": None,
    "sku": "PROT-1KG",
    "nombre": "Proteína",
    "contenido_neto": "1",
    "tipo_item": "PRODUCTO_TERMINADO",
    "unidad_contenido": "kg",
    "cantidad": "10",
    "costo": "150.00",
    "motivo_notas": "Produccion lote 1",
}

CACAO = {
    "producto_id": None,
    "sku": "MP-CACAO",
    "nombre": "Cacao",
    "contenido_neto": "1",
    "tipo_item": "MATERIA_PRIMA",
    "unidad_contenido": "kg",
    "cantidad": "5.5",
    "costo": "80.00",
}


def fijar_fecha_movimiento(folio, fecha_hora):
    conexion = database.conector()
    try:
        conexion.execute(
            "UPDATE movimientos SET fecha_hora = ? WHERE folio = ?",
            (fecha_hora, folio),
        )
        conexion.commit()
    finally:
        conexion.close()


def main():
    d1 = crear_distribuidor({"nombre": "Distribución Norte"})
    d2 = crear_distribuidor({"nombre": "Sur Express"})
    assert d1["exito"] and d2["exito"]

    e1 = procesar_entrada(PROTEINA)
    e2 = procesar_entrada(CACAO)
    s1 = procesar_salida(
        {"producto_id": 1, "cantidad": "2", "distribuidor_id": d1["id"], "motivo_notas": "Venta"}
    )
    a1 = procesar_ajuste(
        {
            "producto_id": 1,
            "tipo_movimiento": "AJUSTE_POSITIVO",
            "cantidad": "1",
            "motivo_notas": "Conteo fisico",
        }
    )
    a2 = procesar_ajuste(
        {
            "producto_id": 2,
            "tipo_movimiento": "AJUSTE_NEGATIVO",
            "cantidad": "0.5",
            "motivo_notas": "Merma",
        }
    )
    assert all(r["exito"] for r in (e1, e2, s1, a1, a2))

    fijar_fecha_movimiento(e1["folio"], "2026-12-01 08:15:00")
    fijar_fecha_movimiento(e2["folio"], "2026-12-05 09:30:00")
    fijar_fecha_movimiento(s1["folio"], "2026-12-10 14:45:00")
    fijar_fecha_movimiento(a1["folio"], "2026-12-15 16:00:00")
    fijar_fecha_movimiento(a2["folio"], "2026-12-20 18:20:00")

    # 1. Consulta general y formato de columnas.
    res = consultar_historial()
    assert res["exito"] and res["total"] == 5, res
    assert [fila[0] for fila in res["filas"]] == [
        a2["folio"],
        a1["folio"],
        s1["folio"],
        e2["folio"],
        e1["folio"],
    ]
    assert res["tipos_por_folio"][e1["folio"]] == "ENTRADA"
    assert res["tipos_por_folio"][s1["folio"]] == "SALIDA"
    assert res["tipos_por_folio"][a1["folio"]] == "AJUSTE_POSITIVO"
    assert res["tipos_por_folio"][a2["folio"]] == "AJUSTE_NEGATIVO"

    fila_ajuste_neg = res["filas"][0]
    assert fila_ajuste_neg == (
        a2["folio"],
        "20/12/2026 18:20",
        "Ajuste -",
        "Cacao 1 kg",
        "-0.5 kg",
        "5.5 kg",
        "5 kg",
        SIN_DISTRIBUIDOR,
        "Merma",
    ), fila_ajuste_neg

    fila_salida = res["filas"][2]
    assert fila_salida == (
        s1["folio"],
        "10/12/2026 14:45",
        "Salida",
        "Proteína 1 kg",
        "-2 pza",
        "10 pza",
        "8 pza",
        "Distribución Norte",
        "Venta",
    ), fila_salida
    print("1. Consulta general y formato de kardex OK")

    # 2. Filtros combinados (fecha + tipo + producto + distribuidor).
    filtrado = consultar_historial(
        fecha_desde="01/12/2026",
        fecha_hasta="15/12/2026",
        tipo_movimiento="SALIDA",
        producto_id=1,
        distribuidor_id=d1["id"],
    )
    assert filtrado["exito"] and filtrado["total"] == 1, filtrado
    assert filtrado["filas"][0][0] == s1["folio"]
    print("2. Filtros combinados desde controlador OK")

    # 3. Validaciones de fechas y tipo invalido.
    fecha_mala = consultar_historial(fecha_desde="2026-12-01")
    assert not fecha_mala["exito"] and "DD/MM/AAAA" in fecha_mala["mensaje"], fecha_mala

    rango_invertido = consultar_historial(
        fecha_desde="20/12/2026", fecha_hasta="10/12/2026"
    )
    assert not rango_invertido["exito"] and "no puede ser mayor" in rango_invertido["mensaje"], rango_invertido

    tipo_malo = consultar_historial(tipo_movimiento="TRASPASO")
    assert not tipo_malo["exito"] and "no es valido" in tipo_malo["mensaje"], tipo_malo
    print("3. Validacion de fechas y tipo invalido OK")

    # 4. Listas de filtros con opcion 'Todos' y etiqueta '(inactivo)'.
    assert cambiar_estado_distribuidor(d2["id"], activo=False)["exito"]
    dists = listar_distribuidores_filtro()
    assert dists[OPCION_TODOS] is None
    assert dists["Distribución Norte"] == d1["id"]
    assert dists["Sur Express (inactivo)"] == d2["id"]

    prods = listar_productos_filtro()
    assert prods[OPCION_TODOS] is None
    assert prods["PROT-1KG - Proteína 1 kg"] == 1
    assert prods["MP-CACAO - Cacao 1 kg"] == 2
    print("4. Listas de filtros (Todos + inactivos) OK")
    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
