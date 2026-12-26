import tkinter as tk
from tkinter import ttk

from Controlador.Controlador_ajuste import (
    TIPOS_AJUSTE,
    listar_ajustes,
    preparar_comprobante_ajuste,
    procesar_ajuste,
)
from Controlador.Controlador_entrada import listar_productos
from Vista.Vista_entrada import VentanaComprobante, VentanaHistorial


class VistaAjuste(ttk.Frame):
    """Formulario para corregir el stock. Solo muestra y recoge datos; no valida."""

    def __init__(self, padre):
        super().__init__(padre, padding=16)
        self.productos = {}
        self.producto = tk.StringVar()
        # Empieza vacio para que el usuario tenga que elegir entre sumar y restar.
        self.tipo = tk.StringVar()
        self.cantidad = tk.StringVar()
        self.motivo = tk.StringVar()

        self.crear_marco_ajuste()
        self.crear_pie()
        self.columnconfigure(0, weight=1)
        self.actualizar_productos()

    def crear_marco_ajuste(self):
        marco = ttk.LabelFrame(self, text="Datos del ajuste", padding=12)
        marco.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        marco.columnconfigure(1, weight=1)

        self.lista_productos = ttk.Combobox(marco, textvariable=self.producto, state="readonly")
        campos = (
            ("Producto *", self.lista_productos),
            ("Tipo de ajuste *", self.crear_opciones(marco)),
            ("Cantidad del ajuste *", ttk.Entry(marco, textvariable=self.cantidad)),
            ("Motivo *", ttk.Entry(marco, textvariable=self.motivo)),
        )
        for fila, (etiqueta, campo) in enumerate(campos):
            ttk.Label(marco, text=etiqueta).grid(row=fila, column=0, sticky="w", padx=(0, 12), pady=3)
            campo.grid(row=fila, column=1, sticky="ew", pady=3)

        ttk.Label(marco, text="Ejemplo: producto dañado o conteo físico.").grid(
            row=len(campos), column=1, sticky="w"
        )

    def crear_opciones(self, padre):
        """Crea un boton de opcion por cada tipo de ajuste."""
        opciones = ttk.Frame(padre)
        # Comparten self.tipo: al elegir uno, el otro se desmarca solo.
        for texto, tipo in TIPOS_AJUSTE.items():
            ttk.Radiobutton(opciones, text=texto, value=tipo, variable=self.tipo).pack(
                side="left", padx=(0, 16)
            )
        return opciones

    def crear_pie(self):
        """Crea el mensaje de resultado y los botones."""
        self.mensaje = ttk.Label(self, wraplength=440)
        self.mensaje.grid(row=1, column=0, sticky="w")
        marco = ttk.Frame(self)
        marco.grid(row=2, column=0, sticky="e", pady=(12, 0))
        self.boton_historial = ttk.Button(marco, text="Ver historial", command=self.abrir_historial)
        self.boton_historial.pack(side="left", padx=(0, 8))
        self.boton = ttk.Button(marco, text="Registrar ajuste", command=self.registrar)
        self.boton.pack(side="left")

    def actualizar_productos(self):
        """Vuelve a pedir los productos, sin perder el que estaba elegido."""
        elegido = self.productos.get(self.producto.get())
        # Incluye los productos sin stock: un ajuste puede sumarles.
        self.productos = listar_productos()
        self.lista_productos.config(values=list(self.productos))
        # El texto incluye el stock y pudo cambiar: se vuelve a elegir el producto por su id.
        textos = [texto for texto, producto_id in self.productos.items() if producto_id == elegido]
        self.producto.set(textos[0] if textos else "")

    def limpiar(self):
        """Vacia el formulario para capturar otro ajuste."""
        for variable in (self.producto, self.tipo, self.cantidad, self.motivo):
            variable.set("")

    def registrar(self):
        """Se ejecuta al hacer clic en el boton."""
        resultado = procesar_ajuste(
            {
                # get() devuelve None si no se eligio producto; el controlador avisa.
                "producto_id": self.productos.get(self.producto.get()),
                "tipo_movimiento": self.tipo.get(),
                "cantidad": self.cantidad.get(),
                "motivo_notas": self.motivo.get(),
            }
        )
        if resultado["exito"]:
            self.limpiar()
            self.actualizar_productos()
        color = "#1b7f3b" if resultado["exito"] else "#b3261e"
        self.mensaje.config(text=resultado["mensaje"], foreground=color)
        if resultado["exito"]:
            VentanaComprobanteAjuste(self, resultado["folio"])

    def abrir_historial(self):
        VentanaHistorialAjustes(self)


class VentanaComprobanteAjuste(VentanaComprobante):
    """Comprobante de un ajuste. Hereda la ventana de entradas y cambia los datos."""

    TITULO = "Comprobante de ajuste"

    def obtener_lineas(self, folio):
        return preparar_comprobante_ajuste(folio)


class VentanaHistorialAjustes(VentanaHistorial):
    """Lista todos los ajustes. No permite editarlos ni borrarlos."""

    TITULO = "Historial de ajustes"
    COMPROBANTE = VentanaComprobanteAjuste
    COLUMNAS = (
        ("Folio", 60),
        ("Fecha y hora", 130),
        ("Producto", 220),
        ("Ajuste", 100),
        ("Stock actualizado", 140),
        ("Motivo", 260),
    )

    def obtener_filas(self):
        return listar_ajustes()
