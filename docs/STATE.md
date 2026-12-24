# STATE — Proyecto Inventario Fábrica de Suplementos

**Última actualización:** 2026-12-23  
**Fecha límite de entrega:** 2027-01-05  
**Fase actual:** Fase 1 — Acceso por PIN y Ventana Principal completados; siguiente: Catálogos / Salidas  
**Estado general:** En progreso (PIN con Argon2, Ventana Principal y Entradas base en `main`)

---

## 1. División de Responsabilidades

- **PM / MVP / Core Funcional y QA (Leo):** Definición de `PRD.md`, `STATE.md`, desglose de tareas para agentes, implementación/supervisión de flujos funcionales (movimientos, corte PDF, respaldos) y pruebas de aceptación.
- **Arquitectura y Base de Datos (Socio):** Definición de stack, `ARCHITECTURE.md`, esquema relacional de BD, capa de persistencia y empaquetado base.

---

## 2. Bloqueos y Puntos de Sincronización Activos

- [x] **BLOCKER-01:** Recibir `ARCHITECTURE.md` del socio (stack elegido para UI local Windows, motor de BD y librería de generación PDF). *Entregado el 2026-12-23; la librería de PDF se elegirá en el corte diario.*
- [x] **BLOCKER-02:** Validar que el esquema de BD del socio incluya (*revisado y validado en `Modelo/esquema.sql`*):
  - Tabla de configuración local con `pin_hash` único (sin tabla de usuarios/operadores en MVP).
  - `productos.tipo_item` (`PRODUCTO_TERMINADO`, `MATERIA_PRIMA`, `EMPAQUE_INSUMO`) y `unidad_medida`.
  - `movimientos.cantidad` con tipo decimal/numeric (para soportar materia prima en kg/g/L).
  - `movimientos.fecha_hora`, `stock_anterior`, `stock_resultante`, `lote` (opcional) y `fecha_caducidad` (opcional).
  - `movimientos.corte_id` nullable para agrupar movimientos ya cerrados en un corte.
- [x] **DECISIÓN-01:** Confirmar con el socio el método de empaquetado para Windows (ejecutable/instalador standalone sin dependencias manuales). *PyInstaller con SQLite.*
- [x] **PENDIENTE-01 (Leo):** Quitar de `PRD.md` la salida por consumo interno; las salidas son solo por venta.

---

## 3. Tablero de Tareas por Fase

### Fase 0: Alineación y Contratos (23 – 25 dic)
- [x] Definir alcance MVP y redactar `PRD.md` v1.1 (perfil único + PIN único, sin nombres por movimiento).
- [x] Inicializar y actualizar `STATE.md`.
- [x] Recibir y revisar `ARCHITECTURE.md` y esquema de BD del socio.
- [x] Definir contrato de servicios/endpoints entre UI y lógica de negocio.
- [x] Configurar repositorio Git y estructura de carpetas base.

### Fase 1: Acceso y Catálogos (26 – 27 dic)
- [x] Implementar pantalla de desbloqueo con PIN único de 4 dígitos (almacenado con hash Argon2), ventana principal con menú lateral, botón de bloqueo y cambio de PIN en Configuración.
- [ ] Implementar CRUD + soft-delete de Productos (con tipo de ítem y unidad de medida). *Incluye corregir los datos base de un producto ya registrado (pedido por Carlos).*
- [ ] Implementar CRUD + soft-delete de Distribuidores.

### Fase 2: Kardex Inmutable y Trazabilidad (28 – 29 dic)
- [x] Implementar flujo de Entradas (actualización atómica de stock y registro automático de fecha/hora).
  - [x] Conexión con SQLite y tablas (probado en Windows).
  - [x] Modelo: producto, stock y movimiento en una sola transacción (probado en Windows).
  - [x] Controlador: validaciones y mensajes (probado en Windows).
  - [x] Ventana en Tkinter (probado en Windows).
  - [x] Comprobante de entrada e historial (probado en Windows).
