# ESPECIFICACIÓN DE REQUERIMIENTOS DE SOFTWARE

## SISTEMA DE VENTAS VENTASTEC

| Información | Descripción |
|---|---|
| Proyecto | Sistema de Ventas VentasTec |
| Documento | Especificación de requerimientos de software |
| Versión | 1.0 |
| Base de datos | BD_VENTASTEC |
| Estado | Definición funcional |

## 1. Descripción general del negocio

La empresa **VentasTec** es una tienda dedicada a la comercialización de equipos de cómputo, componentes informáticos, periféricos y accesorios tecnológicos, entre los cuales se encuentran:

- Computadoras de escritorio.
- Laptops y notebooks.
- Procesadores.
- Memorias RAM.
- Tarjetas de video.
- Tarjetas de red.
- Discos duros HDD.
- Unidades de almacenamiento SSD.
- Monitores.
- Impresoras.
- Fuentes de poder.
- Teclados y mouse.
- Accesorios y otros componentes informáticos.

La empresa cuenta con diversos empleados que desempeñan diferentes funciones dentro de la organización, de los cuales actualmente dos tienen asignado el rol de vendedor y son responsables de atender al público en general, brindar información sobre los productos y realizar las operaciones comerciales.

VentasTec requiere desarrollar un sistema de información que permita automatizar sus operaciones comerciales, desde la identificación y registro del cliente hasta la generación del comprobante de pago correspondiente a la venta realizada.

La empresa dispone de una base de datos de empleados y de un catálogo de productos previamente registrados, cuya administración se realiza mediante procesos externos al sistema de ventas.

El sistema deberá permitir que el administrador gestione las asignaciones del rol de vendedor a los empleados existentes, sin contemplar funcionalidades para registrar, modificar o eliminar empleados.

Las ventas podrán realizarse de manera presencial en la tienda o mediante atención telefónica.

Todas las ventas serán al contado. No se contemplarán operaciones de venta al crédito, financiamiento, cuotas ni intereses.

Para las ventas realizadas mediante atención telefónica (WhatsApp, llamada), se permitirá registrar operaciones pendientes de pago, con o sin abonos parciales (desposito en cuenta, Yape, PLIN), hasta que el cliente complete el importe correspondiente.

El sistema deberá garantizar que las existencias de los productos se actualicen al momento de confirmar una venta, independientemente de que esta se encuentre pendiente de pago o totalmente pagada.

La generación de la boleta de venta o factura se realizará únicamente cuando el cliente haya pagado la totalidad del importe de la venta.

## 2. Objetivo del sistema

Desarrollar un sistema de gestión de ventas que permita automatizar y controlar las operaciones comerciales de VentasTec, garantizando la integridad, seguridad, disponibilidad, precisión y trazabilidad de la información.

### 2.1. Objetivos específicos

- Gestionar la asignación y finalización del rol de vendedor.
- Registrar, consultar y actualizar la información de los clientes.
- Consultar el catálogo de productos.
- Consultar las características técnicas, precios y existencias de los productos.
- Registrar ventas presenciales y telefónicas.
- Aplicar descuentos monetarios sobre el total de las ventas.
- Calcular automáticamente los importes de las operaciones.
- Registrar pagos totales y abonos parciales.
- Consultar los saldos pendientes de pago.
- Actualizar automáticamente las existencias como resultado de las ventas y anulaciones.
- Generar boletas y facturas para las ventas totalmente pagadas.
- Consultar el historial de operaciones comerciales.
- Generar reportes de ventas, pagos, descuentos y comprobantes.

## 3. Alcance del sistema

### 3.1. Funcionalidades incluidas

| N.º | Módulo | Descripción |
|---|---|---|
| 1 | Autenticación y autorización | Control de acceso mediante roles. |
| 2 | Gestión de vendedores | Asignación y finalización del rol de vendedor. |
| 3 | Gestión de clientes | Registro, consulta y actualización de clientes. |
| 4 | Consulta de productos | Consulta de información, precios, stock y características técnicas. |
| 5 | Gestión de ventas | Registro y seguimiento de ventas presenciales y telefónicas. |
| 6 | Gestión de descuentos | Aplicación de descuentos monetarios sobre el total de la venta. |
| 7 | Gestión de pagos | Registro de pagos totales y múltiples abonos parciales. |
| 8 | Anulación de ventas | Cancelación de operaciones comerciales y reversión del stock descontado. |
| 9 | Control de existencias | Actualización automática de stock por ventas y anulaciones. |
| 10 | Gestión de comprobantes | Generación, consulta e impresión de boletas y facturas. |
| 11 | Consultas y reportes | Seguimiento de las operaciones comerciales. |

### 3.2. Funcionalidades fuera del alcance

El sistema no deberá contemplar las siguientes funcionalidades:

- Registro, modificación o eliminación de empleados.
- Administración de recursos humanos.
- Creación, modificación o eliminación de roles.
- Asignación de roles distintos al rol de vendedor.
- Mantenimiento del catálogo de productos.
- Mantenimiento de categorías, subcategorías y marcas.
- Mantenimiento de precios y características técnicas.
- Gestión de proveedores.
- Registro de compras a proveedores.
- Reposición de existencias mediante compras.
- Registro de ingresos de mercadería al almacén.
- Ajustes manuales de inventario.
- Administración integral de almacenes.
- Ventas al crédito.
- Financiamiento, cuotas e intereses.
- Gestión de devoluciones de dinero a los clientes.
- Facturación electrónica.
- Integración con los servicios de SUNAT.
- Emisión de notas de crédito.
- Emisión de notas de débito.

La gestión de compras, reposición de existencias e ingresos de mercadería será responsabilidad de un módulo de compras independiente.

La generación de boletas y facturas estará limitada al procesamiento interno y a la generación de documentos imprimibles.

## 4. Autenticación y autorización

El sistema deberá contar con un mecanismo de autenticación que permita a los empleados autorizados acceder mediante sus credenciales de usuario y contraseña.

Las credenciales deberán corresponder a los empleados previamente registrados en la base de datos de VentasTec.

Durante el inicio de sesión, el sistema deberá verificar:

- Que el empleado se encuentre registrado.
- Que las credenciales proporcionadas sean válidas.
- Que el empleado se encuentre activo.
- Que cuente con una asignación vigente del rol correspondiente.

### 4.1. Roles del sistema

