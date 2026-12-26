import tkinter as tk
from tkinter import messagebox, ttk

from Controlador.Controlador_entrada import (
    UNIDADES,
    listar_entradas,
    listar_productos,
    preparar_comprobante,
    procesar_entrada,
)

# Lo que ve el usuario -> lo que guarda la base de datos.
TIPOS_ITEM = {
    "Producto terminado": "PRODUCTO_TERMINADO",
    "Materia prima": "MATERIA_PRIMA",
    "Empaque o insumo": "EMPAQUE_INSUMO",
}


class VistaEntrada(ttk.Frame):
    """Formulario para registrar entradas. Solo muestra y recoge datos; no valida."""

    def __init__(self, ventana):
        super().__init__(ventana, padding=16)
        self.productos = {}
        # Un StringVar guarda el texto de un campo: get() lo lee y set() lo cambia.
        self.modo = tk.StringVar(value="existente")
        self.producto = tk.StringVar()
        self.tipo_item = tk.StringVar()
        self.unidad_contenido = tk.StringVar()
        # Campos de texto libre. La clave es el nombre que espera el controlador.
        self.campos = {}

        self.crear_selector()
        self.crear_marco_existente()
        self.crear_marco_nuevo()
        self.crear_marco_entrada()
        self.crear_pie()
        self.columnconfigure(0, weight=1)

        self.limpiar()
        self.actualizar_productos()
        if not self.productos:
            self.modo.set("nuevo")
        self.cambiar_modo()

    def crear_selector(self):
        """Crea los botones para elegir entre producto existente y nuevo."""
        marco = ttk.Frame(self)
        marco.grid(row=0, column=0, sticky="w", pady=(0, 8))
        for texto, valor in (("Producto existente", "existente"), ("Producto nuevo", "nuevo")):
            # command recibe la funcion SIN parentesis: Tkinter la llama al hacer clic.
            ttk.Radiobutton(
                marco, text=texto, value=valor, variable=self.modo, command=self.cambiar_modo
            ).pack(side="left", padx=(0, 16))

    def crear_marco_existente(self):
        self.marco_existente = ttk.LabelFrame(self, text="Producto", padding=12)
        self.marco_existente.grid(row=1, column=0, sticky="ew")
        self.marco_existente.columnconfigure(0, weight=1)
        self.lista_productos = ttk.Combobox(
            self.marco_existente, textvariable=self.producto, state="readonly", width=56
        )
        self.lista_productos.grid(row=0, column=0, sticky="ew")

    def crear_marco_nuevo(self):
        self.marco_nuevo = ttk.LabelFrame(self, text="Producto nuevo", padding=12)
        self.marco_nuevo.grid(row=1, column=0, sticky="ew")
        self.marco_nuevo.columnconfigure(1, weight=1)
        self.crear_campo(self.marco_nuevo, 0, "SKU o código *", "sku")
        self.crear_campo(self.marco_nuevo, 1, "Nombre del producto *", "nombre")
        self.crear_campo(self.marco_nuevo, 2, "Contenido neto *", "contenido_neto")
        # La unidad va en la columna 2, a la derecha del numero.
        ttk.Combobox(
            self.marco_nuevo,
            textvariable=self.unidad_contenido,
            values=UNIDADES,
            state="readonly",
            width=8,
        ).grid(row=2, column=2, padx=(8, 0))
        self.crear_lista(self.marco_nuevo, 3, "Tipo *", self.tipo_item, list(TIPOS_ITEM))

    def crear_marco_entrada(self):
        marco = ttk.LabelFrame(self, text="Datos de la entrada", padding=12)
        marco.grid(row=2, column=0, sticky="ew", pady=12)
        marco.columnconfigure(1, weight=1)
        self.crear_campo(marco, 0, "Cantidad de entrada *", "cantidad")
        self.crear_campo(marco, 1, "Costo por unidad ($) *", "costo")
        self.crear_campo(marco, 2, "Quién ingresa la entrada *", "responsable")
        self.crear_campo(marco, 3, "Lote", "lote")
        self.crear_campo(marco, 4, "Caducidad (DD/MM/AAAA)", "fecha_caducidad")
        self.crear_campo(marco, 5, "Notas", "motivo_notas")

    def crear_pie(self):
        """Crea el mensaje de resultado y los botones."""
        self.mensaje = ttk.Label(self, wraplength=440)
        self.mensaje.grid(row=3, column=0, sticky="w")
        marco = ttk.Frame(self)
        marco.grid(row=4, column=0, sticky="e", pady=(12, 0))
        self.boton_historial = ttk.Button(marco, text="Ver historial", command=self.abrir_historial)
        self.boton_historial.pack(side="left", padx=(0, 8))
        self.boton = ttk.Button(marco, text="Registrar entrada", command=self.registrar)
        self.boton.pack(side="left")

    def crear_campo(self, marco, fila, etiqueta, clave):
        """Crea una etiqueta con su cuadro de texto y lo guarda en self.campos."""
        self.campos[clave] = tk.StringVar()
        ttk.Label(marco, text=etiqueta).grid(row=fila, column=0, sticky="w", padx=(0, 12), pady=3)
        ttk.Entry(marco, textvariable=self.campos[clave]).grid(row=fila, column=1, sticky="ew", pady=3)

    def crear_lista(self, marco, fila, etiqueta, variable, valores):
        """Crea una etiqueta con una lista desplegable."""
        ttk.Label(marco, text=etiqueta).grid(row=fila, column=0, sticky="w", padx=(0, 12), pady=3)
        ttk.Combobox(marco, textvariable=variable, values=valores, state="readonly").grid(
            row=fila, column=1, sticky="ew", pady=3
        )

    def cambiar_modo(self):
        """Muestra solo el marco que corresponde a la opcion elegida."""
        self.mensaje.config(text="")
        if self.modo.get() == "nuevo":
            self.marco_existente.grid_remove()
            self.marco_nuevo.grid()
        else:
            self.marco_nuevo.grid_remove()
            self.marco_existente.grid()

    def actualizar_productos(self):
        """Vuelve a pedir los productos al controlador para mostrar el stock actual."""
        elegido = self.productos.get(self.producto.get())
        self.productos = listar_productos()
        self.lista_productos.config(values=list(self.productos))
        # El texto incluye el stock y pudo cambiar: se vuelve a elegir el producto por su id.
        textos = [texto for texto, producto_id in self.productos.items() if producto_id == elegido]
        self.producto.set(textos[0] if textos else "")

    def limpiar(self):
        """Vacia el formulario para capturar otra entrada."""
        for variable in self.campos.values():
            variable.set("")
        self.producto.set("")
        self.tipo_item.set("Producto terminado")
        self.unidad_contenido.set("kg")

    def leer_formulario(self):
        """Reune los textos de la ventana en el diccionario que espera el controlador."""
        formulario = {clave: variable.get() for clave, variable in self.campos.items()}
        formulario["producto_id"] = None
        if self.modo.get() == "existente":
            formulario["producto_id"] = self.productos[self.producto.get()]
        else:
            formulario["tipo_item"] = TIPOS_ITEM[self.tipo_item.get()]
            formulario["unidad_contenido"] = self.unidad_contenido.get()
        return formulario

    def mostrar_mensaje(self, texto, exito):
        self.mensaje.config(text=texto, foreground="#1b7f3b" if exito else "#b3261e")

    def registrar(self):
        """Se ejecuta al hacer clic en el boton."""
        if self.modo.get() == "existente" and not self.producto.get():
            self.mostrar_mensaje("Selecciona un producto de la lista.", exito=False)
            return

        resultado = procesar_entrada(self.leer_formulario())
        if resultado["exito"]:
            self.limpiar()
            self.actualizar_productos()
        self.mostrar_mensaje(resultado["mensaje"], resultado["exito"])
        if resultado["exito"]:
            VentanaComprobante(self, resultado["folio"])

    def abrir_historial(self):
        VentanaHistorial(self)


