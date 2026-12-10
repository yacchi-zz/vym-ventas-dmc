# Historias de usuario — Sistema de Ventas VentasTec

| Información | Descripción |
|---|---|
| Versión | 1.0 |
| Estado | Propuesta para validación |
| Base de datos | BD_VENTASTEC |
| Fuentes | Requerimiento_VentasTec.md (v1.0) y VentasTec.xlsx |

## 1. Convenciones y alcance

Los identificadores HU y EP, la agrupación y las dependencias son propuestas de organización del backlog, no identificadores originales. Los CA corresponden a la sección 19 de la especificación. Las historias técnicas se separan de las funcionales. No se asignan estimaciones ni prioridades sin validación del negocio. Los escenarios son verificables y complementan los CA originales.

Roles: administrador (asignaciones y reportes), vendedor (operaciones comerciales), empleado autorizado (autenticación). El sistema ejecuta automáticamente cálculos, cambios de estado, stock y emisión. No se incluyen compras, mantenimiento de catálogos o empleados, devoluciones de dinero, crédito, facturación electrónica, SUNAT ni notas de crédito/débito. La reversión del stock por anulación sí está incluida según la especificación adjunta.

## 2. Backlog por épicas

| Épica | Nombre | Historias |
|---|---|---:|
| EP-01 | Autenticación y autorización | 2 |
| EP-02 | Gestión de vendedores | 4 |
| EP-03 | Gestión de clientes | 5 |
| EP-04 | Consulta de productos | 2 |
| EP-05 | Gestión de ventas | 6 |
| EP-06 | Gestión de descuentos | 1 |
| EP-07 | Gestión de pagos | 3 |
| EP-08 | Control de existencias | 1 |
| EP-09 | Anulación de ventas | 1 |
| EP-10 | Gestión de comprobantes | 5 |
| EP-11 | Consultas y reportes | 5 |
| EP-12 | Requerimientos transversales (historias técnicas) | 3 |

### EP-01 — Autenticación y autorización

#### HU-001 — Iniciar sesión

**Como** empleado autorizado, **quiero** acceder con mis credenciales, **para** utilizar las funciones de mi rol.

- **Referencia funcional:** secciones 4,17.1.
- **Entidades:** EMPLEADOS, EMPLEADOS_POR_ROLES, ROLES.
- **Dependencias funcionales:** Ninguna indicada.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 001.01**

- **Dado** un empleado activo con rol vigente.
- **Cuando** ingresa credenciales válidas.
- **Entonces** se permite el acceso.

**Escenario 001.02**

- **Dado** credenciales inválidas o empleado inactivo o sin rol vigente.
- **Cuando** intenta acceder.
- **Entonces** se rechaza el acceso.

#### HU-002 — Autorizar operaciones protegidas

**Como** administrador o vendedor, **quiero** que se verifique mi rol en cada operación, **para** evitar accesos no autorizados.

- **Referencia funcional:** secciones 4.2,17.1.
- **Entidades:** EMPLEADOS_POR_ROLES, EMPLEADOS, ROLES.
- **Dependencias funcionales:** HU-001.
- **Criterios originales:** CA-002, CA-003.

**Criterios de aceptación**


**Escenario 002.01**

- **Dado** un vendedor autenticado.
- **Cuando** intenta asignar roles.
- **Entonces** se rechaza la operación.

**Escenario 002.02**

- **Dado** una sesión de vendedor abierta cuyo rol finalizó.
- **Cuando** intenta vender.
- **Entonces** se rechaza la operación.

### EP-02 — Gestión de vendedores

#### HU-003 — Consultar empleados

**Como** administrador, **quiero** buscar empleados existentes, **para** identificar candidatos a vendedores.

- **Referencia funcional:** secciones 5.1.
- **Entidades:** EMPLEADOS, EMPLEADOS_POR_ROLES.
- **Dependencias funcionales:** HU-002.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 003.01**

- **Dado** empleados registrados.
- **Cuando** busco por código, documento, nombres, apellidos, estado laboral o asignación.
- **Entonces** se muestran coincidencias en solo lectura.

#### HU-004 — Asignar rol de vendedor

**Como** administrador, **quiero** asignar el rol a un empleado activo, **para** habilitar su atención comercial.

- **Referencia funcional:** secciones 5.2,5.5.
- **Entidades:** EMPLEADOS_POR_ROLES, EMPLEADOS, ROLES.
- **Dependencias funcionales:** HU-003.
- **Criterios originales:** CA-001, CA-002.

**Criterios de aceptación**


**Escenario 004.01**

- **Dado** un empleado activo sin asignación vigente.
- **Cuando** confirmo la asignación.
- **Entonces** se registra empleado, rol, inicio, estado y fin vacío si es indefinida.

**Escenario 004.02**

- **Dado** un empleado inactivo o con periodo superpuesto.
- **Cuando** intento asignarlo.
- **Entonces** se rechaza la asignación.

