"""Prueba del modelo de historial / kardex. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_modelo_historial

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import tempfile
from pathlib import Path

from Modelo import (
    Modelo_ajuste,
    Modelo_distribuidor,
    Modelo_entrada,
    Modelo_historial,
    Modelo_salida,
    database,
)

PROTEINA = {
    "sku": "PROT-1KG",
    "nombre": "Proteina",
    "contenido_neto": "1 kg",
    "tipo_item": "PRODUCTO_TERMINADO",
    "unidad_medida": "pza",
}

CACAO = {
    "sku": "MP-CACAO",
    "nombre": "Cacao en polvo",
    "contenido_neto": "1 kg",
    "tipo_item": "MATERIA_PRIMA",
    "unidad_medida": "kg",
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


def desactivar_producto(producto_id):
    conexion = database.conector()
    try:
        conexion.execute(
            "UPDATE productos SET activo = 0 WHERE id = ?",
            (producto_id,),
        )
        conexion.commit()
    finally:
        conexion.close()


def main():
    # Preparar productos, distribuidores y movimientos de los 4 tipos.
    dist_norte = Modelo_distribuidor.crear_distribuidor({"nombre": "Distribucion Norte"})
    dist_sur = Modelo_distribuidor.crear_distribuidor({"nombre": "Sur Express"})

    f1 = Modelo_entrada.registrar_entrada(
        {"cantidad_mil": 10000, "costo_unitario_cent": 15000, "motivo_notas": "Lote inicial"},
        producto_nuevo=PROTEINA,
    )
    f2 = Modelo_entrada.registrar_entrada(
        {"cantidad_mil": 5500, "costo_unitario_cent": 8000},
        producto_nuevo=CACAO,
    )
    f3 = Modelo_salida.registrar_salida(
        1,
        {"cantidad_mil": 2000, "distribuidor_id": dist_norte, "motivo_notas": "Pedido A"},
    )
    f4 = Modelo_salida.registrar_salida(
        1,
        {"cantidad_mil": 1000, "distribuidor_id": None},
    )
    f5 = Modelo_ajuste.registrar_ajuste(
        1,
        {"tipo_movimiento": "AJUSTE_POSITIVO", "cantidad_mil": 3000, "motivo_notas": "Conteo fisico"},
    )
    f6 = Modelo_ajuste.registrar_ajuste(
        2,
        {"tipo_movimiento": "AJUSTE_NEGATIVO", "cantidad_mil": 500, "motivo_notas": "Merma"},
    )

    fijar_fecha_movimiento(f1, "2026-12-01 09:00:00")
    fijar_fecha_movimiento(f2, "2026-12-05 10:00:00")
    fijar_fecha_movimiento(f3, "2026-12-10 11:30:00")
    fijar_fecha_movimiento(f4, "2026-12-15 12:00:00")
    fijar_fecha_movimiento(f5, "2026-12-20 15:00:00")
    fijar_fecha_movimiento(f6, "2026-12-25 18:45:00")

    # 1. Sin filtros devuelve todos en orden descendente por folio.
    todos = Modelo_historial.obtener_movimientos()
    assert [m["folio"] for m in todos] == [f6, f5, f4, f3, f2, f1], todos
    assert todos[3]["distribuidor"] == "Distribucion Norte"
    assert todos[2]["distribuidor"] is None
    print("1. Consulta general (folio DESC y LEFT JOIN distribuidor) OK")

    # 2. Filtro por tipo de movimiento.
    assert [m["folio"] for m in Modelo_historial.obtener_movimientos(tipo_movimiento="ENTRADA")] == [f2, f1]
    assert [m["folio"] for m in Modelo_historial.obtener_movimientos(tipo_movimiento="SALIDA")] == [f4, f3]
    assert [m["folio"] for m in Modelo_historial.obtener_movimientos(tipo_movimiento="AJUSTE_POSITIVO")] == [f5]
    assert [m["folio"] for m in Modelo_historial.obtener_movimientos(tipo_movimiento="AJUSTE_NEGATIVO")] == [f6]
    print("2. Filtro por tipo de movimiento OK")

    # 3. Filtro por producto.
    assert [m["folio"] for m in Modelo_historial.obtener_movimientos(producto_id=2)] == [f6, f2]
    assert [m["folio"] for m in Modelo_historial.obtener_movimientos(producto_id=1)] == [f5, f4, f3, f1]
    print("3. Filtro por producto OK")

    # 4. Filtro por distribuidor.
    assert [m["folio"] for m in Modelo_historial.obtener_movimientos(distribuidor_id=dist_norte)] == [f3]
    assert Modelo_historial.obtener_movimientos(distribuidor_id=dist_sur) == []
    print("4. Filtro por distribuidor OK")

    # 5. Filtro por rango de fechas (incluyente en ambos extremos).
    por_fecha = Modelo_historial.obtener_movimientos(
        fecha_desde="2026-12-05", fecha_hasta="2026-12-20"
    )
    assert [m["folio"] for m in por_fecha] == [f5, f4, f3, f2], por_fecha
    print("5. Filtro por rango de fechas incluyente OK")

    # 6. Filtros combinados.
    combinado = Modelo_historial.obtener_movimientos(
        fecha_desde="2026-12-01",
        fecha_hasta="2026-12-15",
        tipo_movimiento="SALIDA",
        producto_id=1,
        distribuidor_id=dist_norte,
    )
    assert [m["folio"] for m in combinado] == [f3], combinado
    print("6. Filtros combinados OK")

    # 7. Catalogos de filtro incluyen inactivos (activos primero).
    desactivar_producto(2)
    Modelo_distribuidor.cambiar_estado_distribuidor(dist_sur, activo=False)

    prods = Modelo_historial.obtener_productos_filtro()
    assert [(p["id"], p["activo"]) for p in prods] == [(1, 1), (2, 0)], prods

    dists = Modelo_historial.obtener_distribuidores_filtro()
    assert [(d["id"], d["activo"]) for d in dists] == [(dist_norte, 1), (dist_sur, 0)], dists
    print("7. Catalogos de filtro incluyen activos e inactivos OK")
    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