- [x] Implementar flujo de Salidas (selector de distribuidor y bloqueo de stock negativo).
  - [x] Modelo: resta de stock, bloqueo de stock negativo y costo promedio (probado en Windows).
  - [x] Controlador: validaciones y mensajes (probado en Windows).
  - [x] Ventana dentro del menú principal (probada en Windows).
  - [x] Comprobante e historial de salidas (probado en Windows).
- [ ] Implementar flujo de Ajustes (motivo obligatorio, sin edición ni borrado de registros previos).
- [ ] Implementar pantalla de Historial / Kardex con filtros por fecha, tipo, producto y distribuidor.

### Fase 3: Corte Diario, PDF y Respaldos (30 dic – 1 ene)
- [ ] Implementar lógica de Corte Diario (agrupar movimientos con `corte_id IS NULL` y cerrar atómicamente).
- [ ] Diseñar y generar plantilla PDF del corte (resumen por producto + detalle cronológico con hora exacta).
- [ ] Implementar historial de cortes con opción de reabrir/reimprimir PDF.
- [ ] Implementar respaldo automático local tras cada corte + rotación de archivos.
- [ ] Implementar respaldo manual a USB y flujo de restauración (con PIN y doble confirmación).

### Fase 4: QA, Empaquetado y Entrega (2 – 5 ene)
- [ ] Ejecutar pruebas completas contra los Criterios de Aceptación del `PRD.md`.
- [ ] Generar build/instalador final para Windows y probar en equipo limpio sin internet.
- [ ] Redactar guía rápida de operación de 1 página para el personal de la fábrica.
- [ ] Instalación y entrega en sitio (5 de enero).

---

## 4. Registro de Decisiones (Decision Log)

| Fecha | Decisión | Motivo |
| :--- | :--- | :--- |
| 2026-12-23 | Perfil único con un solo PIN de 4 dígitos de entrada; sin registro de nombre de operador por movimiento. | Máxima simplicidad operativa y foco en entregar el MVP el 5 de enero; la trazabilidad base queda cubierta con fecha/hora exacta e historial inmutable. |
| 2026-12-23 | Soportar `PRODUCTO_TERMINADO` y `MATERIA_PRIMA` desde el esquema inicial con cantidades decimales y `lote`/`caducidad` opcionales. | El cliente prioriza producto terminado hoy, pero requiere flexibilidad sin rehacer la BD mañana. |
| 2026-12-23 | Salida de corte exclusivamente en PDF guardado localmente (impresión vía diálogo de Windows). | Se desconoce el modelo de impresora de la fábrica; PDF garantiza compatibilidad universal. |
| 2026-12-23 | Corte basado en movimientos pendientes desde el último corte (`corte_id IS NULL`). | Evita pérdida o duplicidad de registros si cierran después de medianoche o hacen más de un corte al día. |
| 2026-12-23 | SQLite en lugar de MySQL con XAMPP. | Permite un instalador sin dependencias; la base es un solo archivo local. |
| 2026-12-23 | Interfaz en Tkinter y empaquetado con PyInstaller. | Tkinter viene con Python, y PyInstaller incluye Python en la aplicación. |
| 2026-12-23 | Las salidas son solo por venta. | Acordado por Carlos y Leo. |
| 2026-12-23 | El costo se captura por unidad en cada entrada. | Permite calcular el total y el valor del inventario. |
| 2026-12-23 | Cantidades en milésimas y dinero en centavos, como enteros. | SQLite no tiene un decimal exacto; así no hay errores de redondeo. |
| 2026-12-23 | Pza, frasco y caja solo aceptan cantidades enteras. | Evita capturas como 2.5 frascos. |
| 2026-12-23 | No se usa «caja» como unidad. | Decisión de Carlos: el sistema tendría que saber cuántas unidades caben en cada caja. |
| 2026-12-23 | El contenido neto se captura como número y unidad (pza, frasco, kg, g, L, ml), sin pedir aparte la unidad de medida. El stock se cuenta por piezas, y la materia prima en la unidad de su contenido. | Pedido por Carlos: dos campos de unidad confundían al usuario. `unidad_medida` se sigue guardando; la elige el sistema. |
| 2026-12-23 | Cada salida guarda el costo promedio del producto, calculado por el sistema; no se captura precio de venta. | Basta para el valor del inventario y respeta el alcance del PRD. |
| 2026-12-23 | Usar Argon2 (`argon2-cffi`) para el hash del PIN único y menú lateral con 8 módulos (incluyendo Proveedores). | Seguridad sin guardar PIN en texto plano y acceso directo a todos los catálogos desde la ventana principal. |