| Rol | Responsabilidades |
|---|---|
| Administrador | Gestionar las asignaciones del rol de vendedor, consultar operaciones comerciales y generar reportes generales. |
| Vendedor | Gestionar clientes, consultar productos, registrar ventas, aplicar descuentos, registrar pagos, anular ventas y generar comprobantes. |

El administrador será el único usuario autorizado para asignar y finalizar el rol de vendedor.

El rol de administrador deberá encontrarse previamente asignado mediante un proceso externo al sistema.

El sistema no deberá proporcionar funcionalidades para crear, modificar o eliminar roles.

### 4.2. Control de acceso

El acceso a las funcionalidades deberá encontrarse restringido de acuerdo con los roles vigentes del empleado autenticado.

La autorización deberá verificarse durante la ejecución de cada operación protegida y no únicamente durante el inicio de sesión.

## 5. Gestión de vendedores

VentasTec dispone de una base de datos de empleados previamente registrados, cuya información será utilizada para identificar a los empleados que podrán desempeñar el rol de vendedor.

El sistema no será responsable del mantenimiento de los datos personales, laborales ni de las credenciales de los empleados.

### 5.1. Consulta de empleados

El administrador deberá poder consultar los empleados existentes mediante los siguientes criterios:

- Código de empleado.
- Tipo y número de documento de identidad.
- Nombres y apellidos.
- Estado laboral.
- Estado de asignación del rol de vendedor.

La información de los empleados deberá presentarse únicamente en modo de consulta.

### 5.2. Asignación del rol de vendedor

El administrador deberá contar con una funcionalidad que permita asignar el rol de vendedor a un empleado previamente registrado.

El sistema deberá verificar que el empleado se encuentre activo y que no cuente con una asignación vigente del rol de vendedor.

Por cada asignación se deberá registrar:

- Código del empleado.
- Código del rol.
- Fecha de inicio.
- Fecha de finalización.
- Estado de la asignación.

La fecha de finalización no tendrá un valor asignado al registrar una nueva asignación de vigencia indefinida.

### 5.3. Finalización del rol de vendedor

Cuando un empleado deje de desempeñar las funciones de vendedor, el administrador deberá registrar la fecha de finalización de la asignación.

Una vez finalizada la vigencia del rol, el empleado no podrá realizar nuevas operaciones comerciales como vendedor.

La finalización del rol no deberá modificar el estado laboral del empleado, afectar otros roles asignados ni eliminar las operaciones comerciales realizadas anteriormente.

### 5.4. Reasignación del rol de vendedor

Un empleado podrá volver a desempeñar el rol de vendedor después de haber finalizado una asignación anterior.

En este caso, el sistema deberá generar un nuevo registro de asignación, conservando el historial de los periodos anteriores.

### 5.5. Reglas de negocio

- Solo el administrador podrá asignar o finalizar el rol de vendedor.
- Solo se podrá asignar el rol a empleados existentes y activos.
- Un empleado no podrá tener más de una asignación vigente del rol de vendedor.
- No deberán existir periodos de asignación superpuestos.
- La fecha de finalización no podrá ser anterior a la fecha de inicio.
- Las asignaciones finalizadas no deberán eliminarse físicamente.
- Un empleado inactivo no podrá realizar ventas.
- La finalización del rol no deberá afectar el historial de ventas y comprobantes.
- No existirá una cantidad máxima de vendedores autorizados simultáneamente.

## 6. Gestión de clientes

Todo cliente que desee realizar una compra en VentasTec deberá encontrarse previamente registrado en el sistema.

El vendedor deberá identificar al cliente mediante su tipo y número de documento de identidad.

Si el cliente no se encuentra registrado, deberá proceder con su registro antes de confirmar la venta.

### 6.1. Información del cliente

| Campo | Obligatoriedad |
|---|---|
| Código de cliente | Generado por el sistema. |
| Tipo de documento de identidad | Obligatorio. |
| Número de documento de identidad | Obligatorio. |
| Nombre completo o razón social | Obligatorio. |
| Tipo de cliente (Natural, Jurídico) | Obligatorio. |
| Dirección | Obligatorio. |
| Código de ubigeo | Obligatorio. |
| Teléfono fijo | Opcional. |
| Número de celular | Opcional. |
| Correo electrónico | Opcional. |
| Estado | Asignado por el sistema. |

Si bien los datos de contacto son opcionales, el vendedor deberá procurar obtener dicha información, especialmente cuando se realicen ventas telefónicas (WhatsApp, llamada). 

### 6.2. Tipos de documentos de identidad

| Código | Descripción |
|---|---|
| DNI | Documento Nacional de Identidad. |
| RUC | Registro Único de Contribuyentes. |
| CE | Carné de Extranjería. |
| PAS | Pasaporte. |

### 6.3. Registro de clientes según el tipo de persona

El sistema debe permitir el registro de clientes, diferenciando entre personas naturales y personas jurídicas, de acuerdo con las siguientes reglas de negocio:

1. Persona natural:
- El registro del RUC es opcional.
- El registro del nombre completo es obligatorio, independientemente de si el cliente cuenta o no con RUC.
- El nombre completo debe registrarse respetando el siguiente orden: primero los apellidos y posteriormente los nombres.
- Ejemplo: PÉREZ GARCÍA JUAN CARLOS.
2. Persona jurídica:
- El registro del RUC es obligatorio.
- El nombre completo del cliente debe corresponder a su razón social registrada ante la SUNAT.
- Ejemplo: DISTRIBUIDORA COMERCIAL DEL PERÚ S.A.C..

El sistema debe validar la obligatoriedad de los campos según el tipo de persona seleccionado e impedir el registro o la actualización del cliente cuando no se cumplan las reglas establecidas.

### 6.4. Consulta y actualización de clientes

El sistema deberá permitir consultar y actualizar la información de los clientes registrados.

Las modificaciones realizadas no deberán alterar la información histórica de las ventas y comprobantes emitidos anteriormente.

### 6.5. Gestión de ubigeos

El sistema deberá utilizar el catálogo de ubigeos existente en la base de datos.

Durante el registro de un cliente, deberá facilitar la selección del departamento, provincia y distrito correspondiente a su dirección.

No se permitirá el mantenimiento del catálogo de ubigeos.

### 6.6. Reglas de negocio

- No se permitirá registrar clientes duplicados con el mismo tipo y número de documento.
- Los datos obligatorios deberán encontrarse completos.
- El documento de identidad deberá cumplir con el formato correspondiente.
- El ubigeo deberá corresponder a una ubicación válida.
- Solo los clientes activos podrán realizar nuevas compras.
- Un cliente podrá realizar múltiples compras.
- Toda venta deberá estar asociada a un cliente registrado.
- Para solicitar una factura, el cliente deberá encontrarse registrado con RUC.