class VentanaComprobante(tk.Toplevel):
    """Muestra el comprobante de una entrada en una ventana aparte.

    Las salidas heredan de esta clase y solo cambian el titulo y los datos.
    """

    TITULO = "Comprobante de entrada"

    def __init__(self, padre, folio):
        super().__init__(padre)
        self.title(f"{self.TITULO} {folio}")
        self.resizable(False, False)
        marco = ttk.Frame(self, padding=20)
        marco.pack(fill="both", expand=True)

        ttk.Label(marco, text="VGS-NATURAL", font=("Segoe UI", 14, "bold")).grid(
            row=0, column=0, columnspan=2
        )
        ttk.Label(marco, text=self.TITULO).grid(
            row=1, column=0, columnspan=2, pady=(0, 12)
        )
        # enumerate() da el numero de fila junto con cada par (etiqueta, valor).
        for fila, (etiqueta, valor) in enumerate(self.obtener_lineas(folio), start=2):
            ttk.Label(marco, text=etiqueta).grid(row=fila, column=0, sticky="nw", padx=(0, 24), pady=2)
            ttk.Label(marco, text=valor, wraplength=260).grid(row=fila, column=1, sticky="w", pady=2)

        boton = ttk.Button(marco, text="Cerrar", command=self.destroy)
        boton.grid(row=fila + 1, column=0, columnspan=2, pady=(16, 0))
        # Enter o Escape tambien cierran la ventana.
        self.bind("<Return>", lambda evento: self.destroy())
        self.bind("<Escape>", lambda evento: self.destroy())
        boton.focus_set()

    def obtener_lineas(self, folio):
        return preparar_comprobante(folio)