**Reglas de negocio complementarias:** No existe límite máximo de vendedores simultáneos. No eliminar asignaciones finalizadas.

#### HU-005 — Finalizar rol de vendedor

**Como** administrador, **quiero** finalizar una asignación, **para** retirar permisos sin perder historial.

- **Referencia funcional:** secciones 5.3,5.5.
- **Entidades:** EMPLEADOS_POR_ROLES.
- **Dependencias funcionales:** HU-004.
- **Criterios originales:** CA-003, CA-037.

**Criterios de aceptación**


**Escenario 005.01**

- **Dado** una asignación vigente.
- **Cuando** registro una fecha de fin válida.
- **Entonces** se finaliza su vigencia sin alterar otros roles, estado laboral ni ventas.

**Escenario 005.02**

- **Dado** una fecha anterior al inicio.
- **Cuando** intento finalizar.
- **Entonces** se rechaza.

#### HU-006 — Reasignar rol de vendedor

**Como** administrador, **quiero** habilitar nuevamente a un antiguo vendedor, **para** conservar todos sus periodos de trabajo.

- **Referencia funcional:** secciones 5.4,5.5.
- **Entidades:** EMPLEADOS_POR_ROLES.
- **Dependencias funcionales:** HU-005.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 006.01**

- **Dado** un empleado activo con asignación finalizada.
- **Cuando** asigno un periodo no superpuesto.
- **Entonces** se crea un registro nuevo y se conserva el anterior.

### EP-03 — Gestión de clientes

#### HU-007 — Identificar cliente

**Como** vendedor, **quiero** buscar por tipo y número de documento, **para** asociar la venta al cliente correcto.

- **Referencia funcional:** secciones 6,6.4,6.6.
- **Entidades:** CLIENTES.
- **Dependencias funcionales:** HU-002.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 007.01**

- **Dado** un documento registrado.
- **Cuando** realizo la búsqueda.
- **Entonces** se muestra el cliente y su estado.

**Escenario 007.02**

- **Dado** un documento inexistente.
- **Cuando** realizo la búsqueda.
- **Entonces** puedo proceder al registro antes de confirmar la venta.

#### HU-008 — Registrar persona natural

**Como** vendedor, **quiero** registrar clientes naturales con o sin RUC, **para** permitir sus compras.

- **Referencia funcional:** secciones 6.1,6.2,6.3,6.6.
- **Entidades:** CLIENTES, UBIGEOS.
- **Dependencias funcionales:** HU-007, HU-009.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 008.01**

- **Dado** una persona natural con documento válido y datos obligatorios.
- **Cuando** registro apellidos seguidos de nombres.
- **Entonces** se genera el código y se guarda el cliente, con RUC opcional.

**Escenario 008.02**

- **Dado** un documento duplicado o inválido o datos incompletos.
- **Cuando** intento guardar.
- **Entonces** se rechaza el registro.

**Reglas de negocio complementarias:** Campos obligatorios: tipo y número de documento, nombre completo, tipo de cliente, dirección y ubigeo. Código y estado asignados por el sistema; teléfono, celular y correo opcionales. DNI, RUC, CE y PAS según corresponda.

#### HU-009 — Seleccionar ubigeo

**Como** vendedor, **quiero** seleccionar departamento, provincia y distrito, **para** registrar una dirección válida.

- **Referencia funcional:** secciones 6.5,6.6.
- **Entidades:** UBIGEOS, CLIENTES.
- **Dependencias funcionales:** HU-002.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 009.01**

- **Dado** el catálogo existente.
- **Cuando** selecciono una ubicación.
- **Entonces** se registra un código válido de distrito.

**Escenario 009.02**

- **Dado** una ubicación inválida.
- **Cuando** intento guardar.
- **Entonces** se rechaza sin modificar el catálogo.

#### HU-010 — Registrar persona jurídica

**Como** vendedor, **quiero** registrar RUC y razón social, **para** identificar correctamente a una empresa.

- **Referencia funcional:** secciones 6.1,6.3,6.6.
- **Entidades:** CLIENTES, UBIGEOS.
- **Dependencias funcionales:** HU-007, HU-009.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 010.01**

- **Dado** una empresa con RUC válido, razón social y datos obligatorios.
- **Cuando** confirmo el registro.
- **Entonces** se guarda como jurídica.

**Escenario 010.02**

- **Dado** una empresa sin RUC o razón social.
- **Cuando** intento guardar.
- **Entonces** se rechaza.

**Reglas de negocio complementarias:** Aplican los mismos campos obligatorios y opcionales de HU-008; el nombre corresponde a la razón social registrada ante SUNAT, sin integración automática.

#### HU-011 — Actualizar cliente

**Como** vendedor, **quiero** actualizar datos de clientes, **para** mantener información vigente.

- **Referencia funcional:** secciones 6.3,6.4,6.6.
- **Entidades:** CLIENTES, UBIGEOS, COMPROBANTES.
- **Dependencias funcionales:** HU-007, HU-009.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 011.01**

