"""Prueba del controlador de distribuidores. Ejecutar desde la carpeta del proyecto:

    python -m pruebas.probar_controlador_distribuidor

Usa una base de datos temporal, asi que no toca el inventario real.
"""

import tempfile
from pathlib import Path

from Controlador.Controlador_distribuidor import (
    cambiar_estado_distribuidor,
    consultar_salidas_distribuidor,
    crear_distribuidor,
    editar_distribuidor,
    listar_distribuidores,
)
from Controlador.Controlador_entrada import procesar_entrada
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
    "responsable": "Carlos",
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
    # 1. Crear valido y rechazar nombre vacio.
    vacio = crear_distribuidor({"nombre": "   "})
    assert not vacio["exito"] and "Falta completar" in vacio["mensaje"], vacio

    res_norte = crear_distribuidor(
        {
            "nombre": "  Distribución   Norte  ",
            "contacto": "Ana",
            "telefono": "555-1234",
            "notas": "",
        }
    )
    assert res_norte["exito"] and res_norte["id"] == 1, res_norte
    print("1. Crear distribuidor y limpiar espacios:", res_norte["mensaje"])

    # 2. Duplicado sin acentos / mayusculas debe rechazarse.
    dup = crear_distribuidor({"nombre": "distribucion norte"})
    assert not dup["exito"] and "ya existe" in dup["mensaje"], dup
    print("2. Duplicado sin acentos rechazado:", dup["mensaje"])

    # 3. Editar el mismo distribuidor sin chocar consigo mismo.
    edit_ok = editar_distribuidor(
        1,
        {
            "nombre": "Distribución Norte SA",
            "contacto": "Ana García",
            "telefono": "555-9999",
            "notas": "Entregas lunes y jueves",
        },
    )
    assert edit_ok["exito"], edit_ok

    res_sur = crear_distribuidor({"nombre": "Sur Express", "contacto": "Carlos"})
    assert res_sur["exito"], res_sur

    # Editar para poner el nombre de otro distribuidor debe fallar.
    edit_dup = editar_distribuidor(2, {"nombre": "DISTRIBUCION NORTE SA"})
    assert not edit_dup["exito"] and "ya existe" in edit_dup["mensaje"], edit_dup
    print("3. Edicion y validacion de duplicado al editar OK")

    # 4. Busqueda sin acentos en nombre / contacto.
    encontrados = listar_distribuidores(busqueda="garcia")
    assert [d["id"] for d in encontrados] == [1], encontrados
    print("4. Busqueda insensible a acentos OK")

    # 5. Soft-delete: avisa que existe inactivo si intentan duplicarlo; permite reactivar.
    desact = cambiar_estado_distribuidor(2, activo=False)
    assert desact["exito"] and "desactivado" in desact["mensaje"], desact
    assert [d["id"] for d in listar_distribuidores()] == [1]
    assert len(listar_distribuidores(incluir_inactivos=True)) == 2

    dup_inactivo = crear_distribuidor({"nombre": "sur express"})
    assert not dup_inactivo["exito"] and "inactivo" in dup_inactivo["mensaje"], dup_inactivo

    react = cambiar_estado_distribuidor(2, activo=True)
    assert react["exito"] and "reactivado" in react["mensaje"], react
    print("5. Soft-delete, aviso de inactivo y reactivacion OK")

    # 6. Historial por distribuidor con filtro por rango de fechas.
    assert procesar_entrada(PROTEINA)["exito"]
    s1 = procesar_salida({"producto_id": 1, "cantidad": "2", "responsable": "Leo", "distribuidor_id": 1})
    s2 = procesar_salida({"producto_id": 1, "cantidad": "3", "responsable": "Leo", "distribuidor_id": 1})
    assert s1["exito"] and s2["exito"]
    fijar_fecha_movimiento(s1["folio"], "2026-12-05 10:00:00")
    fijar_fecha_movimiento(s2["folio"], "2026-12-20 14:30:00")

    todas = consultar_salidas_distribuidor(1)
    assert todas["exito"] and todas["total_ventas"] == 2 and todas["total_costo"] == "$750.00", todas

    rango = consultar_salidas_distribuidor(1, "01/12/2026", "10/12/2026")
    assert rango["exito"] and rango["total_ventas"] == 1 and rango["total_costo"] == "$300.00", rango

    fecha_mala = consultar_salidas_distribuidor(1, "2026-12-01", "")
    assert not fecha_mala["exito"] and "DD/MM/AAAA" in fecha_mala["mensaje"], fecha_mala

    rango_invertido = consultar_salidas_distribuidor(1, "20/12/2026", "10/12/2026")
    assert not rango_invertido["exito"] and "no puede ser mayor" in rango_invertido["mensaje"], rango_invertido
    print("6. Historial de salidas y validacion de rango de fechas OK")
    print("Todas las pruebas pasaron")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as carpeta:
        database.CARPETA_DATOS = Path(carpeta)
        database.RUTA_BASE = Path(carpeta) / "prueba.db"
        database.crear_tablas()
        main()
