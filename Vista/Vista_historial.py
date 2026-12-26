import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

from Controlador.Controlador_historial import (
    OPCION_TODOS,
    TIPOS_MOVIMIENTO,
    consultar_historial,
    listar_distribuidores_filtro,
    listar_productos_filtro,
)
from Vista.Vista_ajuste import VentanaComprobanteAjuste
from Vista.Vista_entrada import VentanaComprobante
from Vista.Vista_salida import VentanaComprobanteSalida

COLOR_ERROR = "#b3261e"
COLOR_NEUTRO = "#4b5563"

COMPROBANTES_POR_TIPO = {
    "ENTRADA": VentanaComprobante,
    "SALIDA": VentanaComprobanteSalida,
    "AJUSTE_POSITIVO": VentanaComprobanteAjuste,
    "AJUSTE_NEGATIVO": VentanaComprobanteAjuste,
}


class VistaHistorial(ctk.CTkFrame):
    """Pantalla de Historial / Kardex unificado (solo lectura) con filtros combinables."""

    COLUMNAS = (
        ("Folio", 55, "center"),
        ("Fecha y hora", 120, "w"),
        ("Tipo", 80, "center"),
        ("Producto", 185, "w"),
        ("Cantidad", 90, "e"),
        ("Stock ant.", 85, "e"),
        ("Stock final", 85, "e"),
        ("Distribuidor", 130, "w"),
        ("Notas / Motivo", 180, "w"),
    )

    def __init__(self, padre):
        ctk.set_appearance_mode("light")
        super().__init__(padre, fg_color="transparent")

        self.productos = {OPCION_TODOS: None}
        self.distribuidores = {OPCION_TODOS: None}
        self.tipos_por_folio = {}

        self.desde_var = tk.StringVar()
        self.hasta_var = tk.StringVar()
        self.tipo_var = tk.StringVar(value=OPCION_TODOS)
        self.producto_var = tk.StringVar(value=OPCION_TODOS)
        self.distribuidor_var = tk.StringVar(value=OPCION_TODOS)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self._crear_encabezado()
        self._crear_filtros()
        self._crear_tabla()
        self._crear_pie()
        self.actualizar_vista()

    def _crear_encabezado(self):
        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        barra.columnconfigure(0, weight=1)

        ctk.CTkLabel(
            barra,
            text="Historial / Kardex de Movimientos",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            barra,
            text="Registro inmutable (solo consulta)",
            text_color=COLOR_NEUTRO,
            font=ctk.CTkFont(family="Segoe UI", size=11),
        ).grid(row=0, column=1, sticky="e")

    def _crear_filtros(self):
        tarjeta = ctk.CTkFrame(self, corner_radius=8, border_width=1)
        tarjeta.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        tarjeta.columnconfigure(1, weight=1)
        tarjeta.columnconfigure(3, weight=1)
        tarjeta.columnconfigure(5, weight=1)

        # Fila 0: Desde, Hasta y Tipo de movimiento.
        ctk.CTkLabel(tarjeta, text="Desde").grid(
            row=0, column=0, sticky="w", padx=(10, 4), pady=(8, 4)
        )
        entrada_desde = ctk.CTkEntry(
            tarjeta,
            textvariable=self.desde_var,
            placeholder_text="DD/MM/AAAA",
            height=28,
            width=110,
        )
        entrada_desde.grid(row=0, column=1, sticky="ew", padx=(0, 10), pady=(8, 4))

        ctk.CTkLabel(tarjeta, text="Hasta").grid(
            row=0, column=2, sticky="w", padx=(0, 4), pady=(8, 4)
        )
        entrada_hasta = ctk.CTkEntry(
            tarjeta,
            textvariable=self.hasta_var,
            placeholder_text="DD/MM/AAAA",
            height=28,
            width=110,
        )
        entrada_hasta.grid(row=0, column=3, sticky="ew", padx=(0, 10), pady=(8, 4))

        ctk.CTkLabel(tarjeta, text="Tipo").grid(
            row=0, column=4, sticky="w", padx=(0, 4), pady=(8, 4)
        )
        self.combo_tipo = ctk.CTkComboBox(
            tarjeta,
            values=list(TIPOS_MOVIMIENTO),
            variable=self.tipo_var,
            state="readonly",
            height=28,
            command=lambda _v: self.consultar(),
        )
        self.combo_tipo.grid(row=0, column=5, sticky="ew", padx=(0, 10), pady=(8, 4))

        # Fila 1: Producto, Distribuidor y botones Filtrar / Limpiar.
        ctk.CTkLabel(tarjeta, text="Producto").grid(
            row=1, column=0, sticky="w", padx=(10, 4), pady=(4, 8)
        )
        self.combo_producto = ctk.CTkComboBox(
            tarjeta,
            values=[OPCION_TODOS],
            variable=self.producto_var,
            state="readonly",
            height=28,
            command=lambda _v: self.consultar(),
        )
        self.combo_producto.grid(
            row=1, column=1, columnspan=2, sticky="ew", padx=(0, 10), pady=(4, 8)
        )

        ctk.CTkLabel(tarjeta, text="Distribuidor").grid(
            row=1, column=3, sticky="w", padx=(0, 4), pady=(4, 8)
        )
        self.combo_distribuidor = ctk.CTkComboBox(
            tarjeta,
            values=[OPCION_TODOS],
            variable=self.distribuidor_var,
            state="readonly",
            height=28,
            command=lambda _v: self.consultar(),
        )
        self.combo_distribuidor.grid(
            row=1, column=4, sticky="ew", padx=(0, 10), pady=(4, 8)
        )

        botones = ctk.CTkFrame(tarjeta, fg_color="transparent")
        botones.grid(row=1, column=5, sticky="e", padx=(0, 10), pady=(4, 8))

        ctk.CTkButton(
            botones,
            text="Filtrar",
            command=self.consultar,
            width=72,
            height=28,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            botones,
            text="Limpiar",
            command=self.limpiar_filtros,
            width=72,
            height=28,
            fg_color="#6b7280",
            hover_color="#4b5563",
        ).pack(side="left")

        entrada_desde.bind("<Return>", lambda _e: self.consultar())
        entrada_hasta.bind("<Return>", lambda _e: self.consultar())

    def _crear_tabla(self):
        contenedor = ctk.CTkFrame(self, corner_radius=8, border_width=1)
        contenedor.grid(row=2, column=0, sticky="nsew", pady=(0, 8))
        contenedor.columnconfigure(0, weight=1)
        contenedor.rowconfigure(0, weight=1)

        nombres = [nombre for nombre, _, _ in self.COLUMNAS]
        self.tabla = ttk.Treeview(
            contenedor, columns=nombres, show="headings", selectmode="browse", height=12
        )
        for nombre, ancho, alineacion in self.COLUMNAS:
            self.tabla.heading(nombre, text=nombre)
            self.tabla.column(nombre, width=ancho, minwidth=50, anchor=alineacion)
        self.tabla.grid(row=0, column=0, sticky="nsew", padx=(6, 0), pady=(6, 0))

        scroll_y = ttk.Scrollbar(
            contenedor, orient="vertical", command=self.tabla.yview
        )
        scroll_y.grid(row=0, column=1, sticky="ns", padx=(0, 6), pady=(6, 0))

        scroll_x = ttk.Scrollbar(
            contenedor, orient="horizontal", command=self.tabla.xview
        )
        scroll_x.grid(row=1, column=0, sticky="ew", padx=(6, 0), pady=(0, 6))

        self.tabla.configure(
            yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set
        )
        self.tabla.bind("<<TreeviewSelect>>", lambda _e: self._actualizar_boton())
        self.tabla.bind("<Double-1>", lambda _e: self.ver_comprobante())

    def _crear_pie(self):
        pie = ctk.CTkFrame(self, fg_color="transparent")
        pie.grid(row=3, column=0, sticky="ew")
        pie.columnconfigure(0, weight=1)

        self.resumen = ctk.CTkLabel(pie, text="", anchor="w")
        self.resumen.grid(row=0, column=0, sticky="w")

        self.boton_comprobante = ctk.CTkButton(
            pie,
            text="Ver comprobante",
            command=self.ver_comprobante,
            width=140,
            height=28,
            state="disabled",
        )
        self.boton_comprobante.grid(row=0, column=1, sticky="e")

    def _actualizar_boton(self):
        estado = "normal" if self.tabla.selection() else "disabled"
        self.boton_comprobante.configure(state=estado)

    def _restaurar_combo(self, combo, variable, opciones, id_previo):
        valores = list(opciones)
        combo.configure(values=valores)
        for etiqueta, valor_id in opciones.items():
            if valor_id == id_previo:
                variable.set(etiqueta)
                return
        variable.set(OPCION_TODOS)

    def actualizar_vista(self):
        """Recarga catalogos de filtros (conservando la seleccion) y refresca la tabla."""
        prod_id = self.productos.get(self.producto_var.get())
        dist_id = self.distribuidores.get(self.distribuidor_var.get())

        self.productos = listar_productos_filtro()
        self.distribuidores = listar_distribuidores_filtro()

        self._restaurar_combo(
            self.combo_producto, self.producto_var, self.productos, prod_id
        )
        self._restaurar_combo(
            self.combo_distribuidor, self.distribuidor_var, self.distribuidores, dist_id
        )
        self.consultar()

    def limpiar_filtros(self):
        """Restablece todos los filtros y muestra el historial completo."""
        self.desde_var.set("")
        self.hasta_var.set("")
        self.tipo_var.set(OPCION_TODOS)
        self.producto_var.set(OPCION_TODOS)
        self.distribuidor_var.set(OPCION_TODOS)
        self.consultar()

    def consultar(self):
        """Aplica los filtros actuales y actualiza las filas del kardex."""
        for item in self.tabla.get_children():
            self.tabla.delete(item)
        self.tipos_por_folio = {}
        self._actualizar_boton()

        resultado = consultar_historial(
            fecha_desde=self.desde_var.get(),
            fecha_hasta=self.hasta_var.get(),
            tipo_movimiento=TIPOS_MOVIMIENTO.get(self.tipo_var.get()),
            producto_id=self.productos.get(self.producto_var.get()),
            distribuidor_id=self.distribuidores.get(self.distribuidor_var.get()),
        )

        if not resultado["exito"]:
            self.resumen.configure(text=resultado["mensaje"], text_color=COLOR_ERROR)
            return

        self.tipos_por_folio = resultado["tipos_por_folio"]
        for fila in resultado["filas"]:
            self.tabla.insert("", "end", iid=str(fila[0]), values=fila)

        self.resumen.configure(text=resultado["mensaje"], text_color=COLOR_NEUTRO)

    def ver_comprobante(self):
        """Abre la ventana de comprobante correspondiente al movimiento seleccionado."""
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        folio = int(seleccion[0])
        tipo = self.tipos_por_folio.get(folio)
        ventana_comprobante = COMPROBANTES_POR_TIPO.get(tipo)
        if ventana_comprobante is not None:
            ventana_comprobante(self, folio)
