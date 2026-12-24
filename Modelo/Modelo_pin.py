from Modelo.database import conector


def obtener_pin_hash():
    """Devuelve el hash del PIN configurado, o None si aun no existe."""
    conexion = conector()
    try:
        fila = conexion.execute(
            "SELECT pin_hash FROM configuracion WHERE id = 1"
        ).fetchone()
        return fila[0] if fila is not None else None
    finally:
        conexion.close()


def guardar_pin_hash(pin_hash):
    """Guarda o actualiza el hash del PIN unico en la tabla configuracion."""
    if not pin_hash or not isinstance(pin_hash, str):
        raise ValueError("El hash del PIN no puede estar vacio.")

    conexion = conector()
    try:
        conexion.execute("BEGIN IMMEDIATE")
        conexion.execute(
            "INSERT INTO configuracion (id, pin_hash) VALUES (1, ?) "
            "ON CONFLICT(id) DO UPDATE SET pin_hash = excluded.pin_hash",
            (pin_hash,),
        )
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
