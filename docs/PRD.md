# PRD — Sistema Local de Control de Inventario (MVP)

**Versión:** 1.1 (MVP)  
**Fecha:** 2026-12-23  
**Fecha límite de entrega:** 2027-01-05  
**Entorno objetivo:** Windows (ejecución 100% local / offline)  
**Cliente:** Fábrica mediana de suplementos alimenticios  

---

## 1. Problema y Objetivo

La empresa controla actualmente su inventario en papel, lo que genera pérdidas recurrentes, discrepancias de existencias y falta de visibilidad sobre qué productos entraron o salieron y hacia qué distribuidor.

**Objetivo del MVP:** Entregar una aplicación local para Windows, rápida y sencilla, que sustituya el papel por un historial inmutable con registro exacto de fecha, hora y detalle de cada movimiento, permita dar seguimiento a distribuidores y genere un corte diario en PDF listo para imprimir.

---

## 2. Modelo de Acceso

- **Perfil único operativo:** Un solo usuario con todos los permisos
- **PIN único de entrada (4 dígitos):** Al abrir la aplicación se solicita un único PIN numérico de 4 dígitos para acceder al sistema.
- **Gestión básica del PIN:** Desde Configuración se puede cambiar el PIN ingresando primero el PIN actual. Incluye botón de "Bloquear pantalla" para proteger la sesión si la computadora queda desatendida.

---

## 3. Requisitos Funcionales (Alcance MVP)

### RF-01: Catálogo de Productos (Escalable a Materia Prima)
- Crear, editar y desactivar (soft-delete) ítems del catálogo.
- Campos obligatorios:
  - `sku` o código interno (único).
  - `nombre` del producto.
  - `tipo_item`: `PRODUCTO_TERMINADO` (por defecto), `MATERIA_PRIMA`, `EMPAQUE_INSUMO`.
  - `unidad_medida`: `pza`, `frasco`, `caja`, `kg`, `g`, `L` (extensible).
  - `stock_actual` (solo lectura; calculado exclusivamente por movimientos).
  - `calcular el valor del inventario`
- Campos opcionales (no bloquean la operación si se dejan vacíos):
  - `stock_minimo` (alerta visual cuando el stock cae por debajo del umbral).
  - `descripcion` / presentación (ej. "Bote 60 cápsulas").
  - `activo` (booleano).

### RF-02: Directorio de Distribuidores
- Crear, editar y desactivar distribuidores.
- Campos: `nombre` (obligatorio), `contacto`, `telefono`, `notas`, `activo`.
- Vista de historial por distribuidor: consultar todas las salidas asignadas a un distribuidor específico filtradas por rango de fechas.

### RF-03: Registro de Movimientos e Historial Inmutable (Kardex)
Todos los movimientos se registran de forma inmutable (append-only) y actualizan el stock automáticamente:

- **Tipos de movimiento:**
  - `ENTRADA`: Producción terminada, ingreso de materia prima o devolución.
  - `SALIDA`: Venta a distribuidor (habilita selector de distribuidor registrado) o consumo interno.
  - `¿Cómo se registra cada salida?`
  Fecha: __ /__ /__ HORA: __ : __
  - `AJUSTE_POSITIVO` / `AJUSTE_NEGATIVO`: Corrección de errores de captura, mermas, producto dañado o conteo físico (motivo obligatorio).
- **Información registrada por movimiento (qué se hizo y cuándo):**
  - `folio` (identificador secuencial único).
  - `fecha_hora` (sello de tiempo automático del sistema, no editable).
  - `tipo_movimiento`.
  - `producto_id` y `cantidad` (numérica mayor a 0; acepta decimales para soportar materia prima en kg/g/L).
  - `stock_anterior` y `stock_resultante` (snapshot del impacto en inventario).
  - `distribuidor_id` (opcional en general, visible y recomendado en `SALIDA`).
  - `lote` (campos opcionales para trazabilidad de suplementos).
  - `motivo_notas` (obligatorio en ajustes; opcional en entradas/salidas).
- **Reglas estrictas:**
  - Ningún movimiento puede editarse ni eliminarse una vez guardado. Si hubo un error, se registra un movimiento de ajuste indicando el folio o motivo.
  - El sistema bloquea una `SALIDA` si la cantidad supera el `stock_actual` disponible.
  - **Sin registro de nombres:** No se solicita ni almacena nombre de operador por movimiento.

