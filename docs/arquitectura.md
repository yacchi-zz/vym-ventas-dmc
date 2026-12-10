# Arquitectura de VentasTecDMC

## Contexto C4

```mermaid
flowchart LR
    Cliente["Cliente de la tienda"]
    Dev["Desarrollador"]
    Agente["Agente IA"]
    Sistema["VentasTecDMC<br/>Sistema de ventas"]

    Cliente -->|"consulta y compra"| Sistema
    Dev -->|"desarrolla y prueba"| Sistema
    Agente -->|"lee, prueba y modifica"| Sistema
```

## Contenedores C4

```mermaid
flowchart LR
    subgraph Sistema["VentasTecDMC"]
    
        Streamlit["Pantalla Streamlit"]
        subgraph API["API FastAPI"]
            Catalogo["Contexto catálogo"]
            Pedidos["Contexto pedidos"]
        end
        SQLite[("SQLite")]

        Streamlit -->|"HTTP"| API
        Catalogo --> SQLite
        Pedidos --> SQLite
    end

    Agente["Agente IA"]
    MCP["Servidores MCP"]

    Agente -->|"escrituras"| API
    Agente -->|"consultas"| MCP
    MCP -->|"solo lectura"| SQLite
```

## Diagrama entidad-relación

El diagrama refleja las tablas y claves foráneas del modelo actual. Los importes se muestran como `REAL`, tal como están definidos hoy en SQLite.

```mermaid
erDiagram
    ubigeos {
        TEXT cod_ubigeo PK
        TEXT departamento
        TEXT provincia
        TEXT distrito
    }

    empleados {
        INTEGER id_empleado PK
        TEXT tipo_documento
        TEXT nro_documento
        TEXT nombres
        TEXT apellidos
        TEXT usuario UK
        TEXT contrasena_hash
        TEXT estado
        TEXT cod_ubigeo FK
    }

    roles {
        INTEGER id_rol PK
        TEXT nombre UK
        TEXT descripcion
    }

    empleados_roles {
        INTEGER id_empleado PK, FK
        INTEGER id_rol PK, FK
        TEXT fecha_inicio PK
        TEXT fecha_fin
        TEXT estado
        INTEGER id_empleado_asignacion FK
        TEXT fecha_asignacion
        INTEGER id_empleado_fin FK
        TEXT fecha_fin_registro
    }

    clientes {
        INTEGER id_cliente PK
        TEXT tipo_documento
        TEXT nro_documento
        TEXT nombre_completo
        TEXT tipo_cliente
        TEXT direccion
        TEXT cod_ubigeo FK
        TEXT telefono
        TEXT celular
        TEXT email
        TEXT estado
    }

    categorias {
        INTEGER id_categoria PK
        TEXT descripcion UK
    }

    subcategorias {
        INTEGER id_subcategoria PK
        INTEGER id_categoria FK
        TEXT descripcion
    }

    marcas {
        INTEGER id_marca PK
        TEXT nombre UK
    }

    productos {
        INTEGER id_producto PK
        TEXT descripcion
        TEXT descripcion_corta
        TEXT modelo
        INTEGER id_subcategoria FK
        INTEGER id_marca FK
        TEXT unidad
        TEXT moneda
        REAL precio
        INTEGER stock
        TEXT estado
    }

    caracteristicas {
        INTEGER id_producto PK, FK
        INTEGER item PK
        TEXT nombre
        TEXT valor
    }

    ventas {
        INTEGER id_venta PK
        INTEGER id_cliente FK
        INTEGER id_empleado FK
        TEXT fecha_venta
        TEXT modalidad
        TEXT tipo_comprobante
        TEXT moneda
        REAL importe_bruto
        REAL descuento
        REAL total
        REAL importe_pagado
        REAL saldo_pendiente
        TEXT estado
        TEXT fecha_estado
        INTEGER id_empleado_estado FK
        TEXT motivo_anulacion
    }

    detalle_venta {
        INTEGER id_venta PK, FK
        INTEGER id_producto PK, FK
        INTEGER cantidad
        TEXT moneda
        REAL precio_unitario
    }

    pagos_venta {
        INTEGER id_pago PK
        INTEGER id_venta FK
        INTEGER id_empleado FK
        TEXT fecha_pago
        TEXT medio_pago
        TEXT moneda
        REAL importe
        TEXT comentario
    }

    tipos_comprobante {
        TEXT codigo PK
        TEXT descripcion UK
        TEXT serie
        INTEGER numero
    }

    comprobantes {
        INTEGER id_comprobante PK
        INTEGER id_venta FK, UK
        INTEGER id_cliente FK
        INTEGER id_empleado FK
        TEXT tipo_comprobante FK
        TEXT serie
        INTEGER numero
        TEXT fecha_emision
        TEXT direccion
        TEXT cod_ubigeo FK
        TEXT moneda
        REAL importe_bruto
        REAL descuento
        REAL subtotal
        REAL igv
        REAL total
        TEXT estado
        TEXT tipo_documento
        TEXT nro_documento
        TEXT nombre_completo
    }

    detalle_comprobante {
        INTEGER id_comprobante PK, FK
        INTEGER id_producto PK, FK
        TEXT descripcion
        INTEGER cantidad
        REAL precio_unitario
        REAL subtotal
    }

    ubigeos o|--o{ empleados : ubica
    ubigeos o|--o{ clientes : ubica
    empleados ||--o{ empleados_roles : tiene
    roles ||--o{ empleados_roles : asigna
    empleados o|--o{ empleados_roles : registra_asignacion
    empleados o|--o{ empleados_roles : registra_finalizacion
    categorias ||--o{ subcategorias : agrupa
    subcategorias ||--o{ productos : clasifica
    marcas ||--o{ productos : identifica
    productos ||--o{ caracteristicas : describe
    clientes ||--o{ ventas : compra
    empleados ||--o{ ventas : registra
    empleados o|--o{ ventas : actualiza_estado
    ventas ||--o{ detalle_venta : contiene
    productos ||--o{ detalle_venta : se_vende
    ventas ||--o{ pagos_venta : recibe
    empleados ||--o{ pagos_venta : registra
    ventas ||--o| comprobantes : genera
    clientes ||--o{ comprobantes : recibe
    empleados ||--o{ comprobantes : emite
    tipos_comprobante ||--o{ comprobantes : clasifica
    ubigeos o|--o{ comprobantes : ubica
    comprobantes ||--o{ detalle_comprobante : contiene
    productos ||--o{ detalle_comprobante : referencia
```