## 7. Consulta del catálogo de productos

VentasTec dispone de un catálogo de productos previamente registrado en la base de datos.

Cada producto deberá encontrarse asociado obligatoriamente a una categoría, una subcategoría y una marca.

### 7.1. Información general del producto

El sistema deberá permitir consultar:

- Código de producto.
- Descripción completa.
- Descripción corta.
- Modelo.
- Categoría.
- Subcategoría.
- Marca.
- Unidad de medida.
- Moneda.
- Precio unitario de venta.
- Stock disponible.
- Estado del producto.
- Características técnicas.

### 7.2. Características técnicas

Cada producto podrá contar con diferentes características técnicas, dependiendo de su naturaleza, categoría, marca y modelo.

El sistema deberá presentar dinámicamente las características asociadas a cada producto mediante una ficha técnica.

**Ejemplo:**

| Ítem | Característica | Valor |
|---|---|---|
| 1 | Procesador | AMD Ryzen 5 |
| 2 | Memoria RAM | 16 GB DDR4 |
| 3 | Almacenamiento | 512 GB SSD |
| 4 | Pantalla | 15.6 pulgadas |
| 5 | Sistema operativo | Windows 11 |

### 7.3. Búsqueda de productos

El sistema deberá permitir realizar búsquedas utilizando diferentes criterios:

- Código de producto.
- Descripción completa o parcial.
- Categoría.
- Subcategoría.
- Marca.
- Rango de precios.
- Disponibilidad de stock.
- Estado.

### 7.4. Precio de venta

Todos los precios de venta registrados en el catálogo de productos incluirán el IGV.

El precio mostrado al vendedor y al cliente corresponderá al precio final del producto.

El vendedor no podrá modificar directamente el precio unitario durante el registro de una venta.

Cuando se requiera reducir el importe de la operación, deberá utilizarse la funcionalidad de descuento sobre el total de la venta.

### 7.5. Reglas de negocio

- El catálogo de productos será de solo consulta, excepto por las actualizaciones automáticas de stock.
- No se permitirá registrar, modificar ni eliminar productos.
- No se permitirá modificar los precios unitarios.
- No se permitirá modificar manualmente las existencias.
- Los productos inactivos no podrán venderse.
- Los productos sin stock podrán consultarse, pero no podrán venderse.
- La cantidad solicitada no podrá superar el stock disponible.

## 8. Gestión de ventas

Los empleados activos que cuenten con una asignación vigente del rol de vendedor serán responsables de registrar las operaciones comerciales.

Toda venta deberá estar asociada obligatoriamente a un cliente registrado y al vendedor responsable.

Una venta deberá contener como mínimo un producto y podrá incluir diferentes productos y cantidades.

### 8.1. Modalidades de atención

| Código propuesto | Modalidad | Descripción |
|---|---|---|
| PR | Presencial | El cliente acude a la tienda y generalmente realiza el pago total al momento de la compra. |
| TE | Telefónica | El cliente solicita productos por teléfono (WhatsApp, llamada) y podrá realizar el pago total, abonos parciales o completar el pago posteriormente. |

Independientemente de la modalidad de atención, todas las ventas serán al contado.

Una venta pendiente no constituirá una operación de crédito, debido a que no contempla financiamiento, cuotas programadas ni intereses.

### 8.2. Proceso de registro de una venta

1. El vendedor inicia sesión en el sistema.
2. El sistema verifica la vigencia del rol de vendedor.
3. El vendedor identifica al cliente.
4. Si el cliente no se encuentra registrado, procede con su registro.
5. El vendedor selecciona la modalidad de atención (Por defecto Presencial).
6. Consulta y selecciona los productos solicitados.
7. Registra las cantidades requeridas.
8. El sistema obtiene los precios unitarios vigentes.
9. El sistema valida la disponibilidad de stock.
10. El sistema calcula el importe bruto de la venta.
11. El vendedor registra el descuento, cuando corresponda.
12. El sistema calcula el importe final.
13. El vendedor selecciona el tipo de comprobante solicitado.
14. El vendedor registra el pago inicial, cuando corresponda.
15. El sistema determina automáticamente el estado de la venta.
16. El vendedor confirma la operación.
17. El sistema registra la venta, su detalle y los pagos correspondientes.
18. El sistema actualiza automáticamente las existencias.
19. Si la venta se encuentra totalmente pagada, el sistema genera el comprobante correspondiente.

### 8.3. Información general de la venta

| Campo | Descripción |
|---|---|
| Código de venta | Identificador único de la operación. |
| Código de cliente | Cliente que realiza la compra. |
| Código de empleado | Vendedor responsable. |
| Fecha de venta | Momento de confirmación de la operación. |
| Modalidad de atención | Presencial o telefónica. |
| Moneda | Moneda utilizada en la operación. |
| Importe bruto | Suma de los importes de los productos, incluyendo IGV. |
| Descuento | Importe monetario descontado. |
| Total | Importe final después del descuento. |
| Importe pagado | Suma de los pagos válidos registrados. |
| Saldo pendiente | Importe pendiente de pago para una venta vigente. |
| Estado | Pendiente, pagado o anulado. |
| Fecha de estado | Fecha de actualización de estado |
| Responsable de cambio de estado | Empleado responsable del cambio de estado de la venta |
| Motivo de anulación | Motivo por el cual se cancela la venta. |

El código del vendedor deberá obtenerse automáticamente a partir del usuario autenticado.

### 8.4. Detalle de la venta

Por cada producto incluido en la venta se deberá registrar:

- Código de venta.
- Código de producto.
- Cantidad adquirida.
- Moneda.
- Precio unitario de venta, incluyendo IGV.

El sistema deberá conservar el precio unitario aplicado al momento de confirmar la venta.

Las modificaciones posteriores de los precios del catálogo no deberán afectar la información histórica.

### 8.5. Inmutabilidad de una venta confirmada

Una vez confirmada una venta, no se deberá permitir modificar directamente:

- El cliente asociado.
- Los productos incluidos.
- Las cantidades adquiridas.
- Los precios unitarios.
- El descuento.
- El importe final.

Cuando se requiera modificar las condiciones comerciales de una venta confirmada, deberá anularse la operación y registrarse una nueva venta, considerando las restricciones correspondientes.