---

## 5. Registro de Cambios

Lo más reciente va arriba. Cada cambio en el repositorio agrega una línea.

| Fecha | Cambio | Dónde |
| :--- | :--- | :--- |
| 2026-12-23 | Se quita «caja» de las unidades del contenido neto. | `Controlador_entrada.py`, `pruebas/probar_controlador_entrada.py` |
| 2026-12-23 | Contenido neto con su unidad al lado; se quita «Unidad de medida» del formulario. | `Controlador_entrada.py`, `Vista_entrada.py`, `pruebas/` |
| 2026-12-23 | Módulo de salidas terminado: Carlos lo confirmó en Windows. | `docs/STATE.md` |
| 2026-12-23 | Comprobante e historial de salidas, con su prueba; reutilizan las ventanas de entradas. | `Modelo_salida.py`, `Controlador_salida.py`, `Vista_salida.py`, `Vista_entrada.py`, `pruebas/probar_comprobante_salida.py` |
| 2026-12-23 | Ventana de salidas en el menú principal; se recupera el aviso de errores inesperados y la lista de entradas conserva el producto elegido cuando cambia el stock. | `Vista/Vista_salida.py`, `Vista/Vista_principal.py`, `Vista/Vista_entrada.py` |
| 2026-12-23 | Controlador de salidas: valida la venta y avisa cuánto stock hay; la revisión de cantidades se comparte con entradas. | `Controlador/Controlador_salida.py`, `Controlador/Controlador_entrada.py`, `Modelo/Modelo_salida.py`, `pruebas/probar_controlador_salida.py` |
| 2026-12-23 | Modelo de salidas: resta el stock en una transacción y rechaza ventas mayores al stock, con su prueba. | `Modelo/Modelo_salida.py`, `pruebas/probar_modelo_salida.py` |
| 2026-12-23 | Módulo de entradas terminado: Carlos confirmó el comprobante y el historial en Windows. | `docs/STATE.md` |
| 2026-12-23 | Acceso por PIN (Argon2), cambio de PIN, ventana principal con menú lateral y botón de bloqueo; pruebas del módulo. | `Modelo/Modelo_pin.py`, `Controlador/Controlador_pin.py`, `Vista/Vista_pin.py`, `Vista/Vista_principal.py`, `main.py`, `requirements.txt`, `pruebas/` |
| 2026-12-23 | Comprobante en pantalla e historial de entradas, con su prueba. | `Modelo_entrada.py`, `Controlador_entrada.py`, `Vista_entrada.py`, `pruebas/` |
| 2026-12-23 | Se pone al día este archivo y se agrega el registro de cambios. | `docs/STATE.md` |
| 2026-12-23 | Ventana para registrar entradas; `main.py` la abre. | `Vista/Vista_entrada.py`, `main.py` |
| 2026-12-23 | Validaciones y mensajes de las entradas. | `Controlador/Controlador_entrada.py` |
| 2026-12-23 | Registro de entradas en una transacción. | `Modelo/Modelo_entrada.py` |
| 2026-12-23 | Pruebas de cada capa con una base temporal. | `pruebas/` |
| 2026-12-23 | Conexión con SQLite y seis tablas. | `Modelo/database.py`, `Modelo/esquema.sql` |
| 2026-12-23 | Se deja de versionar `__pycache__`. | `.gitignore` |
| 2026-12-23 | Documento de arquitectura. | `docs/ARCHITECTURE.md` |