- **Dado** un cliente registrado.
- **Cuando** actualizo datos válidos.
- **Entonces** se guardan sin alterar ventas ni comprobantes históricos.

**Escenario 011.02**

- **Dado** datos inválidos o documento duplicado.
- **Cuando** intento actualizar.
- **Entonces** se rechaza.

### EP-04 — Consulta de productos

#### HU-012 — Buscar productos

**Como** vendedor, **quiero** filtrar el catálogo, **para** encontrar productos solicitados.

- **Referencia funcional:** secciones 7.1,7.3,7.5.
- **Entidades:** PRODUCTOS, CATEGORIAS, SUBCATEGORIAS, MARCAS.
- **Dependencias funcionales:** HU-002.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 012.01**

- **Dado** el catálogo existente.
- **Cuando** busco por código, descripción parcial o completa, categoría, subcategoría, marca, rango de precio, stock o estado.
- **Entonces** se muestran coincidencias incluyendo productos sin stock si corresponde.

#### HU-013 — Consultar ficha técnica

**Como** vendedor, **quiero** visualizar información y características de un producto, **para** asesorar al cliente.

- **Referencia funcional:** secciones 7.1,7.2,7.4.
- **Entidades:** PRODUCTOS, CARACTERISTICAS, CATEGORIAS, SUBCATEGORIAS, MARCAS.
- **Dependencias funcionales:** HU-012.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 013.01**

- **Dado** un producto seleccionado.
- **Cuando** consulto su ficha.
- **Entonces** se muestran sus datos generales, precio final con IGV, stock y características dinámicas sin edición.

### EP-05 — Gestión de ventas

#### HU-014 — Preparar venta

**Como** vendedor, **quiero** seleccionar cliente, modalidad y productos, **para** registrar una operación comercial.

- **Referencia funcional:** secciones 8.1–8.4,7.5.
- **Entidades:** VENTAS, DETALLE_VENTA, CLIENTES, PRODUCTOS.
- **Dependencias funcionales:** HU-007, HU-012.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 014.01**

- **Dado** un cliente activo y vendedor autorizado.
- **Cuando** preparo una venta.
- **Entonces** se identifica automáticamente al vendedor y se propone PR, permitiendo TE.

**Escenario 014.02**

- **Dado** productos activos con stock.
- **Cuando** ingreso cantidades.
- **Entonces** se obtienen precios vigentes sin permitir edición.

**Escenario 014.03**

- **Dado** cliente inactivo o venta sin productos o cantidad superior al stock.
- **Cuando** intento confirmar.
- **Entonces** se rechaza.

#### HU-015 — Calcular importes

**Como** vendedor, **quiero** obtener importes automáticamente, **para** cobrar el total correcto.

- **Referencia funcional:** secciones 9.1–9.3,10.
- **Entidades:** VENTAS, DETALLE_VENTA.
- **Dependencias funcionales:** HU-014.
- **Criterios originales:** CA-029, CA-030.

**Criterios de aceptación**


**Escenario 015.01**

- **Dado** productos con cantidad y precio.
- **Cuando** calculo la venta.
- **Entonces** cada importe es cantidad por precio redondeado a dos decimales y el bruto es su suma.

**Escenario 015.02**

- **Dado** valores 10.125 y 10.124.
- **Cuando** aplico HALF_UP a dos decimales.
- **Entonces** resultan 10.13 y 10.12.

**Reglas de negocio complementarias:** Usar aritmética decimal exacta, no FLOAT ni DOUBLE; mantener precisión intermedia. HALF_UP aleja de cero los empates negativos.

#### HU-017 — Confirmar venta con pago total

**Como** vendedor, **quiero** confirmar una venta totalmente pagada, **para** completar la atención.

- **Referencia funcional:** secciones 8.2,11.3,12.2,15.2,17.3.
- **Entidades:** VENTAS, DETALLE_VENTA, PAGOS_VENTA, PRODUCTOS, COMPROBANTES.
- **Dependencias funcionales:** HU-014, HU-015, HU-016, HU-026.
- **Criterios originales:** CA-004, CA-034.

**Criterios de aceptación**


**Escenario 017.01**

- **Dado** una venta válida con pago total.
- **Cuando** confirmo.
- **Entonces** se registra PA, pago, detalle, descuento de stock y comprobante en una transacción.

**Escenario 017.02**

- **Dado** un error durante la confirmación.
- **Cuando** se intenta guardar.
- **Entonces** se revierten todos los cambios.

#### HU-018 — Confirmar venta sin pago inicial

**Como** vendedor, **quiero** confirmar una venta sin abono, **para** atender pedidos pendientes.

- **Referencia funcional:** secciones 8,11.3,12.1,15.2.
- **Entidades:** VENTAS, DETALLE_VENTA, PRODUCTOS.
- **Dependencias funcionales:** HU-014, HU-015, HU-016, HU-026.
- **Criterios originales:** CA-005.

**Criterios de aceptación**


**Escenario 018.01**

