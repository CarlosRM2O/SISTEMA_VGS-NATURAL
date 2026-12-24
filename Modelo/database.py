import mysql.connector

def conector():

    conexion = mysql.connector.connected(
        host="localhost",
        user="root",
        password="",
        database="sistema_vgs-natural",
        port=3306
    )

    return conexion 