El registro de nuevos pagos sobre una venta pendiente no constituirá una modificación de sus condiciones comerciales.

## 9. Cálculo de los importes de la venta

### 9.1. Consideraciones generales

Todos los precios de venta de los productos incluyen IGV.

La tasa de IGV utilizada por el sistema será del 18 %.

Los cálculos monetarios deberán realizarse utilizando aritmética decimal exacta.

Todos los importes monetarios deberán expresarse con dos decimales.

### 9.2. Importe por producto

El importe correspondiente a cada producto se calculará mediante la siguiente fórmula:

Importe del producto = Redondear(Cantidad × Precio unitario, 2)

El precio unitario incluye IGV.

### 9.3. Importe bruto de la venta

El importe bruto corresponderá a la suma de los importes de todos los productos incluidos en la venta.

Importe bruto = Suma de los importes de los productos

### 9.4. Descuento sobre la venta

El sistema deberá permitir aplicar un descuento monetario sobre el importe bruto de la venta.

El descuento no se aplicará como porcentaje ni individualmente sobre cada producto.

Total de venta = Importe bruto − Descuento

### 9.5. Validaciones del descuento

El descuento deberá cumplir las siguientes condiciones:

- Deberá ser mayor o igual a cero.
- Deberá expresarse con dos decimales.
- Deberá corresponder a la misma moneda de la venta.
- Deberá ser estrictamente menor que el importe bruto.
- No deberá generar un importe final negativo.
- No deberá generar un importe final igual a cero.
- Deberá quedar registrado como parte de la información histórica.
- No podrá modificarse después de confirmar la venta.

El importe final de toda venta deberá ser estrictamente mayor que cero.

**Ejemplos:**

| Importe bruto | Descuento | Total | Resultado |
|---:|---:|---:|---|
| 1,000.00 | 0.00 | 1,000.00 | Permitido |
| 1,000.00 | 20.00 | 980.00 | Permitido |
| 1,000.00 | 999.99 | 0.01 | Permitido |
| 1,000.00 | 1,000.00 | 0.00 | Rechazado |
| 1,000.00 | 1,100.00 | -100.00 | Rechazado |
| 1,000.00 | -20.00 | 1,020.00 | Rechazado |

### 9.6. Cálculo de importes para boletas

Cuando corresponda generar una boleta de venta, el sistema no deberá calcular ni desagregar el importe correspondiente al IGV.

La boleta deberá mostrar:

- Precios unitarios incluyendo IGV.
- Importes por producto.
- Importe bruto.
- Descuento aplicado.
- Total final de la venta.

El hecho de no desagregar el IGV no significa que la operación se encuentre exonerada del impuesto, debido a que este ya se encuentra incluido en los precios.

### 9.7. Cálculo de importes para facturas

El cálculo del IGV deberá realizarse únicamente cuando corresponda generar una factura.

El subtotal sin IGV deberá calcularse utilizando el importe final de la venta, después de aplicar el descuento.

Subtotal sin IGV = Redondear(Total de venta / 1.18, 2)

IGV = Redondear(Total de venta − Subtotal sin IGV, 2)

Total de factura = Subtotal sin IGV + IGV

El cálculo del IGV mediante diferencia permitirá garantizar que el subtotal más el impuesto coincidan exactamente con el importe final de la venta.

No se deberá adicionar nuevamente el 18 % al precio de los productos, debido a que dicho precio ya incluye el impuesto.

### 9.8. Ejemplo integral

| Concepto | Importe |
|---|---:|
| Importe bruto | S/ 1,110.00 |
| Descuento | S/ 20.00 |
| Total de venta | S/ 1,090.00 |

Si el cliente solicita una boleta, se mostrará el importe final de S/ 1,090.00 sin desagregar el IGV.

Si el cliente solicita una factura, se calcularán los siguientes importes:

| Concepto | Importe |
|---|---:|
| Subtotal sin IGV | S/ 923.73 |
| IGV (18 %) | S/ 166.27 |
| Total de factura | S/ 1,090.00 |

En ambos casos, el importe que deberá pagar el cliente será el mismo.

## 10. Política de redondeo monetario

El sistema deberá aplicar el método de redondeo común o simétrico, denominado técnicamente HALF_UP.

Este método consiste en incrementar en una unidad el último dígito que se desea conservar cuando el siguiente dígito sea igual o superior a cinco.

Cuando el siguiente dígito sea inferior a cinco, el último dígito conservado permanecerá sin modificaciones.

Para valores negativos, cuando se utilicen en cálculos internos, los valores intermedios se redondearán alejándose de cero.

### 10.1. Ejemplos

| Valor original | Decimales | Resultado |
|---:|---:|---:|
| 2.46 | 1 | 2.5 |
| 2.43 | 1 | 2.4 |
| 10.124 | 2 | 10.12 |
| 10.125 | 2 | 10.13 |
| 10.126 | 2 | 10.13 |
| 100.995 | 2 | 101.00 |
| 150.004 | 2 | 150.00 |
| 150.005 | 2 | 150.01 |

### 10.2. Aplicación del redondeo

El redondeo deberá aplicarse en:

- Los importes correspondientes a cada producto.
- El subtotal de las facturas.
- El importe del IGV.
- El importe final de la venta, cuando corresponda.
- Otros importes derivados de cálculos monetarios.

Los cálculos intermedios deberán mantener una precisión suficiente para evitar diferencias ocasionadas por redondeos prematuros.

No se deberán utilizar tipos de datos de punto flotante, como FLOAT o DOUBLE, para representar importes monetarios.

## 11. Gestión de pagos

Todas las ventas realizadas por VentasTec serán al contado.

Sin embargo, una venta podrá confirmarse sin que el cliente haya realizado el pago total de la operación.

El sistema deberá permitir registrar ventas con:

- Pago total.
- Pago parcial.
- Sin pago inicial.

Una venta podrá tener cero, uno o múltiples pagos registrados.

### 11.1. Registro de pagos

Se deberá implementar una entidad denominada PAGOS_VENTA, destinada a almacenar individualmente los pagos realizados por los clientes.

Por cada pago se deberá registrar:

| Campo | Descripción |
|---|---|
| Código de venta | Venta a la cual corresponde el pago. |
| Código de empleado | Empleado responsable de registrar el pago. |
| Fecha de pago | Fecha en que se registra el pago. |
| Medio de pago | Medio utilizado por el cliente. |
| Moneda | Moneda del pago. |
| Importe | Importe pagado. |
| Saldo | Saldo pendiente para cubrir la venta. |
| Comentario | Información adicional. |