- **Dado** una venta telefónica válida sin pago.
- **Cuando** confirmo.
- **Entonces** queda PE con saldo igual al total, stock descontado y sin pago de cero ni comprobante.

#### HU-019 — Confirmar venta con abono inicial

**Como** vendedor, **quiero** registrar una venta con pago parcial, **para** controlar el saldo restante.

- **Referencia funcional:** secciones 8,11.3,12.1,15.2.
- **Entidades:** VENTAS, DETALLE_VENTA, PAGOS_VENTA, PRODUCTOS.
- **Dependencias funcionales:** HU-014, HU-015, HU-016, HU-026.
- **Criterios originales:** CA-006.

**Criterios de aceptación**


**Escenario 019.01**

- **Dado** una venta válida con abono positivo inferior al total.
- **Cuando** confirmo.
- **Entonces** queda PE con pago independiente, saldo actualizado, stock descontado y sin comprobante.

#### HU-020 — Conservar condiciones de venta

**Como** vendedor, **quiero** mantener inalterables las condiciones confirmadas, **para** preservar el historial comercial.

- **Referencia funcional:** secciones 8.4,8.5.
- **Entidades:** VENTAS, DETALLE_VENTA.
- **Dependencias funcionales:** HU-017, HU-018, HU-019.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 020.01**

- **Dado** una venta confirmada.
- **Cuando** intento cambiar cliente, productos, cantidades, precios, descuento o total.
- **Entonces** se rechaza y se requiere anular y crear otra venta.

**Escenario 020.02**

- **Dado** un precio de catálogo modificado externamente.
- **Cuando** consulto una venta anterior.
- **Entonces** se conserva el precio original.

### EP-06 — Gestión de descuentos

#### HU-016 — Aplicar descuento monetario

**Como** vendedor, **quiero** descontar un importe del total bruto, **para** acordar el precio final.

- **Referencia funcional:** secciones 9.4,9.5.
- **Entidades:** VENTAS.
- **Dependencias funcionales:** HU-015.
- **Criterios originales:** CA-018, CA-019, CA-020, CA-021, CA-022.

**Criterios de aceptación**


**Escenario 016.01**

- **Dado** un bruto de 1000.
- **Cuando** aplico descuento 20 o 999.99.
- **Entonces** resulta 980 o 0.01 respectivamente.

**Escenario 016.02**

- **Dado** un bruto de 1000.
- **Cuando** aplico descuento 1000, 1100 o -20.
- **Entonces** se rechaza.

**Escenario 016.03**

- **Dado** un descuento cero o válido en la moneda de venta.
- **Cuando** calculo el total.
- **Entonces** se conserva un total positivo y el descuento histórico.

### EP-07 — Gestión de pagos

#### HU-021 — Registrar abonos adicionales

**Como** vendedor, **quiero** registrar múltiples pagos independientes, **para** reducir el saldo pendiente.

- **Referencia funcional:** secciones 11.1–11.8,17.3.
- **Entidades:** PAGOS_VENTA, VENTAS.
- **Dependencias funcionales:** HU-018, HU-019.
- **Criterios originales:** CA-007, CA-008, CA-010, CA-011, CA-017.

**Criterios de aceptación**


**Escenario 021.01**

- **Dado** una venta PE con saldo positivo.
- **Cuando** registro un abono válido inferior al saldo.
- **Entonces** se guarda un pago independiente y se actualiza saldo sin cambiar stock.

**Escenario 021.02**

- **Dado** un pago cero, negativo, de otra moneda, superior al saldo, duplicado por transferencia o para venta PA o AN.
- **Cuando** intento registrarlo.
- **Entonces** se rechaza sin alterar datos.

**Reglas de negocio complementarias:** Cada pago conserva venta, empleado, fecha, medio, moneda, importe, saldo y comentario. Medios iniciales EF y TR; diseño extensible.

#### HU-022 — Completar pago de venta

**Como** vendedor, **quiero** registrar el último abono, **para** cerrar la venta y generar el comprobante.

- **Referencia funcional:** secciones 11.6,12.2,15.2,17.3.
- **Entidades:** PAGOS_VENTA, VENTAS, COMPROBANTES, DOCUMENTOS.
- **Dependencias funcionales:** HU-021, HU-026.
- **Criterios originales:** CA-009, CA-035.

**Criterios de aceptación**


**Escenario 022.01**

- **Dado** una venta PE.
- **Cuando** registro exactamente el saldo.
- **Entonces** queda PA con saldo cero y comprobante automático sin modificar stock.

**Escenario 022.02**

- **Dado** un fallo en el pago final o emisión.
- **Cuando** se ejecuta la operación.
- **Entonces** se revierte la transacción.

#### HU-023 — Consultar saldo y antigüedad

**Como** vendedor, **quiero** consultar ventas pendientes y sus pagos, **para** decidir si mantengo o anulo la operación.

