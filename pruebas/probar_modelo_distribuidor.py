"""Prueba del modelo de distribuidores. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_modelo_distribuidor

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import tempfile
from pathlib import Path

from Modelo import database
from Modelo.Modelo_distribuidor import (
    actualizar_distribuidor,
    cambiar_estado_distribuidor,
    crear_distribuidor,
    obtener_distribuidor,
    obtener_distribuidores,
    obtener_salidas_por_distribuidor,
)
from Modelo.Modelo_entrada import registrar_entrada
from Modelo.Modelo_salida import obtener_distribuidores as obtener_distribuidores_salida
from Modelo.Modelo_salida import registrar_salida

PROTEINA = {
    "sku": "PROT-1KG",
    "nombre": "Proteina",
    "contenido_neto": "1 kg",
    "tipo_item": "PRODUCTO_TERMINADO",
    "unidad_medida": "frasco",
}


def fijar_fecha_movimiento(folio, fecha_hora):
    """Ajusta la fecha en la base temporal para probar filtros por rango."""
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
    id_norte = crear_distribuidor(
        {
            "nombre": "Distribuidora Norte",
            "contacto": "Ana Lopez",
            "telefono": "555-100-2000",
            "notas": "Entrega los lunes",
        }
    )
    id_sur = crear_distribuidor({"nombre": "Comercializadora Sur"})

    activos = obtener_distribuidores()
    assert [d["nombre"] for d in activos] == ["Comercializadora Sur", "Distribuidora Norte"]
    print("1. Crear y listar distribuidores activos:", [d["nombre"] for d in activos])

    actualizar_distribuidor(
        id_sur,
        {
            "nombre": "Comercializadora Sur SA",
            "contacto": "Luis Perez",
            "telefono": "555-300-4000",
            "notas": "Pago contra entrega",
        },
    )
    sur = obtener_distribuidor(id_sur)
    assert sur["nombre"] == "Comercializadora Sur SA"
    assert sur["contacto"] == "Luis Perez"
    assert sur["activo"] == 1
    print("2. Actualizar distribuidor:", sur["nombre"], "-", sur["contacto"])

    # Registrar salidas para probar historial y conservacion tras soft-delete.
    registrar_entrada({"cantidad_mil": 20000, "costo_unitario_cent": 10000}, producto_nuevo=PROTEINA)
    folio_1 = registrar_salida(1, {"cantidad_mil": 2000, "distribuidor_id": id_norte})
    folio_2 = registrar_salida(1, {"cantidad_mil": 3000, "distribuidor_id": id_norte})
    folio_3 = registrar_salida(1, {"cantidad_mil": 1000, "distribuidor_id": id_sur})
    fijar_fecha_movimiento(folio_1, "2026-12-10 09:00:00")
    fijar_fecha_movimiento(folio_2, "2026-12-20 15:30:00")
    fijar_fecha_movimiento(folio_3, "2026-12-20 16:00:00")

    # Soft-delete: sale de los activos y del selector de salidas, pero sigue en la BD.
    cambiar_estado_distribuidor(id_norte, activo=0)
    assert [d["id"] for d in obtener_distribuidores()] == [id_sur]
    assert obtener_distribuidores_salida() == [(id_sur, "Comercializadora Sur SA")]
    assert len(obtener_distribuidores(incluir_inactivos=True)) == 2
    assert obtener_distribuidor(id_norte)["activo"] == 0
    print("3. Soft-delete: desactivado en catalogo y oculto en Salidas")

    # El historial de salidas del distribuidor desactivado sigue intacto y filtrable.
    todas = obtener_salidas_por_distribuidor(id_norte)
    assert [s["folio"] for s in todas] == [folio_2, folio_1]
    assert todas[0]["distribuidor"] == "Distribuidora Norte"

    solo_primera = obtener_salidas_por_distribuidor(
        id_norte, fecha_desde="2026-12-01", fecha_hasta="2026-12-15"
    )
    assert [s["folio"] for s in solo_primera] == [folio_1]

    solo_segunda = obtener_salidas_por_distribuidor(id_norte, fecha_desde="2026-12-20")
    assert [s["folio"] for s in solo_segunda] == [folio_2]

    sin_resultados = obtener_salidas_por_distribuidor(
        id_norte, fecha_desde="2026-12-21", fecha_hasta="2026-12-31"
    )
    assert sin_resultados == []
    print("4. Historial de salidas filtrado por rango de fechas OK")

    # Reactivacion.
    cambiar_estado_distribuidor(id_norte, activo=1)
    assert len(obtener_distribuidores()) == 2
    print("5. Reactivacion OK")

    # Id inexistente lanza ValueError.
    for accion in (
        lambda: actualizar_distribuidor(999, {"nombre": "Fantasma"}),
        lambda: cambiar_estado_distribuidor(999, activo=0),
    ):
        try:
            accion()
            raise AssertionError("No fallo con un distribuidor inexistente")
        except ValueError:
            pass
    print("6. Distribuidor inexistente rechazado")
    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