### 11.2. Medios de pago

Inicialmente, se deberán considerar los siguientes medios de pago:

| Código propuesto | Medio de pago |
|---|---|
| EF | Efectivo. |
| TR | Transferencia bancaria. |

El diseño deberá permitir incorporar otros medios de pago posteriormente.

### 11.3. Registro del pago inicial

Durante el registro de una venta, el vendedor podrá registrar el importe recibido inicialmente del cliente.

Si el importe recibido corresponde al total de la venta, esta se registrará en estado pagado.

Si el importe recibido es inferior al total, la venta se registrará en estado pendiente.

Si el cliente no realiza ningún pago inicial, no deberá generarse un registro de pago por importe cero.

### 11.4. Registro de abonos parciales

Cuando una venta se encuentre pendiente de pago, el vendedor podrá registrar los abonos adicionales realizados por el cliente.

Cada abono deberá almacenarse como un registro independiente en PAGOS_VENTA.

No se deberá sobrescribir ni reemplazar la información de los pagos anteriores.

El registro de un abono no deberá generar una nueva venta ni modificar nuevamente las existencias.

### 11.5. Cálculo del importe pagado

El importe pagado corresponderá a la suma de todos los pagos válidos registrados para la venta.

Importe pagado = Suma de los pagos válidos

### 11.6. Cálculo del saldo pendiente

Para una venta vigente, el saldo pendiente se calculará mediante la siguiente fórmula:

Saldo pendiente = Total de venta − Importe pagado

Cuando el saldo pendiente sea igual a cero, el sistema deberá actualizar automáticamente el estado de la venta a pagado.

### 11.7. Plazo para completar el pago

No existirá un plazo máximo establecido para que el cliente complete el pago de una venta pendiente.

La permanencia de una venta en estado pendiente quedará a criterio del vendedor.

El sistema no deberá:

- Anular automáticamente ventas pendientes por antigüedad.
- Aplicar penalidades por demora.
- Generar intereses.
- Establecer fechas de vencimiento obligatorias.
- Generar cronogramas de cuotas.
- Liberar automáticamente las existencias comprometidas.

El vendedor podrá consultar la antigüedad de las ventas pendientes y decidir si mantiene o anula la operación.

### 11.8. Reglas de negocio

- Todo pago deberá estar asociado a una venta existente.
- El importe del pago deberá ser mayor que cero.
- El pago deberá expresarse en la misma moneda de la venta.
- El importe aplicado no podrá superar el saldo pendiente.
- No se permitirá registrar pagos para ventas anuladas.
- No se permitirá registrar nuevos pagos para ventas totalmente pagadas.
- Se deberá conservar el historial de todos los pagos registrados.
- Se deberá prevenir el registro duplicado de transferencias.
- Los pagos parciales no deberán modificar el stock.
- El pago final deberá actualizar automáticamente el estado de la venta.
- La devolución de dinero al cliente estará fuera del alcance del sistema.

## 12. Estados de una venta

El sistema deberá considerar los siguientes estados:

| Código | Estado | Descripción |
|---|---|---|
| PE | Pendiente | Venta confirmada cuyo importe no ha sido pagado totalmente. |
| PA | Pagado | Venta cuyo importe ha sido pagado en su totalidad. |
| AN | Anulado | Venta cuya operación comercial ha sido cancelada. |

### 12.1. Estado pendiente

Una venta se registrará en estado pendiente cuando el importe pagado al momento de su confirmación sea inferior al total de la operación.

Una venta pendiente podrá contar con cero, uno o múltiples abonos.

Al confirmar una venta pendiente, el sistema deberá descontar inmediatamente las cantidades correspondientes del stock.

No se deberá generar una boleta ni factura mientras exista un saldo pendiente.

La venta podrá permanecer en este estado por tiempo indefinido, hasta que el cliente complete el pago o el vendedor decida anularla.

### 12.2. Estado pagado

Una venta se registrará inicialmente en estado pagado cuando el cliente cancele la totalidad del importe al momento de confirmar la operación.

Este será el comportamiento habitual de las ventas presenciales.

Una venta pendiente también pasará automáticamente al estado pagado cuando el cliente complete el importe total de la operación.

Al pasar al estado pagado, el sistema deberá generar automáticamente el comprobante correspondiente.

El cambio de estado de pendiente a pagado no deberá generar una nueva actualización del stock.

### 12.3. Estado anulado

Una venta podrá pasar al estado anulado cuando el vendedor decida cancelar la operación comercial.

La anulación deberá restituir automáticamente las cantidades descontadas del stock como consecuencia de la confirmación de la venta.

Las ventas anuladas deberán conservarse como parte del historial comercial.

No se permitirá reactivar una venta anulada.

### 12.4. Transiciones permitidas

| Estado inicial | Estado final | Condición |
|---|---|---|
| Nueva venta | Pendiente | Pago inicial inferior al total. |
| Nueva venta | Pagado | Pago total de la operación. |
| Pendiente | Pendiente | Registro de un abono parcial. |
| Pendiente | Pagado | Pago del saldo restante. |
| Pendiente | Anulado | Cancelación de la operación. |
| Pagado | Anulado | Cancelación de la operación comercial. |

No se permitirá cambiar una venta pagada al estado pendiente.

No se permitirá cambiar una venta anulada a otro estado.

## 13. Control de existencias

El sistema deberá actualizar automáticamente las existencias como resultado de las operaciones de venta y anulación.

El sistema no será responsable de administrar los ingresos de mercadería, las compras a proveedores ni la reposición de existencias.

### 13.1. Actualización por confirmación de venta

Al confirmar una venta, el sistema deberá descontar las cantidades correspondientes a todos los productos incluidos en la operación.

La actualización deberá realizarse independientemente de que la venta se registre en estado pendiente o pagado.

Stock resultante = Stock actual − Cantidad vendida

### 13.2. Actualización por registro de pagos

El registro de abonos parciales no deberá modificar las existencias.

El cambio de estado de pendiente a pagado tampoco deberá generar una actualización adicional de stock.

### 13.3. Actualización por anulación

Cuando una venta sea anulada, el sistema deberá revertir el descuento de existencias realizado originalmente.

Stock resultante = Stock actual + Cantidad registrada en la venta anulada

Esta operación corresponde exclusivamente a la reversión del movimiento generado por la venta original y no constituye una reposición de mercadería mediante compras.