- **Referencia funcional:** secciones 11.5–11.7,12.1.
- **Entidades:** VENTAS, PAGOS_VENTA.
- **Dependencias funcionales:** HU-018, HU-019.
- **Criterios originales:** CA-012.

**Criterios de aceptación**


**Escenario 023.01**

- **Dado** una venta vigente con abonos.
- **Cuando** consulto su saldo.
- **Entonces** se muestra total menos suma de pagos válidos y antigüedad.

**Escenario 023.02**

- **Dado** una venta pendiente durante un periodo prolongado.
- **Cuando** transcurre el tiempo.
- **Entonces** permanece PE sin vencimiento, intereses, penalidades ni liberación automática de stock.

### EP-08 — Control de existencias

#### HU-024 — Controlar existencias al confirmar

**Como** vendedor, **quiero** que se valide y descuente stock una sola vez, **para** evitar sobreventa.

- **Referencia funcional:** secciones 13.1,13.2,13.4,13.5.
- **Entidades:** PRODUCTOS, DETALLE_VENTA.
- **Dependencias funcionales:** HU-014.
- **Criterios originales:** CA-031, CA-032, CA-039.

**Criterios de aceptación**


**Escenario 024.01**

- **Dado** stock de 5 unidades.
- **Cuando** dos vendedores confirman simultáneamente 4 unidades cada uno.
- **Entonces** solo una operación puede completarse y el stock no es negativo.

**Escenario 024.02**

- **Dado** una venta PE o PA confirmada.
- **Cuando** se registra un pago posterior o se intenta editar stock manualmente.
- **Entonces** no se descuenta nuevamente y la edición manual se rechaza.

### EP-09 — Anulación de ventas

#### HU-025 — Anular venta

**Como** vendedor, **quiero** anular una venta pendiente o pagada, **para** cancelar la operación conservando trazabilidad.

- **Referencia funcional:** secciones 12.3,12.4,13.3,14.
- **Entidades:** VENTAS, DETALLE_VENTA, PRODUCTOS, PAGOS_VENTA, COMPROBANTES.
- **Dependencias funcionales:** HU-017, HU-018, HU-019.
- **Criterios originales:** CA-013, CA-014, CA-015, CA-016, CA-017, CA-036, CA-038, CA-040.

**Criterios de aceptación**


**Escenario 025.01**

- **Dado** una venta PE o PA.
- **Cuando** confirmo anulación con motivo obligatorio.
- **Entonces** queda AN, se registra responsable, fecha y hora, estado anterior y se revierte stock una sola vez.

**Escenario 025.02**

- **Dado** una venta con pagos o comprobante.
- **Cuando** la anulo.
- **Entonces** se conservan ambos, se identifica el comprobante asociado a AN y no queda saldo exigible ni devolución automática.

**Escenario 025.03**

- **Dado** una venta AN.
- **Cuando** intento reactivarla, anularla otra vez, pagarla o emitir otro comprobante.
- **Entonces** se rechaza.

**Escenario 025.04**

- **Dado** un error durante anulación.
- **Cuando** se ejecuta la operación.
- **Entonces** se revierte todo.

**Reglas de negocio complementarias:** No emitir notas de crédito ni débito; la anulación interna no implica anulación tributaria.

### EP-10 — Gestión de comprobantes

#### HU-026 — Seleccionar tipo de comprobante

**Como** vendedor, **quiero** registrar el comprobante solicitado, **para** emitir el documento correcto al completar el pago.

- **Referencia funcional:** secciones 15.1,6.6.
- **Entidades:** CLIENTES, VENTAS, DOCUMENTOS.
- **Dependencias funcionales:** HU-007, HU-014.
- **Criterios originales:** CA-025.

**Criterios de aceptación**


**Escenario 026.01**

- **Dado** un cliente registrado con RUC.
- **Cuando** selecciono BO o FA.
- **Entonces** se conserva la selección incluso si queda PE.

**Escenario 026.02**

- **Dado** un cliente con DNI, CE o PAS sin RUC registrado.
- **Cuando** solicito FA.
- **Entonces** se rechaza y solo se permite BO.

#### HU-027 — Generar boleta

**Como** vendedor, **quiero** obtener una boleta al completar el pago, **para** entregar el documento interno de venta.

- **Referencia funcional:** secciones 9.6,15.2,15.3,15.5,15.6.
- **Entidades:** COMPROBANTES, DETALLE_COMPROBANTE, VENTAS.
- **Dependencias funcionales:** HU-026.
- **Criterios originales:** CA-023, CA-026.

**Criterios de aceptación**


**Escenario 027.01**

- **Dado** una venta totalmente pagada con BO.
- **Cuando** se genera el comprobante.
- **Entonces** muestra cantidades, precios con IGV, importes por producto, bruto, descuento y total sin calcular ni desagregar IGV.

**Escenario 027.02**

- **Dado** una venta PE o AN.
- **Cuando** intento emitir.
- **Entonces** se rechaza.

#### HU-028 — Generar factura

