from Modelo.database import conector

conexion = conector()

if conexion.is_connected():
    print("Conexion exitosa con Mysql")
conexion.close()