class VentanaHistorial(tk.Toplevel):
    """Lista todas las entradas. No permite editarlas ni borrarlas.

    Las salidas heredan de esta clase y cambian titulo, columnas y datos.
    """

    TITULO = "Historial de entradas"
    COMPROBANTE = VentanaComprobante
    COLUMNAS = (
        ("Folio", 60),
        ("Fecha y hora", 130),
        ("Producto", 240),
        ("Cantidad", 110),
        ("Costo por unidad", 120),
        ("Total", 110),
        ("Registrado por", 130),
    )

    def __init__(self, padre):
        super().__init__(padre)
        self.title(self.TITULO)
        marco = ttk.Frame(self, padding=16)
        marco.pack(fill="both", expand=True)
        marco.rowconfigure(0, weight=1)
        marco.columnconfigure(0, weight=1)

        nombres = [nombre for nombre, _ in self.COLUMNAS]
        self.tabla = ttk.Treeview(marco, columns=nombres, show="headings", height=14)
        for nombre, ancho in self.COLUMNAS:
            self.tabla.heading(nombre, text=nombre)
            self.tabla.column(nombre, width=ancho)
        self.tabla.grid(row=0, column=0, sticky="nsew")

        barra = ttk.Scrollbar(marco, orient="vertical", command=self.tabla.yview)
        barra.grid(row=0, column=1, sticky="ns")
        self.tabla.config(yscrollcommand=barra.set)

        for movimiento in self.obtener_filas():
            # El folio identifica la fila, para saber cual selecciono el usuario.
            self.tabla.insert("", "end", iid=str(movimiento[0]), values=movimiento)

        self.boton = ttk.Button(marco, text="Ver comprobante", command=self.ver_comprobante)
        self.boton.grid(row=1, column=0, columnspan=2, sticky="e", pady=(12, 0))
        self.tabla.bind("<Double-1>", lambda evento: self.ver_comprobante())

    def obtener_filas(self):
        return listar_entradas()

    def ver_comprobante(self):
        seleccion = self.tabla.selection()
        if seleccion:
            self.COMPROBANTE(self, int(seleccion[0]))


def mostrar_error(tipo, error, traza):
    """Tkinter la llama si un clic provoca un error que nadie atrapo."""
    messagebox.showerror("VGS-NATURAL", f"Ocurrio un error:\n{error}")


def abrir_ventana():
    """Crea la ventana y espera los clics del usuario hasta que la cierre."""
    ventana = tk.Tk()
    ventana.title("VGS-NATURAL - Entrada de productos")
    ventana.resizable(False, False)
    ventana.report_callback_exception = mostrar_error
    VistaEntrada(ventana).pack(fill="both", expand=True)
    ventana.mainloop()