**Restricciones relacionales relevantes:** `empleados_roles` usa clave primaria compuesta (`id_empleado`, `id_rol`, `fecha_inicio`); `detalle_venta` y `detalle_comprobante` tienen claves primarias compuestas por su entidad padre y producto. `empleados` y `clientes` son únicos por (`tipo_documento`, `nro_documento`); `subcategorias` por (`id_categoria`, `descripcion`); y `comprobantes` por (`id_venta`) y (`tipo_comprobante`, `serie`, `numero`). También son únicos `empleados.usuario`, `roles.nombre`, `categorias.descripcion`, `marcas.nombre` y `tipos_comprobante.descripcion`. Los campos `cod_ubigeo` y los responsables de asignación/finalización son opcionales. `ventas.tipo_comprobante` tiene una validación de dominio, pero no una clave foránea a `tipos_comprobante`; esa referencia sí existe para `comprobantes`. La base permite una venta sin comprobante o con uno; la regla de al menos un detalle se valida en la API.

## Componentes de la API (nivel 3)

Vista lógica de los componentes implementados en `app/`.

```mermaid
flowchart LR
    Clientes["Streamlit / clientes HTTP"]

    subgraph API["API FastAPI"]
        RouterAcceso["Autenticación y empleados"]
        RouterCatalogo["Clientes, ubigeos y productos"]
        RouterVentas["Ventas, pagos y comprobantes"]
        RouterReportes["Reportes"]
        Modelos["Esquemas Pydantic"]
        Datos["SQLAlchemy / sesiones"]

        RouterAcceso -->|"valida"| Modelos
        RouterCatalogo -->|"valida y serializa"| Modelos
        RouterVentas -->|"valida y serializa"| Modelos
        RouterReportes -->|"serializa"| Modelos
        RouterAcceso --> Datos
        RouterCatalogo --> Datos
        RouterVentas --> Datos
        RouterReportes --> Datos
    end

    SQLite[("SQLite")]

    Clientes -->|"HTTP"| RouterAcceso
    Clientes -->|"HTTP"| RouterCatalogo
    Clientes -->|"HTTP"| RouterVentas
    Clientes -->|"HTTP"| RouterReportes
    Datos -->|"SQL parametrizado"| SQLite
    SQLite -->|"resultados"| Datos
```
