PRAGMA foreign_keys = ON;

CREATE TABLE ubigeos (
    cod_ubigeo TEXT PRIMARY KEY
        CHECK (length(cod_ubigeo) = 6),
    departamento TEXT NOT NULL
        CHECK (length(departamento) <= 70),
    provincia TEXT
        CHECK (provincia IS NULL OR length(provincia) <= 70),
    distrito TEXT
        CHECK (distrito IS NULL OR length(distrito) <= 70)
);

CREATE TABLE empleados (
    id_empleado INTEGER PRIMARY KEY,
    tipo_documento TEXT NOT NULL
        CHECK (tipo_documento IN ('DNI', 'CE', 'PAS')),
    nro_documento TEXT NOT NULL
        CHECK (length(nro_documento) BETWEEN 1 AND 12),
    nombres TEXT NOT NULL
        CHECK (length(nombres) BETWEEN 1 AND 75),
    apellidos TEXT NOT NULL
        CHECK (length(apellidos) BETWEEN 1 AND 75),
    fecha_nacimiento TEXT,
    sexo TEXT
        CHECK (sexo IS NULL OR sexo IN ('M', 'F')),
    direccion TEXT
        CHECK (direccion IS NULL OR length(direccion) <= 100),
    cod_ubigeo TEXT,
    telefono TEXT
        CHECK (telefono IS NULL OR length(telefono) <= 9),
    celular TEXT
        CHECK (celular IS NULL OR length(celular) <= 9),
    email TEXT
        CHECK (email IS NULL OR length(email) <= 80),
    usuario TEXT NOT NULL UNIQUE
        CHECK (length(usuario) BETWEEN 1 AND 50),
    contrasena_hash TEXT NOT NULL
        CHECK (length(contrasena_hash) BETWEEN 1 AND 255),
    estado TEXT NOT NULL DEFAULT 'A'
        CHECK (estado IN ('A', 'I')),
    UNIQUE (tipo_documento, nro_documento),
    FOREIGN KEY (cod_ubigeo) REFERENCES ubigeos (cod_ubigeo)
);

CREATE TABLE roles (
    id_rol INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE
        CHECK (length(nombre) BETWEEN 1 AND 50),
    descripcion TEXT
        CHECK (descripcion IS NULL OR length(descripcion) <= 150)
);

CREATE TABLE empleados_roles (
    id_empleado INTEGER NOT NULL,
    id_rol INTEGER NOT NULL,
    fecha_inicio TEXT NOT NULL,
    fecha_fin TEXT,
    estado TEXT NOT NULL DEFAULT 'A'
        CHECK (estado IN ('A', 'I')),
    id_empleado_asignacion INTEGER,
    fecha_asignacion TEXT,
    id_empleado_fin INTEGER,
    fecha_fin_registro TEXT,
    PRIMARY KEY (id_empleado, id_rol, fecha_inicio),
    CHECK (fecha_fin IS NULL OR fecha_fin >= fecha_inicio),
    FOREIGN KEY (id_empleado) REFERENCES empleados (id_empleado),
    FOREIGN KEY (id_rol) REFERENCES roles (id_rol),
    FOREIGN KEY (id_empleado_asignacion) REFERENCES empleados (id_empleado),
    FOREIGN KEY (id_empleado_fin) REFERENCES empleados (id_empleado)
);

CREATE TABLE clientes (
    id_cliente INTEGER PRIMARY KEY,
    tipo_documento TEXT NOT NULL
        CHECK (tipo_documento IN ('DNI', 'RUC', 'CE', 'PAS')),
    nro_documento TEXT NOT NULL
        CHECK (length(nro_documento) BETWEEN 1 AND 12),
    nombre_completo TEXT NOT NULL
        CHECK (length(nombre_completo) BETWEEN 1 AND 150),
    tipo_cliente TEXT NOT NULL
        CHECK (tipo_cliente IN ('N', 'J')),
    direccion TEXT
        CHECK (direccion IS NULL OR length(direccion) <= 100),
    cod_ubigeo TEXT,
    telefono TEXT
        CHECK (telefono IS NULL OR length(telefono) <= 12),
    celular TEXT
        CHECK (celular IS NULL OR length(celular) <= 9),
    email TEXT
        CHECK (email IS NULL OR length(email) <= 100),
    estado TEXT NOT NULL DEFAULT 'A'
        CHECK (estado IN ('A', 'I')),
    UNIQUE (tipo_documento, nro_documento),
    FOREIGN KEY (cod_ubigeo) REFERENCES ubigeos (cod_ubigeo)
);