### RF-04: Corte Diario e Impresión en PDF
- Botón principal **"Realizar Corte del Día"** que sea automatico al final de qcada jornada laboral pero que tambien se pueda sacra manual en cualquier momento.
- Contenido del corte:
  - Folio único de corte y `fecha_hora` exacta de emisión.
  - Periodo cubierto (desde el cierre anterior hasta el corte actual).
  - Resumen por producto con actividad: Stock inicial del periodo, Total Entradas, Total Salidas, Total Ajustes y Stock Final.
  - Detalle cronológico de cada movimiento del periodo: hora exacta, folio, tipo, producto, cantidad, distribuidor (si aplica) y notas.
- **Comportamiento de cierre:**
  - El corte agrupa todos los movimientos pendientes (`corte_id IS NULL`) hasta el momento actual y los marca con el `corte_id` generado para evitar duplicados u omisiones.
- **Exportación PDF:**
  - Genera y guarda automáticamente un PDF limpio en blanco y negro (compatible con cualquier impresora) en una carpeta local configurada (ej. `Documentos/InventarioCortes/Corte_YYYY-MM-DD_Folio001.pdf`) y ofrece abrirlo para imprimir desde Windows.
  - Historial de cortes previos disponible para reabrir o reimprimir el PDF.

### RF-05: Respaldos Offline
- **Respaldo automático:** Al generar cada corte diario (y/o al cerrar la app), crear una copia automática de la base de datos en una carpeta local de respaldos con rotación (mantener al menos los últimos 30 respaldos).
- **Respaldo manual a USB:** Botón en Configuración ("Exportar respaldo") para copiar la base de datos a una memoria USB o carpeta elegida por el usuario, y opción de restauración protegida por el PIN único y doble confirmación.

---

## 4. Requisitos No Funcionales y Seguridad

1. **Integridad y seguridad local:**
   - El PIN único de 4 dígitos debe almacenarse con hash seguro (bcrypt o Argon2), nunca en texto plano.
   - Todas las operaciones de base de datos deben usar consultas parametrizadas y transacciones atómicas (el registro del movimiento y la actualización del stock ocurren juntos o se revierten).
   - Las reglas críticas (no stock negativo, inmutabilidad de movimientos, integridad de cortes) deben validarse en la capa de lógica/backend, no solo en la UI.
2. **Usabilidad en piso de fábrica:**
   - Registrar una entrada o salida debe tomar menos de 10 segundos.
   - Buscador instantáneo por nombre o SKU; interfaz limpia y directa.
3. **Escalabilidad:**
   - Separación clara entre Interfaz (UI), Lógica de Negocio (Servicios) y Acceso a Datos (Repositorio), según `ARCHITECTURE.md`, para poder agregar en Fase 2 múltiples usuarios, firma por empleado, red local o lector de código de barras sin rehacer el núcleo.
4. **Operación 100% Offline:**
   - Sin dependencias de internet para iniciar, operar, generar PDFs o respaldar.

---

## 5. Fuera de Alcance (Fase 2 — NO construir en este MVP)

- Múltiples perfiles de usuario, roles (Admin/Operador) o firma individual con nombre por movimiento.
- Múltiples computadoras conectadas en red o sincronización en la nube.
- Facturación, precios, cuentas por cobrar o contabilidad.
- Recetas/explosión de materiales (BOM) que descuenten materia prima automáticamente al producir.
- Gestión estricta FEFO por lotes (en MVP `lote` y `caducidad` son solo informativos/opcionales).

---

## 6. Criterios de Aceptación (Definition of Done del MVP)

- [ ] La aplicación se instala y abre en una PC Windows sin internet y solicita el PIN único de 4 dígitos.
- [ ] Permite dar de alta productos terminados (pza/frasco/caja) y materia prima (kg/g/L con decimales).
- [ ] Cada entrada, salida o ajuste guarda automáticamente fecha y hora exactas, detalle de la operación y recalcula el stock de forma atómica.
- [ ] Ningún movimiento registrado puede editarse ni borrarse desde la interfaz; las correcciones quedan trazadas como ajustes.
- [ ] Se puede consultar el historial de salidas filtrado por distribuidor y rango de fechas.
- [ ] Al ejecutar el Corte Diario, se genera y guarda un PDF legible listo para imprimir en Windows, y los movimientos quedan cerrados en ese corte.
- [ ] Existe respaldo automático tras cada corte y respaldo manual exportable a USB verificable mediante restauración.