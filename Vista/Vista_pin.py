import tkinter as tk
from tkinter import ttk

from Controlador.Controlador_pin import (
    LONGITUD_PIN,
    cambiar_pin,
    configurar_pin_inicial,
    tiene_pin_configurado,
    verificar_pin,
)


def _registrar_validador_pin(widget):
    """Permite escribir solo hasta 4 digitos numericos en los campos de PIN."""
    return widget.register(
        lambda texto: texto == "" or (texto.isdigit() and len(texto) <= LONGITUD_PIN)
    )


class VistaPin(ttk.Frame):
    """Pantalla de configuracion inicial o desbloqueo por PIN de 4 digitos."""

    def __init__(self, padre, al_desbloquear, modo=None):
        super().__init__(padre, padding=24)
        self.al_desbloquear = al_desbloquear
        self.modo = modo or ("desbloquear" if tiene_pin_configurado() else "configurar")

        self.pin_var = tk.StringVar()
        self.confirmacion_var = tk.StringVar()
        self._validador = _registrar_validador_pin(self)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self._construir_interfaz()

    def _construir_interfaz(self):
        tarjeta = ttk.Frame(self, padding=24)
        tarjeta.grid(row=0, column=0)

        ttk.Label(
            tarjeta,
            text="VGS-NATURAL",
            font=("Segoe UI", 16, "bold"),
        ).grid(row=0, column=0, pady=(0, 4))

        if self.modo == "configurar":
            subtitulo = "Primer inicio: crea un PIN numerico de 4 digitos"
            texto_boton = "Guardar PIN y entrar"
        else:
            subtitulo = "Ingresa tu PIN de 4 digitos para continuar"
            texto_boton = "Entrar"

        ttk.Label(tarjeta, text=subtitulo).grid(row=1, column=0, pady=(0, 16))

        etiqueta_pin = "Nuevo PIN (4 digitos)" if self.modo == "configurar" else "PIN"
        ttk.Label(tarjeta, text=etiqueta_pin).grid(row=2, column=0, sticky="w")
        self.entrada_pin = ttk.Entry(
            tarjeta,
            textvariable=self.pin_var,
            show="•",
            justify="center",
            width=18,
            font=("Segoe UI", 13),
            validate="key",
            validatecommand=(self._validador, "%P"),
        )
        self.entrada_pin.grid(row=3, column=0, pady=(4, 10), sticky="ew")

        fila_siguiente = 4
        if self.modo == "configurar":
            ttk.Label(tarjeta, text="Confirmar PIN").grid(row=4, column=0, sticky="w")
            self.entrada_confirmacion = ttk.Entry(
                tarjeta,
                textvariable=self.confirmacion_var,
                show="•",
                justify="center",
                width=18,
                font=("Segoe UI", 13),
                validate="key",
                validatecommand=(self._validador, "%P"),
            )
            self.entrada_confirmacion.grid(row=5, column=0, pady=(4, 10), sticky="ew")
            self.entrada_confirmacion.bind("<Return>", lambda _e: self.enviar())
            self.entrada_pin.bind(
                "<Return>", lambda _e: self.entrada_confirmacion.focus_set()
            )
            fila_siguiente = 6
        else:
            self.entrada_pin.bind("<Return>", lambda _e: self.enviar())

        self.mensaje = ttk.Label(tarjeta, text="", wraplength=280, justify="center")
        self.mensaje.grid(row=fila_siguiente, column=0, pady=(4, 10))

        ttk.Button(tarjeta, text=texto_boton, command=self.enviar).grid(
            row=fila_siguiente + 1, column=0, sticky="ew"
        )

        self.after(50, self.entrada_pin.focus_set)

    def _mostrar_error(self, texto):
        self.mensaje.config(text=texto, foreground="#b3261e")

    def enviar(self):
        """Envia el PIN al controlador segun el modo activo."""
        if self.modo == "configurar":
            resultado = configurar_pin_inicial(
                self.pin_var.get(), self.confirmacion_var.get()
            )
        else:
            resultado = verificar_pin(self.pin_var.get())

        if resultado["exito"]:
            self.pin_var.set("")
            self.confirmacion_var.set("")
            self.al_desbloquear()
            return

        self._mostrar_error(resultado["mensaje"])
        self.pin_var.set("")
        self.confirmacion_var.set("")
        self.entrada_pin.focus_set()


class VistaConfiguracionPin(ttk.Frame):
    """Formulario de configuracion para cambiar el PIN unico de acceso."""

    def __init__(self, padre):
        super().__init__(padre, padding=16)
        self.pin_actual = tk.StringVar()
        self.pin_nuevo = tk.StringVar()
        self.confirmacion = tk.StringVar()
        self._validador = _registrar_validador_pin(self)

        self.columnconfigure(0, weight=1)
        self._construir_interfaz()

    def _construir_interfaz(self):
        marco = ttk.LabelFrame(self, text="Cambiar PIN de acceso", padding=16)
        marco.grid(row=0, column=0, sticky="nw")
        marco.columnconfigure(1, weight=1)

        self.entrada_actual = self._crear_campo(marco, 0, "PIN actual *", self.pin_actual)
        self.entrada_nuevo = self._crear_campo(
            marco, 1, "PIN nuevo (4 digitos) *", self.pin_nuevo
        )
        self.entrada_confirmacion = self._crear_campo(
            marco, 2, "Confirmar PIN nuevo *", self.confirmacion
        )
        self.entrada_confirmacion.bind("<Return>", lambda _e: self.guardar())

        self.mensaje = ttk.Label(marco, text="", wraplength=360)
        self.mensaje.grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 4))

        ttk.Button(marco, text="Actualizar PIN", command=self.guardar).grid(
            row=4, column=0, columnspan=2, sticky="e", pady=(8, 0)
        )

    def _crear_campo(self, marco, fila, etiqueta, variable):
        ttk.Label(marco, text=etiqueta).grid(
            row=fila, column=0, sticky="w", padx=(0, 12), pady=4
        )
        entrada = ttk.Entry(
            marco,
            textvariable=variable,
            show="•",
            width=18,
            validate="key",
            validatecommand=(self._validador, "%P"),
        )
        entrada.grid(row=fila, column=1, sticky="ew", pady=4)
        return entrada

    def limpiar(self):
        self.pin_actual.set("")
        self.pin_nuevo.set("")
        self.confirmacion.set("")

    def guardar(self):
        resultado = cambiar_pin(
            self.pin_actual.get(),
            self.pin_nuevo.get(),
            self.confirmacion.get(),
        )
        color = "#1b7f3b" if resultado["exito"] else "#b3261e"
        self.mensaje.config(text=resultado["mensaje"], foreground=color)
        if resultado["exito"]:
            self.limpiar()
            self.entrada_actual.focus_set()