CREATE TABLE categorias (
    id_categoria INTEGER PRIMARY KEY,
    descripcion TEXT NOT NULL UNIQUE
        CHECK (length(descripcion) BETWEEN 1 AND 50)
);

CREATE TABLE subcategorias (
    id_subcategoria INTEGER PRIMARY KEY,
    id_categoria INTEGER NOT NULL,
    descripcion TEXT NOT NULL
        CHECK (length(descripcion) BETWEEN 1 AND 50),
    UNIQUE (id_categoria, descripcion),
    FOREIGN KEY (id_categoria) REFERENCES categorias (id_categoria)
);

CREATE TABLE marcas (
    id_marca INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE
        CHECK (length(nombre) BETWEEN 1 AND 50)
);

CREATE TABLE productos (
    id_producto INTEGER PRIMARY KEY,
    descripcion TEXT NOT NULL
        CHECK (length(descripcion) BETWEEN 1 AND 130),
    descripcion_corta TEXT
        CHECK (descripcion_corta IS NULL OR length(descripcion_corta) <= 50),
    modelo TEXT
        CHECK (modelo IS NULL OR length(modelo) <= 30),
    id_subcategoria INTEGER NOT NULL,
    id_marca INTEGER NOT NULL,
    unidad TEXT NOT NULL
        CHECK (length(unidad) BETWEEN 1 AND 3),
    moneda TEXT NOT NULL
        CHECK (length(moneda) = 3),
    precio REAL NOT NULL
        CHECK (precio >= 0),
    stock INTEGER NOT NULL DEFAULT 0
        CHECK (typeof(stock) = 'integer' AND stock BETWEEN 0 AND 99999),
    estado TEXT NOT NULL DEFAULT 'A'
        CHECK (estado IN ('A', 'I')),
    FOREIGN KEY (id_subcategoria) REFERENCES subcategorias (id_subcategoria),
    FOREIGN KEY (id_marca) REFERENCES marcas (id_marca)
);

CREATE TABLE caracteristicas (
    id_producto INTEGER NOT NULL,
    item INTEGER NOT NULL
        CHECK (typeof(item) = 'integer' AND item > 0),
    nombre TEXT NOT NULL
        CHECK (length(nombre) BETWEEN 1 AND 110),
    valor TEXT NOT NULL
        CHECK (length(valor) BETWEEN 1 AND 110),
    PRIMARY KEY (id_producto, item),
    FOREIGN KEY (id_producto) REFERENCES productos (id_producto)
);

CREATE TABLE ventas (
    id_venta INTEGER PRIMARY KEY,
    id_cliente INTEGER NOT NULL,
    id_empleado INTEGER NOT NULL,
    fecha_venta TEXT NOT NULL,
    modalidad TEXT NOT NULL DEFAULT 'PR'
        CHECK (modalidad IN ('PR', 'TE')),
    tipo_comprobante TEXT NOT NULL DEFAULT 'BO'
        CHECK (tipo_comprobante IN ('BO', 'FA')),
    moneda TEXT NOT NULL
        CHECK (length(moneda) = 3),
    importe_bruto REAL NOT NULL
        CHECK (importe_bruto >= 0),
    descuento REAL NOT NULL DEFAULT 0
        CHECK (descuento >= 0),
    total REAL NOT NULL
        CHECK (total > 0
            AND abs(total - (importe_bruto - descuento)) < 0.000001),
    importe_pagado REAL NOT NULL DEFAULT 0
        CHECK (importe_pagado >= 0),
    saldo_pendiente REAL NOT NULL
        CHECK (saldo_pendiente >= 0
            AND ((estado = 'AN' AND saldo_pendiente = 0)
                OR (estado IN ('PA', 'PE')
                    AND abs(importe_pagado + saldo_pendiente - total) < 0.000001))),
    estado TEXT NOT NULL DEFAULT 'PE'
        CHECK (estado IN ('PA', 'PE', 'AN')),
    fecha_estado TEXT,
    id_empleado_estado INTEGER,
    motivo_anulacion TEXT
        CHECK (motivo_anulacion IS NULL OR length(motivo_anulacion) <= 150),
    CHECK (descuento < importe_bruto),
    FOREIGN KEY (id_cliente) REFERENCES clientes (id_cliente),
    FOREIGN KEY (id_empleado) REFERENCES empleados (id_empleado),
    FOREIGN KEY (id_empleado_estado) REFERENCES empleados (id_empleado)
);

