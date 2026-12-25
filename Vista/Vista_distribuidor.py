#Pantalla de gestión de distribuidores y ventana de historial de salidas filtrable por fechas, 
#hechas con tkinder custom
import tkinter as tk
from tkinter import messagebox, ttk

import customtkinter as ctk

from Controlador.Controlador_distribuidor import (
    cambiar_estado_distribuidor,
    consultar_salidas_distribuidor,
    crear_distribuidor,
    editar_distribuidor,
    listar_distribuidores,
    obtener_distribuidor,
)
from Vista.Vista_salida import VentanaComprobanteSalida

COLOR_EXITO = "#1b7f3b"
COLOR_ERROR = "#b3261e"
COLOR_NEUTRO = "#4b5563"


class VistaDistribuidor(ctk.CTkFrame):
    """Pantalla CRUD y soft-delete de distribuidores construida con CustomTkinter."""

    def __init__(self, padre):
        ctk.set_appearance_mode("light")
        super().__init__(padre, fg_color="transparent")

        self.distribuidor_id_actual = None
        self.distribuidores = {}

        self.busqueda_var = tk.StringVar()
        self.mostrar_inactivos_var = tk.BooleanVar(value=False)
        self.nombre_var = tk.StringVar()
        self.contacto_var = tk.StringVar()
        self.telefono_var = tk.StringVar()
        self.notas_var = tk.StringVar()

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._crear_barra_superior()
        self._crear_tabla()
        self._crear_barra_acciones()
        self._crear_formulario()
        self.actualizar_lista()

    def _crear_barra_superior(self):
        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        barra.columnconfigure(1, weight=1)

        ctk.CTkLabel(
            barra,
            text="Directorio de Distribuidores",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=(0, 12))

        entrada_busqueda = ctk.CTkEntry(
            barra,
            textvariable=self.busqueda_var,
            placeholder_text="Buscar por nombre, contacto o teléfono...",
            height=30,
        )
        entrada_busqueda.grid(row=0, column=1, sticky="ew", padx=(0, 10))
        self.busqueda_var.trace_add("write", lambda *_args: self.actualizar_lista())

        ctk.CTkCheckBox(
            barra,
            text="Mostrar inactivos",
            variable=self.mostrar_inactivos_var,
            command=self.actualizar_lista,
            checkbox_width=18,
            checkbox_height=18,
        ).grid(row=0, column=2, sticky="e")

    def _crear_tabla(self):
        contenedor = ctk.CTkFrame(self, corner_radius=8, border_width=1)
        contenedor.grid(row=1, column=0, sticky="nsew", pady=(0, 8))
        contenedor.columnconfigure(0, weight=1)
        contenedor.rowconfigure(0, weight=1)

        columnas = (
            ("Nombre", 210),
            ("Contacto", 150),
            ("Teléfono", 115),
            ("Estado", 85),
        )
        nombres = [nombre for nombre, _ in columnas]
        self.tabla = ttk.Treeview(
            contenedor, columns=nombres, show="headings", selectmode="browse", height=8
        )
        for nombre, ancho in columnas:
            self.tabla.heading(nombre, text=nombre)
            self.tabla.column(nombre, width=ancho, anchor="w")
        self.tabla.grid(row=0, column=0, sticky="nsew", padx=(6, 0), pady=6)

        barra_scroll = ttk.Scrollbar(
            contenedor, orient="vertical", command=self.tabla.yview
        )
        barra_scroll.grid(row=0, column=1, sticky="ns", padx=(0, 6), pady=6)
        self.tabla.configure(yscrollcommand=barra_scroll.set)

        self.tabla.bind("<<TreeviewSelect>>", lambda _e: self._al_seleccionar())
        self.tabla.bind("<Double-1>", lambda _e: self.abrir_historial())

    def _crear_barra_acciones(self):
        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        barra.columnconfigure(2, weight=1)

        ctk.CTkButton(
            barra,
            text="Nuevo distribuidor",
            command=self.limpiar_formulario,
            width=140,
            height=30,
        ).grid(row=0, column=0, padx=(0, 8))

        self.boton_historial = ctk.CTkButton(
            barra,
            text="Ver historial de salidas",
            command=self.abrir_historial,
            width=170,
            height=30,
            state="disabled",
        )
        self.boton_historial.grid(row=0, column=1, padx=(0, 8))

        self.boton_estado = ctk.CTkButton(
            barra,
            text="Desactivar",
            command=self.alternar_estado,
            width=120,
            height=30,
            fg_color="#b3261e",
            hover_color="#8c1d18",
            state="disabled",
        )
        self.boton_estado.grid(row=0, column=3, sticky="e")

    def _crear_formulario(self):
        tarjeta = ctk.CTkFrame(self, corner_radius=8, border_width=1)
        tarjeta.grid(row=3, column=0, sticky="ew")
        tarjeta.columnconfigure(1, weight=1)
        tarjeta.columnconfigure(3, weight=1)

        self.titulo_formulario = ctk.CTkLabel(
            tarjeta,
            text="Nuevo distribuidor",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
        )
        self.titulo_formulario.grid(
            row=0, column=0, columnspan=4, sticky="w", padx=12, pady=(10, 6)
        )

        ctk.CTkLabel(tarjeta, text="Nombre *").grid(
            row=1, column=0, sticky="w", padx=(12, 6), pady=4
        )
        self.entrada_nombre = ctk.CTkEntry(
            tarjeta, textvariable=self.nombre_var, height=28
        )
        self.entrada_nombre.grid(row=1, column=1, sticky="ew", padx=(0, 12), pady=4)

        ctk.CTkLabel(tarjeta, text="Contacto").grid(
            row=1, column=2, sticky="w", padx=(4, 6), pady=4
        )
        ctk.CTkEntry(tarjeta, textvariable=self.contacto_var, height=28).grid(
            row=1, column=3, sticky="ew", padx=(0, 12), pady=4
        )

        ctk.CTkLabel(tarjeta, text="Teléfono").grid(
            row=2, column=0, sticky="w", padx=(12, 6), pady=4
        )
        ctk.CTkEntry(tarjeta, textvariable=self.telefono_var, height=28).grid(
            row=2, column=1, sticky="ew", padx=(0, 12), pady=4
        )

        ctk.CTkLabel(tarjeta, text="Notas").grid(
            row=2, column=2, sticky="w", padx=(4, 6), pady=4
        )
        ctk.CTkEntry(tarjeta, textvariable=self.notas_var, height=28).grid(
            row=2, column=3, sticky="ew", padx=(0, 12), pady=4
        )

        pie = ctk.CTkFrame(tarjeta, fg_color="transparent")
        pie.grid(row=3, column=0, columnspan=4, sticky="ew", padx=12, pady=(6, 10))
        pie.columnconfigure(0, weight=1)

        self.mensaje = ctk.CTkLabel(pie, text="", anchor="w", wraplength=440)
        self.mensaje.grid(row=0, column=0, sticky="w", padx=(0, 8))

        self.boton_guardar = ctk.CTkButton(
            pie,
            text="Guardar distribuidor",
            command=self.guardar,
            width=160,
            height=30,
        )
        self.boton_guardar.grid(row=0, column=1, sticky="e")

    def _mostrar_mensaje(self, texto, exito=True):
        color = COLOR_EXITO if exito else COLOR_ERROR
        self.mensaje.configure(text=texto, text_color=color)

    def _actualizar_botones_seleccion(self):
        if self.distribuidor_id_actual is None:
            self.boton_historial.configure(state="disabled")
            self.boton_estado.configure(
                state="disabled",
                text="Desactivar",
                fg_color="#b3261e",
                hover_color="#8c1d18",
            )
            return

        dist = self.distribuidores.get(self.distribuidor_id_actual)
        self.boton_historial.configure(state="normal")
        if dist and dist["activo"]:
            self.boton_estado.configure(
                state="normal",
                text="Desactivar",
                fg_color="#b3261e",
                hover_color="#8c1d18",
            )
        else:
            self.boton_estado.configure(
                state="normal",
                text="Reactivar",
                fg_color="#1b7f3b",
                hover_color="#14632d",
            )

    def actualizar_lista(self):
        """Recarga la tabla aplicando el buscador y el filtro de inactivos."""
        seleccion_previa = self.distribuidor_id_actual
        for item in self.tabla.get_children():
            self.tabla.delete(item)

        filas = listar_distribuidores(
            incluir_inactivos=self.mostrar_inactivos_var.get(),
            busqueda=self.busqueda_var.get(),
        )
        self.distribuidores = {dist["id"]: dist for dist in filas}

        for dist in filas:
            estado = "Activo" if dist["activo"] else "Inactivo"
            self.tabla.insert(
                "",
                "end",
                iid=str(dist["id"]),
                values=(
                    dist["nombre"],
                    dist["contacto"] or "",
                    dist["telefono"] or "",
                    estado,
                ),
            )

        if seleccion_previa in self.distribuidores:
            self.tabla.selection_set(str(seleccion_previa))
            self._actualizar_botones_seleccion()
        elif seleccion_previa is not None:
            self.limpiar_formulario(limpiar_mensaje=False)

    def _al_seleccionar(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        dist_id = int(seleccion[0])
        dist = obtener_distribuidor(dist_id)
        if dist is None:
            return

        self.distribuidor_id_actual = dist["id"]
        self.nombre_var.set(dist["nombre"])
        self.contacto_var.set(dist["contacto"] or "")
        self.telefono_var.set(dist["telefono"] or "")
        self.notas_var.set(dist["notas"] or "")

        self.titulo_formulario.configure(text=f"Editando: {dist['nombre']}")
        self.boton_guardar.configure(text="Guardar cambios")
        self._actualizar_botones_seleccion()

    def limpiar_formulario(self, limpiar_mensaje=True):
        """Prepara el formulario para registrar un distribuidor nuevo."""
        self.distribuidor_id_actual = None
        for item in self.tabla.selection():
            self.tabla.selection_remove(item)

        self.nombre_var.set("")
        self.contacto_var.set("")
        self.telefono_var.set("")
        self.notas_var.set("")
        self.titulo_formulario.configure(text="Nuevo distribuidor")
        self.boton_guardar.configure(text="Guardar distribuidor")
        if limpiar_mensaje:
            self.mensaje.configure(text="")
        self._actualizar_botones_seleccion()
        self.entrada_nombre.focus_set()

    def _leer_formulario(self):
        return {
            "nombre": self.nombre_var.get(),
            "contacto": self.contacto_var.get(),
            "telefono": self.telefono_var.get(),
            "notas": self.notas_var.get(),
        }

    def guardar(self):
        datos = self._leer_formulario()
        if self.distribuidor_id_actual is None:
            resultado = crear_distribuidor(datos)
        else:
            resultado = editar_distribuidor(self.distribuidor_id_actual, datos)

        self._mostrar_mensaje(resultado["mensaje"], resultado["exito"])
        if resultado["exito"]:
            self.limpiar_formulario(limpiar_mensaje=False)
            self.actualizar_lista()

    def alternar_estado(self):
        if self.distribuidor_id_actual is None:
            return
        dist = self.distribuidores.get(self.distribuidor_id_actual)
        if dist is None:
            return

        nuevo_estado = not bool(dist["activo"])
        if not nuevo_estado:
            confirmado = messagebox.askyesno(
                "Desactivar distribuidor",
                f"¿Deseas desactivar a '{dist['nombre']}'?\n\n"
                "Dejará de aparecer en Salidas, pero su historial se conservará intacto.",
            )
            if not confirmado:
                return

        resultado = cambiar_estado_distribuidor(dist["id"], activo=nuevo_estado)
        self._mostrar_mensaje(resultado["mensaje"], resultado["exito"])
        if resultado["exito"]:
            self.actualizar_lista()

    def abrir_historial(self):
        if self.distribuidor_id_actual is None:
            return
        dist = obtener_distribuidor(self.distribuidor_id_actual)
        if dist is not None:
            VentanaHistorialDistribuidor(self, dist)


class VentanaHistorialDistribuidor(ctk.CTkToplevel):
    """Muestra las salidas de un distribuidor filtrables por rango de fechas."""

    COLUMNAS = (
        ("Folio", 60),
        ("Fecha y hora", 130),
        ("Producto", 220),
        ("Cantidad", 100),
        ("Costo promedio", 115),
        ("Costo total", 110),
    )

    def __init__(self, padre, distribuidor):
        super().__init__(padre)
        self.distribuidor = distribuidor
        self.title(f"Historial de salidas — {distribuidor['nombre']}")
        self.geometry("790x460")
        self.minsize(700, 380)

        self.desde_var = tk.StringVar()
        self.hasta_var = tk.StringVar()

        contenedor = ctk.CTkFrame(self, fg_color="transparent")
        contenedor.pack(fill="both", expand=True, padx=16, pady=16)
        contenedor.columnconfigure(0, weight=1)
        contenedor.rowconfigure(2, weight=1)

        self._crear_encabezado(contenedor)
        self._crear_filtros(contenedor)
        self._crear_tabla(contenedor)
        self._crear_pie(contenedor)

        self.consultar()
        self.after(50, self.lift)

    def _crear_encabezado(self, contenedor):
        estado = "Activo" if self.distribuidor["activo"] else "Inactivo"
        ctk.CTkLabel(
            contenedor,
            text=f"Salidas de: {self.distribuidor['nombre']} ({estado})",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

    def _crear_filtros(self, contenedor):
        marco = ctk.CTkFrame(contenedor, fg_color="transparent")
        marco.grid(row=1, column=0, sticky="ew", pady=(0, 8))

        ctk.CTkLabel(marco, text="Desde (DD/MM/AAAA):").pack(side="left", padx=(0, 6))
        entrada_desde = ctk.CTkEntry(
            marco, textvariable=self.desde_var, width=115, height=28
        )
        entrada_desde.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(marco, text="Hasta (DD/MM/AAAA):").pack(side="left", padx=(0, 6))
        entrada_hasta = ctk.CTkEntry(
            marco, textvariable=self.hasta_var, width=115, height=28
        )
        entrada_hasta.pack(side="left", padx=(0, 12))

        ctk.CTkButton(marco, text="Filtrar", command=self.consultar, width=85, height=28).pack(
            side="left", padx=(0, 6)
        )
        ctk.CTkButton(
            marco,
            text="Limpiar",
            command=self.limpiar_filtros,
            width=85,
            height=28,
            fg_color="#6b7280",
            hover_color="#4b5563",
        ).pack(side="left")

        entrada_desde.bind("<Return>", lambda _e: self.consultar())
        entrada_hasta.bind("<Return>", lambda _e: self.consultar())

    def _crear_tabla(self, contenedor):
        marco = ctk.CTkFrame(contenedor, corner_radius=8, border_width=1)
        marco.grid(row=2, column=0, sticky="nsew", pady=(0, 8))
        marco.columnconfigure(0, weight=1)
        marco.rowconfigure(0, weight=1)

        nombres = [nombre for nombre, _ in self.COLUMNAS]
        self.tabla = ttk.Treeview(marco, columns=nombres, show="headings", height=12)
        for nombre, ancho in self.COLUMNAS:
            self.tabla.heading(nombre, text=nombre)
            self.tabla.column(nombre, width=ancho)
        self.tabla.grid(row=0, column=0, sticky="nsew", padx=(6, 0), pady=6)

        barra = ttk.Scrollbar(marco, orient="vertical", command=self.tabla.yview)
        barra.grid(row=0, column=1, sticky="ns", padx=(0, 6), pady=6)
        self.tabla.configure(yscrollcommand=barra.set)
        self.tabla.bind("<Double-1>", lambda _e: self.ver_comprobante())

    def _crear_pie(self, contenedor):
        pie = ctk.CTkFrame(contenedor, fg_color="transparent")
        pie.grid(row=3, column=0, sticky="ew")
        pie.columnconfigure(0, weight=1)

        self.resumen = ctk.CTkLabel(pie, text="", anchor="w")
        self.resumen.grid(row=0, column=0, sticky="w")

        botones = ctk.CTkFrame(pie, fg_color="transparent")
        botones.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            botones,
            text="Ver comprobante",
            command=self.ver_comprobante,
            width=130,
            height=28,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            botones,
            text="Cerrar",
            command=self.destroy,
            width=85,
            height=28,
            fg_color="#6b7280",
            hover_color="#4b5563",
        ).pack(side="left")

    def limpiar_filtros(self):
        self.desde_var.set("")
        self.hasta_var.set("")
        self.consultar()

    def consultar(self):
        for item in self.tabla.get_children():
            self.tabla.delete(item)

        resultado = consultar_salidas_distribuidor(
            self.distribuidor["id"],
            fecha_desde=self.desde_var.get(),
            fecha_hasta=self.hasta_var.get(),
        )
        if not resultado["exito"]:
            self.resumen.configure(text=resultado["mensaje"], text_color=COLOR_ERROR)
            return

        for fila in resultado["filas"]:
            self.tabla.insert("", "end", iid=str(fila[0]), values=fila)

        texto = f"{resultado['total_ventas']} salida(s) — Costo acumulado: {resultado['total_costo']}"
        self.resumen.configure(text=texto, text_color=COLOR_NEUTRO)

    def ver_comprobante(self):
        seleccion = self.tabla.selection()
        if seleccion:
            VentanaComprobanteSalida(self, int(seleccion[0]))