### 13.4. Control de concurrencia

El sistema deberá garantizar que las operaciones realizadas simultáneamente por diferentes vendedores no generen inconsistencias en las existencias.

La validación y actualización del stock deberá realizarse dentro de una misma transacción de base de datos.

### 13.5. Reglas de negocio

- El stock deberá validarse al confirmar la venta.
- No se permitirá generar existencias negativas.
- El stock deberá descontarse una sola vez por cada venta confirmada.
- Las ventas pendientes y pagadas afectarán las existencias de la misma manera.
- Los pagos parciales no modificarán las existencias.
- El pago total de una venta pendiente no modificará las existencias.
- La anulación deberá revertir el descuento de stock original.
- Una venta anulada no podrá generar una segunda reversión de existencias.
- No se permitirá modificar manualmente el stock.
- La reposición de existencias mediante compras estará fuera del alcance.

## 14. Anulación de ventas

El sistema deberá proporcionar una funcionalidad que permita anular una venta previamente confirmada.

Se podrán anular ventas pendientes y pagadas.

### 14.1. Proceso de anulación

1. El vendedor consulta la venta.
2. El sistema verifica que la venta se encuentre pendiente o pagada.
3. El sistema consulta los pagos registrados.
4. El sistema identifica si existe un comprobante asociado.
5. El vendedor registra el motivo de la anulación.
6. El vendedor confirma la anulación.
7. El sistema actualiza el estado de la venta a anulado.
8. El sistema revierte el descuento de existencias realizado originalmente.
9. El sistema registra el empleado responsable y la fecha y hora de anulación.
10. El sistema conserva el historial de pagos y comprobantes.

### 14.2. Información de la anulación

Se deberá registrar como mínimo:

- Código de venta.
- Código del empleado responsable.
- Fecha y hora de anulación.
- Motivo de la anulación.
- Estado anterior de la venta.

### 14.3. Tratamiento de pagos registrados

Cuando una venta anulada cuente con pagos parciales o totales, el sistema deberá conservar los registros correspondientes.

El sistema no deberá eliminar los pagos ni generar automáticamente operaciones de devolución de dinero.

La devolución de los importes recibidos será gestionada mediante procedimientos externos al sistema de ventas.

Los pagos registrados deberán permanecer disponibles para fines de consulta y trazabilidad.

La venta anulada no deberá generar un saldo exigible al cliente.

### 14.4. Tratamiento de comprobantes

Si la venta anulada cuenta con un comprobante generado, este deberá conservarse como parte del historial de la operación.

El sistema deberá permitir identificar que el comprobante se encuentra asociado a una venta anulada.

No se deberán generar notas de crédito ni notas de débito.

La anulación interna de una venta no implica la anulación tributaria del comprobante asociado.

El tratamiento tributario de los comprobantes correspondientes a ventas anuladas será responsabilidad de procedimientos externos.

### 14.5. Reglas de negocio

- Solo se podrán anular ventas pendientes o pagadas.
- El motivo de anulación será obligatorio.
- Una venta no podrá anularse más de una vez.
- No se permitirá eliminar físicamente una venta anulada.
- No se permitirá registrar nuevos pagos sobre una venta anulada.
- No se permitirá generar nuevos comprobantes sobre una venta anulada.
- La anulación no deberá eliminar el historial de pagos.
- La devolución de dinero estará fuera del alcance.
- La anulación y la reversión del descuento de stock deberán ejecutarse dentro de una misma transacción.

## 15. Gestión de comprobantes de pago

El sistema deberá permitir generar los siguientes tipos de comprobantes:

| Código | Tipo de comprobante |
|---|---|
| BO | Boleta de venta. |
| FA | Factura. |

### 15.1. Selección del comprobante

Durante el registro de una venta, el vendedor deberá seleccionar el tipo de comprobante solicitado por el cliente.

Cuando el cliente se encuentre registrado con un documento diferente de RUC, únicamente se permitirá seleccionar una boleta de venta.

Cuando el cliente se encuentre registrado con RUC, se podrá seleccionar una boleta o factura.

El tipo de comprobante solicitado deberá quedar registrado en la venta, aunque esta se encuentre pendiente de pago.

### 15.2. Momento de generación del comprobante

El comprobante deberá generarse únicamente cuando la venta se encuentre totalmente pagada.

Se deberán considerar los siguientes escenarios:

**Escenario 1: venta con pago total**

Cuando el cliente pague la totalidad del importe al momento de confirmar la venta, el sistema deberá registrar la operación en estado pagado y generar inmediatamente el comprobante correspondiente.

**Escenario 2: venta sin pago inicial**

Cuando la venta se confirme sin pago inicial, deberá registrarse en estado pendiente.

No se deberá generar ningún comprobante de pago.

**Escenario 3: venta con pago parcial**

Cuando la venta se confirme con un abono parcial, deberá registrarse en estado pendiente.

No se deberá generar ningún comprobante de pago.

**Escenario 4: pago del saldo restante**

Cuando el cliente complete el importe total de una venta pendiente, el sistema deberá actualizar automáticamente su estado a pagado y generar el comprobante correspondiente.

### 15.3. Generación de boletas

La boleta deberá mostrar los precios unitarios incluyendo IGV, las cantidades, los importes por producto, el importe bruto, el descuento y el importe final de la venta.

No se deberá calcular ni desagregar el IGV.

### 15.4. Generación de facturas

La factura deberá generarse únicamente para clientes registrados con RUC que hayan solicitado dicho comprobante.

El sistema deberá calcular el subtotal sin IGV y el importe correspondiente al impuesto del 18 %, utilizando el importe final de la venta después de aplicar el descuento.

### 15.5. Información general del comprobante

Por cada comprobante se deberá registrar:

- Código del comprobante.
- Código de venta.
- Código de cliente.
- Código de empleado responsable.
- Tipo de comprobante.
- Serie.
- Número correlativo.
- Fecha de emisión.
- Tipo y número de documento del cliente.
- Nombre completo o razón social.
- Dirección.
- Código de ubigeo.
- Moneda.
- Importe bruto.
- Descuento.
- Subtotal sin IGV, cuando corresponda.
- IGV, cuando corresponda.
- Importe total.

### 15.6. Detalle del comprobante

Por cada producto se deberá registrar:

- Código del comprobante.
- Código de producto.
- Descripción del producto.
- Cantidad.
- Precio unitario aplicado.
- Importe correspondiente.

La información deberá corresponder al detalle de la venta original.

### 15.7. Control de series y correlativos