**Como** vendedor, **quiero** obtener una factura con IGV desagregado, **para** entregar el documento solicitado por un cliente con RUC.

- **Referencia funcional:** secciones 9.7,9.8,15.4–15.6.
- **Entidades:** COMPROBANTES, DETALLE_COMPROBANTE, CLIENTES, VENTAS.
- **Dependencias funcionales:** HU-026.
- **Criterios originales:** CA-024, CA-025, CA-026.

**Criterios de aceptación**


**Escenario 028.01**

- **Dado** una venta PA con RUC y total 1090 después del descuento.
- **Cuando** se genera FA.
- **Entonces** subtotal 923.73, IGV 166.27 y total 1090.

**Escenario 028.02**

- **Dado** una venta sin RUC o no pagada.
- **Cuando** intento emitir FA.
- **Entonces** se rechaza.

**Reglas de negocio complementarias:** Subtotal = HALF_UP(total / 1.18, 2); IGV = HALF_UP(total − subtotal, 2). No adicionar IGV nuevamente.

#### HU-029 — Controlar numeración y unicidad

**Como** vendedor, **quiero** obtener un único comprobante numerado automáticamente, **para** evitar duplicados.

- **Referencia funcional:** secciones 15.5–15.9,18.4.
- **Entidades:** DOCUMENTOS, COMPROBANTES, DETALLE_COMPROBANTE.
- **Dependencias funcionales:** HU-026.
- **Criterios originales:** CA-027.

**Criterios de aceptación**


**Escenario 029.01**

- **Dado** una venta pagada sin comprobante.
- **Cuando** se emite BO o FA.
- **Entonces** se asigna serie y correlativo únicos y se conserva cabecera y detalle histórico.

**Escenario 029.02**

- **Dado** una venta pendiente o una venta con comprobante existente.
- **Cuando** intento emitir.
- **Entonces** no se consume otro correlativo ni se crea otro documento.

**Reglas de negocio complementarias:** Cabecera: identificadores de comprobante, venta, cliente y empleado, tipo, serie, número, fecha, documento y nombre del cliente, dirección, ubigeo, moneda, bruto, descuento, subtotal e IGV cuando corresponda y total. Detalle: comprobante, producto, descripción, cantidad, precio e importe.

#### HU-030 — Consultar e imprimir comprobantes

**Como** vendedor, **quiero** consultar, imprimir y reimprimir documentos, **para** entregar copias y revisar su origen.

- **Referencia funcional:** secciones 15.8,14.4.
- **Entidades:** COMPROBANTES, DETALLE_COMPROBANTE, VENTAS.
- **Dependencias funcionales:** HU-027, HU-028, HU-029.
- **Criterios originales:** CA-028.

**Criterios de aceptación**


**Escenario 030.01**

- **Dado** un comprobante existente.
- **Cuando** consulto o reimprimo.
- **Entonces** se muestra detalle, venta asociada y condición de anulación si aplica, conservando numeración original.

### EP-11 — Consultas y reportes

#### HU-031 — Reportar vendedores

**Como** administrador, **quiero** consultar vendedores vigentes e historial de asignaciones, **para** supervisar permisos comerciales.

- **Referencia funcional:** secciones 16,5.5.
- **Entidades:** EMPLEADOS, EMPLEADOS_POR_ROLES.
- **Dependencias funcionales:** HU-003.
- **Criterios originales:** CA-037.

**Criterios de aceptación**


**Escenario 031.01**

- **Dado** asignaciones vigentes y finalizadas.
- **Cuando** genero reportes 1 y 2.
- **Entonces** se distinguen periodos y se conserva acceso a ventas históricas.

#### HU-032 — Reportar ventas

**Como** administrador, **quiero** consultar ventas por diferentes criterios, **para** supervisar actividad comercial.

- **Referencia funcional:** secciones 16.
- **Entidades:** VENTAS, DETALLE_VENTA, CLIENTES, EMPLEADOS.
- **Dependencias funcionales:** HU-017, HU-018, HU-019.
- **Criterios originales:** CA-037.

**Criterios de aceptación**


**Escenario 032.01**

- **Dado** ventas registradas.
- **Cuando** genero reportes 3 a 13 y 26.
- **Entonces** se muestran ventas por fecha, vendedor, cliente, modalidad, estado, antigüedad, descuentos e historial de compras diferenciando importes, pagos y saldos.

#### HU-033 — Reportar pagos

**Como** administrador, **quiero** consultar ingresos registrados y saldos, **para** controlar la cobranza.

- **Referencia funcional:** secciones 16.
- **Entidades:** PAGOS_VENTA, VENTAS.
- **Dependencias funcionales:** HU-021, HU-023, HU-025.
- **Criterios originales:** CA-038.

**Criterios de aceptación**


**Escenario 033.01**

- **Dado** pagos de ventas vigentes y anuladas.
- **Cuando** genero reportes 14 a 18.
- **Entonces** se muestran pagos por fecha y medio, historial, saldos vigentes y pagos de anuladas por separado.

