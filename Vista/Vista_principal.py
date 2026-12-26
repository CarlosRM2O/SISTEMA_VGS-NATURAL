import tkinter as tk
from tkinter import ttk

from Vista.Vista_ajuste import VistaAjuste
from Vista.Vista_distribuidor import VistaDistribuidor
from Vista.Vista_entrada import VistaEntrada, mostrar_error
from Vista.Vista_historial import VistaHistorial
from Vista.Vista_pin import VistaConfiguracionPin, VistaPin
from Vista.Vista_salida import VistaSalida

SECCIONES = (
    ("entradas", "Entradas"),
    ("salidas", "Salidas"),
    ("ajustes", "Ajustes"),
    ("productos", "Productos"),
    ("distribuidores", "Distribuidores"),
    ("proveedores", "Proveedores"),
    ("historial", "Historial / Kardex"),
    ("corte", "Corte Diario"),
    ("configuracion", "Configuración"),
)


class VistaPrincipal(ttk.Frame):
    """Ventana principal con barra superior, menu lateral y area de modulos."""

    def __init__(self, padre, al_bloquear):
        super().__init__(padre)
        self.al_bloquear = al_bloquear
        self.botones_menu = {}
        self.vistas = {}
        self.seccion_activa = None

        self._configurar_estilos()
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        self._crear_barra_superior()
        self._crear_menu_lateral()
        self._crear_area_contenido()
        self.mostrar_seccion("entradas")

    def _configurar_estilos(self):
        estilo = ttk.Style(self)
        estilo.configure("Nav.TButton", anchor="w", padding=(12, 8))
        estilo.configure(
            "NavActiva.TButton",
            anchor="w",
            padding=(12, 8),
            font=("Segoe UI", 9, "bold"),
        )

    def _crear_barra_superior(self):
        barra = ttk.Frame(self, padding=(16, 10))
        barra.grid(row=0, column=0, columnspan=2, sticky="ew")
        barra.columnconfigure(0, weight=1)

        ttk.Label(
            barra,
            text="VGS-NATURAL — Control de Inventario",
            font=("Segoe UI", 12, "bold"),
        ).grid(row=0, column=0, sticky="w")

        ttk.Button(
            barra,
            text="Bloquear pantalla",
            command=self.al_bloquear,
        ).grid(row=0, column=1, sticky="e")

        ttk.Separator(self, orient="horizontal").grid(
            row=0, column=0, columnspan=2, sticky="ews"
        )

    def _crear_menu_lateral(self):
        menu = ttk.Frame(self, padding=(10, 12))
        menu.grid(row=1, column=0, sticky="ns")

        for fila, (clave, titulo) in enumerate(SECCIONES):
            boton = ttk.Button(
                menu,
                text=titulo,
                width=20,
                style="Nav.TButton",
                command=lambda c=clave: self.mostrar_seccion(c),
            )
            boton.grid(row=fila, column=0, sticky="ew", pady=2)
            self.botones_menu[clave] = (boton, titulo)

    def _crear_area_contenido(self):
        contenedor_externo = ttk.Frame(self)
        contenedor_externo.grid(row=1, column=1, sticky="nsew")
        contenedor_externo.columnconfigure(1, weight=1)
        contenedor_externo.rowconfigure(0, weight=1)

        ttk.Separator(contenedor_externo, orient="vertical").grid(
            row=0, column=0, sticky="ns"
        )

        self.area_contenido = ttk.Frame(contenedor_externo, padding=12)
        self.area_contenido.grid(row=0, column=1, sticky="nsew")
        self.area_contenido.columnconfigure(0, weight=1)
        self.area_contenido.rowconfigure(0, weight=1)

    def _crear_placeholder(self, titulo):
        marco = ttk.Frame(self.area_contenido, padding=24)
        ttk.Label(marco, text=titulo, font=("Segoe UI", 14, "bold")).pack(
            anchor="w", pady=(0, 8)
        )
        ttk.Label(
            marco,
            text="Módulo en desarrollo — próximamente disponible.",
        ).pack(anchor="w")
        return marco

    def _obtener_vista(self, clave):
        if clave not in self.vistas:
            if clave == "entradas":
                self.vistas[clave] = VistaEntrada(self.area_contenido)
            elif clave == "salidas":
                self.vistas[clave] = VistaSalida(self.area_contenido)
            elif clave == "ajustes":
                self.vistas[clave] = VistaAjuste(self.area_contenido)
            elif clave == "distribuidores":
                self.vistas[clave] = VistaDistribuidor(self.area_contenido)
            elif clave == "historial":
                self.vistas[clave] = VistaHistorial(self.area_contenido)
            elif clave == "configuracion":
                self.vistas[clave] = VistaConfiguracionPin(self.area_contenido)
            else:
                titulo = dict(SECCIONES)[clave]
                self.vistas[clave] = self._crear_placeholder(titulo)
        return self.vistas[clave]

    def mostrar_seccion(self, clave):
        """Muestra la vista correspondiente a la seccion elegida."""
        if self.seccion_activa is not None:
            self.vistas[self.seccion_activa].grid_remove()

        vista = self._obtener_vista(clave)
        if clave in ("entradas", "salidas", "ajustes"):
            vista.actualizar_productos()
        elif clave == "distribuidores":
            vista.actualizar_lista()
        elif clave == "historial":
            vista.actualizar_vista()
        vista.grid(row=0, column=0, sticky="nsew")
        self.seccion_activa = clave

        for nombre_clave, (boton, titulo) in self.botones_menu.items():
            if nombre_clave == clave:
                boton.config(text=f"▸ {titulo}", style="NavActiva.TButton")
            else:
                boton.config(text=titulo, style="Nav.TButton")


class Aplicacion:
    """Gestiona la ventana raiz y la transicion entre bloqueo por PIN y menu principal."""

    def __init__(self):
        self.ventana = tk.Tk()
        self.ventana.title("VGS-NATURAL - Sistema de Inventario")
        self.ventana.geometry("880x580")
        self.ventana.minsize(780, 520)
        self.ventana.report_callback_exception = mostrar_error
        self.vista_actual = None

    def _cambiar_vista(self, nueva_vista):
        if self.vista_actual is not None:
            self.vista_actual.destroy()
        self.vista_actual = nueva_vista
        self.vista_actual.pack(fill="both", expand=True)

    def mostrar_pin(self):
        self._cambiar_vista(VistaPin(self.ventana, al_desbloquear=self.mostrar_principal))

    def mostrar_principal(self):
        self._cambiar_vista(VistaPrincipal(self.ventana, al_bloquear=self.mostrar_pin))

    def ejecutar(self):
        self.mostrar_pin()
        self.ventana.mainloop()


def abrir_aplicacion():
    """Inicia la aplicacion completa pasando primero por el acceso con PIN."""
    Aplicacion().ejecutar()