El sistema deberá utilizar el catálogo de documentos existente para administrar los tipos de comprobantes, sus series y números correlativos.

La numeración deberá generarse automáticamente.

El número correlativo deberá asignarse únicamente cuando se genere efectivamente el comprobante.

Las ventas pendientes no deberán consumir números correlativos.

### 15.8. Consulta e impresión

El sistema deberá permitir:

- Consultar comprobantes generados.
- Visualizar el detalle del comprobante.
- Imprimir y reimprimir comprobantes.
- Consultar la venta asociada.
- Identificar comprobantes asociados a ventas anuladas.

La reimpresión no deberá generar un nuevo comprobante ni consumir un nuevo número correlativo.

### 15.9. Reglas de negocio

- Solo las ventas totalmente pagadas podrán generar comprobantes.
- Toda venta pagada deberá contar con su comprobante correspondiente.
- Una venta pendiente no podrá generar una boleta ni factura.
- Una venta anulada no podrá generar nuevos comprobantes.
- Se deberá generar un único comprobante por venta.
- Solo se permitirá generar facturas para clientes registrados con RUC.
- El IGV se calculará únicamente para las facturas.
- Los importes del comprobante deberán coincidir con los de la venta.
- Los comprobantes deberán conservarse como parte del historial.
- No se contempla la facturación electrónica.
- No se contempla la emisión de notas de crédito ni débito.

## 16. Consultas y reportes

El sistema deberá proporcionar funcionalidades de consulta y generación de reportes para realizar el seguimiento de las operaciones comerciales.

| N.º | Reporte |
|---|---|
| 1 | Vendedores con asignación vigente. |
| 2 | Historial de asignaciones del rol de vendedor. |
| 3 | Ventas por fecha o rango de fechas. |
| 4 | Ventas por vendedor. |
| 5 | Ventas por cliente. |
| 6 | Ventas presenciales. |
| 7 | Ventas telefónicas. |
| 8 | Ventas pendientes de pago. |
| 9 | Antigüedad de ventas pendientes. |
| 10 | Ventas pagadas. |
| 11 | Ventas anuladas. |
| 12 | Ventas con descuentos. |
| 13 | Resumen de descuentos aplicados. |
| 14 | Pagos recibidos por fecha. |
| 15 | Pagos por medio de pago. |
| 16 | Historial de pagos de una venta. |
| 17 | Saldos pendientes de ventas vigentes. |
| 18 | Pagos asociados a ventas anuladas. |
| 19 | Ventas por categoría, subcategoría y marca. |
| 20 | Productos más vendidos. |
| 21 | Productos con stock disponible. |
| 22 | Productos sin stock. |
| 23 | Boletas generadas. |
| 24 | Facturas generadas. |
| 25 | Comprobantes asociados a ventas anuladas. |
| 26 | Historial de compras de un cliente. |

Los reportes deberán diferenciar los importes de las ventas, los pagos efectivamente registrados y los saldos pendientes.

Los pagos correspondientes a ventas anuladas deberán identificarse de manera independiente, debido a que el sistema no administrará las devoluciones de dinero.

## 17. Requerimientos no funcionales

### 17.1. Seguridad

El sistema deberá implementar mecanismos de autenticación y autorización basados en roles.

Las contraseñas deberán almacenarse utilizando mecanismos seguros de hash.

La finalización del rol de vendedor deberá impedir que el empleado continúe realizando operaciones comerciales, incluso si mantiene una sesión iniciada.

### 17.2. Integridad de la información

El sistema deberá garantizar la consistencia de las relaciones entre empleados, clientes, productos, ventas, pagos y comprobantes.

Se deberán implementar restricciones que impidan:

- Registros duplicados.
- Importes monetarios inválidos.
- Ventas con importes finales menores o iguales a cero.
- Pagos superiores al saldo pendiente.
- Existencias negativas.
- Comprobantes duplicados.
- Asignaciones duplicadas del rol de vendedor.

### 17.3. Transaccionalidad

La confirmación de una venta deberá ejecutarse mediante una transacción de base de datos que comprenda:

- Registro de la cabecera de la venta.
- Registro del detalle.
- Registro de los pagos iniciales.
- Actualización de existencias.
- Determinación del estado.
- Generación del comprobante, cuando corresponda.

El registro de un pago adicional deberá comprender:

- Validación del saldo pendiente.
- Registro del pago.
- Actualización del importe acumulado y saldo, cuando estos se almacenen.
- Actualización del estado de la venta.
- Generación del comprobante cuando se complete el pago.

La anulación deberá comprender:

- Validación del estado de la venta.
- Registro de los datos de anulación.
- Actualización del estado.
- Reversión del descuento de existencias.

Si se produce un error durante alguna de estas operaciones, el sistema deberá revertir los cambios correspondientes.

### 17.4. Concurrencia

El sistema deberá garantizar la consistencia de las operaciones realizadas simultáneamente por múltiples usuarios.

Se deberán evitar:

- Sobreventa de productos.
- Pagos duplicados.
- Pagos superiores al saldo pendiente.
- Anulaciones duplicadas.
- Reversiones duplicadas de stock.
- Generación duplicada de comprobantes.
- Correlativos duplicados.

### 17.5. Precisión monetaria

El sistema deberá utilizar tipos de datos decimales exactos y aplicar uniformemente el método de redondeo HALF_UP.

### 17.6. Trazabilidad

El sistema deberá identificar al usuario responsable de:

- Asignar el rol de vendedor.
- Finalizar el rol de vendedor.
- Registrar una venta.
- Aplicar un descuento.
- Registrar un pago.
- Generar un comprobante.
- Anular una venta.

Asimismo, deberá conservar la fecha y hora de las operaciones correspondientes.

### 17.7. Usabilidad

El sistema deberá contar con una interfaz intuitiva que facilite la atención de clientes y el registro de operaciones comerciales.

### 17.8. Escalabilidad

El sistema deberá permitir incrementar la cantidad de vendedores, clientes, productos, ventas y pagos sin necesidad de modificar su estructura principal.

## 18. Diseño de la base de datos

El sistema deberá utilizar la base de datos denominada BD_VENTASTEC, tomando como referencia las estructuras definidas en el archivo VentasTec.xlsx y las adecuaciones establecidas en el presente requerimiento.

### 18.1. Entidades de consulta