#### HU-034 — Reportar productos

**Como** administrador, **quiero** consultar ventas por clasificación y disponibilidad, **para** analizar demanda y existencias.

- **Referencia funcional:** secciones 16.
- **Entidades:** PRODUCTOS, DETALLE_VENTA, VENTAS, CATEGORIAS, SUBCATEGORIAS, MARCAS.
- **Dependencias funcionales:** HU-024.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 034.01**

- **Dado** productos y ventas registrados.
- **Cuando** genero reportes 19 a 22.
- **Entonces** se muestran ventas por categoría, subcategoría y marca, productos más vendidos, con stock y sin stock.

#### HU-035 — Reportar comprobantes

**Como** administrador, **quiero** consultar boletas, facturas y documentos de ventas anuladas, **para** supervisar documentos emitidos.

- **Referencia funcional:** secciones 16.
- **Entidades:** COMPROBANTES, VENTAS.
- **Dependencias funcionales:** HU-029.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 035.01**

- **Dado** comprobantes existentes.
- **Cuando** genero reportes 23 a 25.
- **Entonces** se distinguen boletas, facturas y comprobantes asociados a ventas anuladas.

### EP-12 — Requerimientos transversales (historias técnicas)

#### HU-036 — Garantizar integridad concurrente

**Como** administrador, **quiero** que las operaciones simultáneas sean consistentes, **para** proteger la información comercial.

- **Referencia funcional:** secciones 17.2–17.5,18.5.
- **Entidades:** VENTAS, PAGOS_VENTA, PRODUCTOS, DOCUMENTOS, COMPROBANTES, EMPLEADOS_POR_ROLES.
- **Dependencias funcionales:** HU-017, HU-021, HU-022, HU-024, HU-025, HU-029.
- **Criterios originales:** CA-033.

**Criterios de aceptación**


**Escenario 036.01**

- **Dado** una venta con saldo 100.
- **Cuando** dos vendedores intentan registrar 80 simultáneamente.
- **Entonces** solo un pago se acepta y no se supera el saldo.

**Escenario 036.02**

- **Dado** operaciones simultáneas de emisión o anulación.
- **Cuando** se ejecutan.
- **Entonces** no se duplican comprobantes, correlativos ni reversiones.

#### HU-037 — Garantizar seguridad y trazabilidad

**Como** administrador, **quiero** identificar responsables y proteger credenciales, **para** auditar las operaciones.

- **Referencia funcional:** secciones 17.1,17.6.
- **Entidades:** EMPLEADOS, EMPLEADOS_POR_ROLES, VENTAS, PAGOS_VENTA, COMPROBANTES.
- **Dependencias funcionales:** HU-002.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 037.01**

- **Dado** una asignación, finalización, venta, descuento, pago, emisión o anulación.
- **Cuando** se completa.
- **Entonces** se conserva responsable y fecha y hora.

**Escenario 037.02**

- **Dado** credenciales almacenadas.
- **Cuando** se verifica su protección.
- **Entonces** se utiliza hash seguro.

#### HU-038 — Facilitar uso y crecimiento

**Como** administrador, **quiero** disponer de un sistema usable y escalable, **para** atender el crecimiento comercial.

- **Referencia funcional:** secciones 17.7,17.8.
- **Entidades:** Todas.
- **Dependencias funcionales:** HU-002.
- **Criterios originales:** Sin CA específico en sección 19.

**Criterios de aceptación**


**Escenario 038.01**

- **Dado** un vendedor autorizado.
- **Cuando** realiza el flujo de atención.
- **Entonces** la interfaz facilita la identificación del cliente, selección de productos y registro de venta.

**Escenario 038.02**

- **Dado** crece la cantidad de vendedores, clientes, productos, ventas y pagos.
- **Cuando** se incorporan registros.
- **Entonces** no se requiere modificar la estructura principal.

**Escenario 038.03**

- **Dado** no existen métricas cuantitativas en la especificación.
- **Cuando** se prepara la validación.
- **Entonces** se acuerdan umbrales antes de la aceptación definitiva.

## 3. Matriz de trazabilidad de criterios originales

| CA original | Historias relacionadas |
|---|---|
| CA-001 | HU-004 |
| CA-002 | HU-002, HU-004 |
| CA-003 | HU-002, HU-005 |
| CA-004 | HU-017 |
| CA-005 | HU-018 |
| CA-006 | HU-019 |
| CA-007 | HU-021 |
| CA-008 | HU-021 |
| CA-009 | HU-022 |
| CA-010 | HU-021 |
| CA-011 | HU-021 |
| CA-012 | HU-023 |
| CA-013 | HU-025 |
| CA-014 | HU-025 |
| CA-015 | HU-025 |
| CA-016 | HU-025 |
| CA-017 | HU-021, HU-025 |
| CA-018 | HU-016 |
| CA-019 | HU-016 |
| CA-020 | HU-016 |
| CA-021 | HU-016 |
| CA-022 | HU-016 |
| CA-023 | HU-027 |
| CA-024 | HU-028 |
| CA-025 | HU-026, HU-028 |
| CA-026 | HU-027, HU-028 |
| CA-027 | HU-029 |
| CA-028 | HU-030 |
| CA-029 | HU-015 |
| CA-030 | HU-015 |
| CA-031 | HU-024 |
| CA-032 | HU-024 |
| CA-033 | HU-036 |
| CA-034 | HU-017 |
| CA-035 | HU-022 |
| CA-036 | HU-025 |
| CA-037 | HU-005, HU-031, HU-032 |
| CA-038 | HU-025, HU-033 |
| CA-039 | HU-024 |
| CA-040 | HU-025 |

