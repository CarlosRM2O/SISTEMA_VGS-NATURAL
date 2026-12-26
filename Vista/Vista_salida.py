import tkinter as tk
from tkinter import ttk

from Controlador.Controlador_salida import (
    SIN_DISTRIBUIDOR,
    listar_distribuidores,
    listar_productos_vendibles,
    listar_salidas,
    preparar_comprobante_salida,
    procesar_salida,
)
from Vista.Vista_entrada import VentanaComprobante, VentanaHistorial


class VistaSalida(ttk.Frame):
    """Formulario para registrar ventas. Solo muestra y recoge datos; no valida."""

    def __init__(self, padre):
        super().__init__(padre, padding=16)
        self.productos = {}
        self.distribuidores = []
        self.producto = tk.StringVar()
        self.cantidad = tk.StringVar()
        self.responsable = tk.StringVar()
        self.notas = tk.StringVar()

        self.crear_marco_venta()
        self.crear_pie()
        self.columnconfigure(0, weight=1)
        self.actualizar_productos()

    def crear_marco_venta(self):
        marco = ttk.LabelFrame(self, text="Datos de la venta", padding=12)
        marco.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        marco.columnconfigure(1, weight=1)

        self.lista_productos = ttk.Combobox(marco, textvariable=self.producto, state="readonly")
        self.lista_distribuidores = ttk.Combobox(marco, state="readonly")
        campos = (
            ("Producto *", self.lista_productos),
            ("Distribuidor", self.lista_distribuidores),
            ("Cantidad de salida *", ttk.Entry(marco, textvariable=self.cantidad)),
            ("Quién registra la salida *", ttk.Entry(marco, textvariable=self.responsable)),
            ("Notas", ttk.Entry(marco, textvariable=self.notas)),
        )
        for fila, (etiqueta, campo) in enumerate(campos):
            ttk.Label(marco, text=etiqueta).grid(row=fila, column=0, sticky="w", padx=(0, 12), pady=3)
            campo.grid(row=fila, column=1, sticky="ew", pady=3)

    def crear_pie(self):
        """Crea el mensaje de resultado y los botones."""
        self.mensaje = ttk.Label(self, wraplength=440)
        self.mensaje.grid(row=1, column=0, sticky="w")
        marco = ttk.Frame(self)
        marco.grid(row=2, column=0, sticky="e", pady=(12, 0))
        self.boton_historial = ttk.Button(marco, text="Ver historial", command=self.abrir_historial)
        self.boton_historial.pack(side="left", padx=(0, 8))
        self.boton = ttk.Button(marco, text="Registrar salida", command=self.registrar)
        self.boton.pack(side="left")

    def actualizar_productos(self):
        """Vuelve a pedir productos y distribuidores, sin perder lo que estaba elegido."""
        elegido = self.productos.get(self.producto.get())
        self.productos = listar_productos_vendibles()
        self.lista_productos.config(values=list(self.productos))
        # El texto incluye el stock y pudo cambiar: se vuelve a elegir el producto por su id.
        textos = [texto for texto, producto_id in self.productos.items() if producto_id == elegido]
        self.producto.set(textos[0] if textos else "")

        distribuidor_id = self.obtener_distribuidor_id()
        self.distribuidores = listar_distribuidores()
        nombres = [nombre for _, nombre in self.distribuidores]
        self.lista_distribuidores.config(values=[SIN_DISTRIBUIDOR] + nombres)
        ids = [None] + [identificador for identificador, _ in self.distribuidores]
        self.lista_distribuidores.current(ids.index(distribuidor_id) if distribuidor_id in ids else 0)

    def obtener_distribuidor_id(self):
        """Devuelve el id del distribuidor elegido, o None si no hay ninguno."""
        # current() da la posicion elegida: 0 es "Sin distribuidor" y -1 es nada.
        posicion = self.lista_distribuidores.current()
        return self.distribuidores[posicion - 1][0] if posicion > 0 else None

    def limpiar(self):
        """Vacia el formulario para capturar otra venta."""
        self.producto.set("")
        self.cantidad.set("")
        self.responsable.set("")
        self.notas.set("")
        self.lista_distribuidores.current(0)

    def registrar(self):
        """Se ejecuta al hacer clic en el boton."""
        resultado = procesar_salida(
            {
                # get() devuelve None si no se eligio producto; el controlador avisa.
                "producto_id": self.productos.get(self.producto.get()),
                "distribuidor_id": self.obtener_distribuidor_id(),
                "cantidad": self.cantidad.get(),
                "responsable": self.responsable.get(),
                "motivo_notas": self.notas.get(),
            }
        )
        if resultado["exito"]:
            self.limpiar()
            self.actualizar_productos()
        color = "#1b7f3b" if resultado["exito"] else "#b3261e"
        self.mensaje.config(text=resultado["mensaje"], foreground=color)
        if resultado["exito"]:
            VentanaComprobanteSalida(self, resultado["folio"])

    def abrir_historial(self):
        VentanaHistorialSalidas(self)


class VentanaComprobanteSalida(VentanaComprobante):
    """Comprobante de una venta. Hereda la ventana de entradas y cambia los datos."""

    TITULO = "Comprobante de salida"

    def obtener_lineas(self, folio):
        return preparar_comprobante_salida(folio)


class VentanaHistorialSalidas(VentanaHistorial):
    """Lista todas las ventas. No permite editarlas ni borrarlas."""

    TITULO = "Historial de salidas"
    COMPROBANTE = VentanaComprobanteSalida
    COLUMNAS = (
        ("Folio", 60),
        ("Fecha y hora", 130),
        ("Producto", 220),
        ("Distribuidor", 160),
        ("Cantidad", 100),
        ("Costo promedio", 120),
        ("Costo total", 110),
        ("Registrado por", 130),
    )

    def obtener_filas(self):
        return listar_salidas()