| Entidad | Descripción |
|---|---|
| UBIGEOS | Catálogo de ubicaciones geográficas. |
| EMPLEADOS | Información de empleados existentes. |
| ROLES | Catálogo de roles. |
| CATEGORIAS | Clasificación general de productos. |
| SUBCATEGORIAS | Clasificación específica de productos. |
| MARCAS | Catálogo de marcas. |
| CARACTERISTICAS | Características técnicas de productos. |

### 18.2. Entidades administradas por el sistema

| Entidad | Descripción |
|---|---|
| EMPLEADOS_POR_ROLES | Asignaciones del rol de vendedor. |
| CLIENTES | Información de clientes. |
| VENTAS | Información general de las ventas. |
| DETALLE_VENTA | Productos incluidos en las ventas. |
| PAGOS_VENTA | Pagos totales y abonos parciales. |
| COMPROBANTES | Información general de los comprobantes. |
| DETALLE_COMPROBANTE | Productos incluidos en los comprobantes. |

### 18.3. Entidades con actualización restringida

| Entidad | Actualización permitida |
|---|---|
| PRODUCTOS | Actualización automática de stock por ventas y anulaciones. |
| DOCUMENTOS | Actualización automática de correlativos. |


### 18.4. Adecuaciones a la tabla COMPROBANTES

La tabla COMPROBANTES deberá contemplar los importes bruto, descuento, subtotal sin IGV, IGV y total.

Los campos correspondientes al subtotal sin IGV y al impuesto deberán utilizarse únicamente para las facturas.

Para las boletas, estos campos no serán aplicables.

Se deberá implementar una restricción de unicidad sobre ID_VENTA para garantizar que una venta no genere más de un comprobante.

Asimismo, se deberá garantizar la unicidad de la combinación del tipo de comprobante, serie y número correlativo.

### 18.5. Integridad referencial

El diseño de la base de datos deberá implementar claves primarias, claves foráneas, restricciones de unicidad y restricciones de validación que garanticen la consistencia de la información.

## 19. Criterios de aceptación

| ID | Escenario | Resultado esperado |
|---|---|---|
| CA-001 | Administrador asigna el rol de vendedor. | Asignación registrada. |
| CA-002 | Vendedor intenta asignar roles. | Operación rechazada. |
| CA-003 | Empleado con rol finalizado intenta registrar una venta. | Operación rechazada. |
| CA-004 | Venta presencial con pago total. | Estado pagado, stock actualizado y comprobante generado. |
| CA-005 | Venta telefónica sin pago inicial. | Estado pendiente, stock actualizado y sin comprobante. |
| CA-006 | Venta telefónica con pago parcial. | Estado pendiente, pago registrado y sin comprobante. |
| CA-007 | Registro de múltiples abonos. | Cada abono genera un registro independiente. |
| CA-008 | Registro de un abono parcial adicional. | Saldo actualizado sin modificar stock. |
| CA-009 | Pago del saldo restante. | Estado pagado y comprobante generado automáticamente. |
| CA-010 | Pago superior al saldo pendiente. | Operación rechazada. |
| CA-011 | Registro de pago por importe cero. | Operación rechazada. |
| CA-012 | Venta pendiente durante un periodo prolongado. | Permanece pendiente sin anulación automática. |
| CA-013 | Anulación de venta pendiente. | Estado anulado y reversión del descuento de stock. |
| CA-014 | Anulación de venta con abonos. | Estado anulado, stock revertido y pagos conservados. |
| CA-015 | Anulación de venta pagada. | Estado anulado, stock revertido e historial conservado. |
| CA-016 | Segunda anulación de una misma venta. | Operación rechazada sin modificar stock. |
| CA-017 | Registro de pago sobre una venta anulada. | Operación rechazada. |
| CA-018 | Descuento de S/ 20.00 sobre S/ 1,000.00. | Total de S/ 980.00. |
| CA-019 | Descuento igual al importe bruto. | Operación rechazada. |
| CA-020 | Descuento superior al importe bruto. | Operación rechazada. |
| CA-021 | Descuento negativo. | Operación rechazada. |
| CA-022 | Descuento que genera un total de S/ 0.01. | Operación permitida. |
| CA-023 | Generación de boleta. | Total incluyendo IGV, sin desagregación del impuesto. |
| CA-024 | Generación de factura. | Subtotal e IGV calculados correctamente. |
| CA-025 | Solicitud de factura por cliente con DNI. | Operación rechazada. |
| CA-026 | Generación de comprobante para venta pendiente. | Operación rechazada. |
| CA-027 | Generación de un segundo comprobante para la misma venta. | Operación rechazada. |
| CA-028 | Reimpresión de comprobante. | Se conserva la numeración original. |
| CA-029 | Redondeo de 10.125 a dos decimales. | Resultado 10.13. |
| CA-030 | Redondeo de 10.124 a dos decimales. | Resultado 10.12. |
| CA-031 | Venta con stock insuficiente. | Operación rechazada. |
| CA-032 | Ventas simultáneas sobre el mismo stock. | No se generan existencias negativas. |
| CA-033 | Pagos simultáneos sobre una venta. | No se supera el importe pendiente. |
| CA-034 | Error durante la confirmación de venta. | Reversión de la transacción. |
| CA-035 | Error durante el registro del pago final. | No se generan registros inconsistentes. |
| CA-036 | Error durante la anulación. | Reversión de la transacción. |
| CA-037 | Consulta de ventas de un antiguo vendedor. | Información histórica disponible. |
| CA-038 | Consulta de pagos de una venta anulada. | Historial de pagos disponible. |
| CA-039 | Intento de modificar manualmente el stock. | Operación no permitida. |
| CA-040 | Intento de reactivar una venta anulada. | Operación rechazada. |

## 20. Consideraciones finales

El Sistema de Ventas VentasTec estará orientado exclusivamente a la gestión comercial de la empresa.

El sistema permitirá registrar ventas al contado, gestionar múltiples abonos, controlar los saldos pendientes, aplicar descuentos, actualizar las existencias y generar comprobantes únicamente cuando las ventas se encuentren totalmente pagadas.

No se contemplará la gestión de compras, reposición de mercadería, devoluciones de dinero, facturación electrónica ni emisión de notas de crédito o débito.

La información histórica de empleados, vendedores, clientes, ventas, pagos y comprobantes deberá conservarse, garantizando la trazabilidad de las operaciones realizadas.

Las estructuras físicas de la base de datos deberán adecuarse al modelo existente, incorporando la tabla PAGOS_VENTA y los atributos necesarios para soportar las reglas comerciales establecidas en el presente documento.