## 4. Adecuaciones y decisiones pendientes del modelo de datos

La especificación funcional establece adecuaciones al Excel; se utiliza como referencia funcional sin modificar ninguno de los adjuntos. Las siguientes diferencias requieren validación técnica.

| ID | Hallazgo | Adecuación o decisión pendiente | Historias |
|---|---|---|---|
| BD-01 | La hoja BD denomina CARGOS al catálogo con ID_ROL; el requerimiento usa ROLES. | Unificar nombre y referencias. | HU-001–006 |
| BD-02 | PAGOS_VENTA no figura en la hoja BD. | Incorporar entidad con identificador de pago propuesto, FK a venta y empleado y campos de §11.1; definir mecanismo de detección de transferencias duplicadas. | HU-017, HU-019, HU-021–023 |
| BD-03 | VENTAS no incluye modalidad ni tipo de comprobante solicitado. | Incorporar ambos atributos, PR/TE y BO/FA. | HU-014, HU-026 |
| BD-04 | COMPROBANTES.ID_VENTA tiene longitud 8 y VENTAS.ID_VENTA longitud 12. | Homologar tipos y capacidad de FK. | HU-029, HU-036 |
| BD-05 | COMPROBANTES carece de bruto, descuento, tipo/número de documento y nombre histórico del cliente. | Incorporar campos; subtotal e IGV solo aplicables a FA. | HU-027–029 |
| BD-06 | La hoja Clientes contiene NOMBRES y APELLIDOS, no TIPO_CLIENTE, y el nombre completo figura con nombres primero. | Alinear datos de carga al modelo CLIENTES y al orden apellidos/nombres; validar clasificación. | HU-008, HU-010, HU-011 |
| BD-07 | CLIENTES tiene un único par tipo/número de documento. | Definir si una persona natural con DNI y RUC conservará ambos o se registrará con RUC como documento principal; no se presupone un modelo adicional. | HU-008, HU-026 |
| BD-08 | DOCUMENTOS incluye NC y ND además de BO y FA. | Restringir el módulo a BO/FA; no eliminar catálogos externos. Definir si NUMERO representa último emitido o próximo disponible. | HU-029 |
| BD-09 | Los campos de fecha del Excel se describen como Fecha; la especificación exige fecha y hora para trazabilidad. | Definir tipos temporales y almacenamiento del estado anterior de la venta y responsables de asignaciones. | HU-004, HU-005, HU-025, HU-037 |
| BD-10 | No se especifican físicamente todas las claves y restricciones. | Definir PK/FK, unicidad de comprobante por venta y tipo/serie/número, documento de cliente y periodos de rol no superpuestos. | HU-036 |
| BD-11 | Se mencionan Yape y PLIN en §1, pero §11.2 solo define EF y TR. | Confirmar si se clasifican como TR o tendrán códigos propios; no se incorporan códigos no aprobados. | HU-021 |
| BD-12 | §1 destaca ventas telefónicas pendientes; §11 permite confirmar sin pago total sin limitar modalidad. | Confirmar si las presenciales pueden quedar pendientes. | HU-018, HU-019 |
| BD-13 | El modelo contiene moneda en productos, ventas, detalles y pagos; no se define conversión. | Acordar tratamiento de productos con monedas distintas, sin asumir conversión automática. | HU-014–016, HU-021 |
| BD-14 | No se precisa qué usuario registra el comprobante automático al completar un pago por otro vendedor ni qué datos del cliente se congelan antes de emitir. | Acordar responsable y momento de captura histórica; conservar comprobantes ya emitidos. | HU-022, HU-029 |
| BD-15 | COMPROBANTES tiene ESTADO con PE/PA/AN; el requerimiento prohíbe emitir en PE y distingue anulación interna de tributaria. | Definir semántica del estado sin representar una anulación tributaria automática. | HU-025, HU-029 |

## 5. Validación del backlog

- Revisar las decisiones pendientes con negocio y arquitectura antes de cerrar las historias afectadas.
- Verificar cada escenario y los 40 CA originales, incluyendo pruebas de concurrencia, rollback y precisión monetaria.
- Definir métricas de usabilidad y escalabilidad, prioridades y estimaciones durante el refinamiento.
- No se han incorporado datos personales de las hojas de ejemplo en este documento.