CREATE TABLE detalle_venta (
    id_venta INTEGER NOT NULL,
    id_producto INTEGER NOT NULL,
    cantidad INTEGER NOT NULL
        CHECK (typeof(cantidad) = 'integer' AND cantidad BETWEEN 1 AND 999),
    moneda TEXT NOT NULL
        CHECK (length(moneda) = 3),
    precio_unitario REAL NOT NULL
        CHECK (precio_unitario >= 0),
    PRIMARY KEY (id_venta, id_producto),
    FOREIGN KEY (id_venta) REFERENCES ventas (id_venta),
    FOREIGN KEY (id_producto) REFERENCES productos (id_producto)
);

CREATE TABLE pagos_venta (
    id_pago INTEGER PRIMARY KEY,
    id_venta INTEGER NOT NULL,
    id_empleado INTEGER NOT NULL,
    fecha_pago TEXT NOT NULL,
    medio_pago TEXT NOT NULL
        CHECK (medio_pago IN ('EF', 'TR')),
    moneda TEXT NOT NULL
        CHECK (length(moneda) = 3),
    importe REAL NOT NULL
        CHECK (importe > 0),
    comentario TEXT
        CHECK (comentario IS NULL OR length(comentario) <= 150),
    FOREIGN KEY (id_venta) REFERENCES ventas (id_venta),
    FOREIGN KEY (id_empleado) REFERENCES empleados (id_empleado)
);

CREATE TABLE tipos_comprobante (
    codigo TEXT PRIMARY KEY
        CHECK (codigo IN ('FA', 'BO', 'NC', 'ND')),
    descripcion TEXT NOT NULL UNIQUE
        CHECK (length(descripcion) BETWEEN 1 AND 30),
    serie TEXT NOT NULL
        CHECK (length(serie) BETWEEN 1 AND 4),
    numero INTEGER NOT NULL
        CHECK (typeof(numero) = 'integer' AND numero BETWEEN 1 AND 9999999)
);

CREATE TABLE comprobantes (
    id_comprobante INTEGER PRIMARY KEY,
    id_venta INTEGER NOT NULL,
    id_cliente INTEGER NOT NULL,
    id_empleado INTEGER NOT NULL,
    tipo_comprobante TEXT NOT NULL,
    serie TEXT NOT NULL
        CHECK (length(serie) BETWEEN 1 AND 4),
    numero INTEGER NOT NULL
        CHECK (typeof(numero) = 'integer' AND numero BETWEEN 1 AND 9999999),
    fecha_emision TEXT NOT NULL,
    direccion TEXT
        CHECK (direccion IS NULL OR length(direccion) <= 100),
    cod_ubigeo TEXT,
    moneda TEXT NOT NULL
        CHECK (length(moneda) = 3),
    descuento REAL NOT NULL DEFAULT 0
        CHECK (descuento >= 0),
    subtotal REAL
        CHECK (subtotal IS NULL OR subtotal >= 0),
    igv REAL
        CHECK (igv IS NULL OR igv >= 0),
    total REAL NOT NULL,
    estado TEXT NOT NULL DEFAULT 'PA'
        CHECK (estado IN ('PA', 'AN')),
    importe_bruto REAL NOT NULL DEFAULT 0
        CHECK (importe_bruto >= 0),
    tipo_documento TEXT NOT NULL DEFAULT 'DNI'
        CHECK (tipo_documento IN ('DNI', 'RUC', 'CE', 'PAS')),
    nro_documento TEXT NOT NULL DEFAULT '00000000'
        CHECK (length(nro_documento) BETWEEN 1 AND 12),
    nombre_completo TEXT NOT NULL DEFAULT 'Cliente'
        CHECK (length(nombre_completo) BETWEEN 1 AND 150),
    CHECK (tipo_comprobante IN ('BO', 'FA', 'NC', 'ND')),
    CHECK (total > 0
        AND abs(total - (importe_bruto - descuento)) < 0.000001),
    CHECK (
        (tipo_comprobante = 'BO' AND subtotal IS NULL AND igv IS NULL)
        OR
        (tipo_comprobante = 'FA' AND subtotal IS NOT NULL AND igv IS NOT NULL
         AND (abs(total - (subtotal + igv)) < 0.000001
              OR abs(total - (subtotal - descuento + igv)) < 0.000001))
        OR tipo_comprobante IN ('NC', 'ND')
    ),
    CHECK (descuento < importe_bruto),
    UNIQUE (id_venta),
    UNIQUE (tipo_comprobante, serie, numero),
    FOREIGN KEY (id_venta) REFERENCES ventas (id_venta),
    FOREIGN KEY (id_cliente) REFERENCES clientes (id_cliente),
    FOREIGN KEY (id_empleado) REFERENCES empleados (id_empleado),
    FOREIGN KEY (tipo_comprobante) REFERENCES tipos_comprobante (codigo),
    FOREIGN KEY (cod_ubigeo) REFERENCES ubigeos (cod_ubigeo)
);

CREATE TABLE detalle_comprobante (
    id_comprobante INTEGER NOT NULL,
    id_producto INTEGER NOT NULL,
    descripcion TEXT NOT NULL
        CHECK (length(descripcion) BETWEEN 1 AND 130),
    cantidad INTEGER NOT NULL
        CHECK (typeof(cantidad) = 'integer' AND cantidad BETWEEN 1 AND 999),
    precio_unitario REAL NOT NULL
        CHECK (precio_unitario >= 0),
    subtotal REAL NOT NULL
        CHECK (subtotal >= 0),
    PRIMARY KEY (id_comprobante, id_producto),
    FOREIGN KEY (id_comprobante) REFERENCES comprobantes (id_comprobante),
    FOREIGN KEY (id_producto) REFERENCES productos (id_producto)
);

CREATE INDEX idx_empleados_cod_ubigeo ON empleados (cod_ubigeo);
CREATE INDEX idx_empleados_roles_id_rol ON empleados_roles (id_rol);
CREATE INDEX idx_clientes_cod_ubigeo ON clientes (cod_ubigeo);
CREATE INDEX idx_subcategorias_id_categoria ON subcategorias (id_categoria);
CREATE INDEX idx_productos_id_subcategoria ON productos (id_subcategoria);
CREATE INDEX idx_productos_id_marca ON productos (id_marca);
CREATE INDEX idx_ventas_id_cliente_fecha ON ventas (id_cliente, fecha_venta);
CREATE INDEX idx_ventas_id_empleado ON ventas (id_empleado);
CREATE INDEX idx_ventas_id_empleado_estado ON ventas (id_empleado_estado);
CREATE INDEX idx_ventas_fecha ON ventas (fecha_venta);
CREATE INDEX idx_ventas_modalidad_estado_fecha
    ON ventas (modalidad, estado, fecha_venta);
CREATE INDEX idx_detalle_venta_id_producto ON detalle_venta (id_producto);
CREATE INDEX idx_pagos_venta_id_venta_fecha ON pagos_venta (id_venta, fecha_pago);
CREATE INDEX idx_pagos_venta_id_empleado ON pagos_venta (id_empleado);
CREATE INDEX idx_comprobantes_id_venta ON comprobantes (id_venta);
CREATE INDEX idx_comprobantes_id_cliente_fecha
    ON comprobantes (id_cliente, fecha_emision);
CREATE INDEX idx_comprobantes_id_empleado ON comprobantes (id_empleado);
CREATE INDEX idx_comprobantes_cod_ubigeo ON comprobantes (cod_ubigeo);
CREATE INDEX idx_detalle_comprobante_id_producto
    ON detalle_comprobante (id_producto);
