from sqlalchemy import (
    REAL,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Ubigeo(Base):
    __tablename__ = "ubigeos"
    __table_args__ = (
        CheckConstraint("length(cod_ubigeo) = 6"),
        CheckConstraint("length(departamento) <= 70"),
        CheckConstraint("provincia IS NULL OR length(provincia) <= 70"),
        CheckConstraint("distrito IS NULL OR length(distrito) <= 70"),
    )

    cod_ubigeo: Mapped[str] = mapped_column(Text, primary_key=True)
    departamento: Mapped[str] = mapped_column(Text, nullable=False)
    provincia: Mapped[str | None] = mapped_column(Text)
    distrito: Mapped[str | None] = mapped_column(Text)


class Empleado(Base):
    __tablename__ = "empleados"
    __table_args__ = (
        CheckConstraint("tipo_documento IN ('DNI', 'CE', 'PAS')"),
        CheckConstraint("length(nro_documento) BETWEEN 1 AND 12"),
        CheckConstraint("length(nombres) BETWEEN 1 AND 75"),
        CheckConstraint("length(apellidos) BETWEEN 1 AND 75"),
        CheckConstraint("sexo IS NULL OR sexo IN ('M', 'F')"),
        CheckConstraint("direccion IS NULL OR length(direccion) <= 100"),
        CheckConstraint("telefono IS NULL OR length(telefono) <= 9"),
        CheckConstraint("celular IS NULL OR length(celular) <= 9"),
        CheckConstraint("email IS NULL OR length(email) <= 80"),
        CheckConstraint("length(usuario) BETWEEN 1 AND 50"),
        CheckConstraint("length(contrasena_hash) BETWEEN 1 AND 255"),
        CheckConstraint("estado IN ('A', 'I')"),
        UniqueConstraint("tipo_documento", "nro_documento"),
        Index("idx_empleados_cod_ubigeo", "cod_ubigeo"),
    )

    id_empleado: Mapped[int] = mapped_column(Integer, primary_key=True)
    tipo_documento: Mapped[str] = mapped_column(Text, nullable=False)
    nro_documento: Mapped[str] = mapped_column(Text, nullable=False)
    nombres: Mapped[str] = mapped_column(Text, nullable=False)
    apellidos: Mapped[str] = mapped_column(Text, nullable=False)
    fecha_nacimiento: Mapped[str | None] = mapped_column(Text)
    sexo: Mapped[str | None] = mapped_column(Text)
    direccion: Mapped[str | None] = mapped_column(Text)
    cod_ubigeo: Mapped[str | None] = mapped_column(ForeignKey("ubigeos.cod_ubigeo"))
    telefono: Mapped[str | None] = mapped_column(Text)
    celular: Mapped[str | None] = mapped_column(Text)
    email: Mapped[str | None] = mapped_column(Text)
    usuario: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    contrasena_hash: Mapped[str] = mapped_column(Text, nullable=False)
    estado: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'A'")
    )


class Rol(Base):
    __tablename__ = "roles"
    __table_args__ = (
        CheckConstraint("length(nombre) BETWEEN 1 AND 50"),
        CheckConstraint("descripcion IS NULL OR length(descripcion) <= 150"),
    )

    id_rol: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    descripcion: Mapped[str | None] = mapped_column(Text)


class EmpleadoRol(Base):
    __tablename__ = "empleados_roles"
    __table_args__ = (
        CheckConstraint("estado IN ('A', 'I')"),
        CheckConstraint("fecha_fin IS NULL OR fecha_fin >= fecha_inicio"),
        Index("idx_empleados_roles_id_rol", "id_rol"),
    )

    id_empleado: Mapped[int] = mapped_column(
        ForeignKey("empleados.id_empleado"), primary_key=True
    )
    id_rol: Mapped[int] = mapped_column(ForeignKey("roles.id_rol"), primary_key=True)
    fecha_inicio: Mapped[str] = mapped_column(Text, primary_key=True)
    fecha_fin: Mapped[str | None] = mapped_column(Text)
    estado: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'A'")
    )
    id_empleado_asignacion: Mapped[int | None] = mapped_column(
        ForeignKey("empleados.id_empleado")
    )
    fecha_asignacion: Mapped[str | None] = mapped_column(Text)
    id_empleado_fin: Mapped[int | None] = mapped_column(
        ForeignKey("empleados.id_empleado")
    )
    fecha_fin_registro: Mapped[str | None] = mapped_column(Text)


class Cliente(Base):
    __tablename__ = "clientes"
    __table_args__ = (
        CheckConstraint("tipo_documento IN ('DNI', 'RUC', 'CE', 'PAS')"),
        CheckConstraint("length(nro_documento) BETWEEN 1 AND 12"),
        CheckConstraint("length(nombre_completo) BETWEEN 1 AND 150"),
        CheckConstraint("tipo_cliente IN ('N', 'J')"),
        CheckConstraint("direccion IS NULL OR length(direccion) <= 100"),
        CheckConstraint("telefono IS NULL OR length(telefono) <= 12"),
        CheckConstraint("celular IS NULL OR length(celular) <= 9"),
        CheckConstraint("email IS NULL OR length(email) <= 100"),
        CheckConstraint("estado IN ('A', 'I')"),
        UniqueConstraint("tipo_documento", "nro_documento"),
        Index("idx_clientes_cod_ubigeo", "cod_ubigeo"),
    )

    id_cliente: Mapped[int] = mapped_column(Integer, primary_key=True)
    tipo_documento: Mapped[str] = mapped_column(Text, nullable=False)
    nro_documento: Mapped[str] = mapped_column(Text, nullable=False)
    nombre_completo: Mapped[str] = mapped_column(Text, nullable=False)
    tipo_cliente: Mapped[str] = mapped_column(Text, nullable=False)
    direccion: Mapped[str | None] = mapped_column(Text)
    cod_ubigeo: Mapped[str | None] = mapped_column(ForeignKey("ubigeos.cod_ubigeo"))
    telefono: Mapped[str | None] = mapped_column(Text)
    celular: Mapped[str | None] = mapped_column(Text)
    email: Mapped[str | None] = mapped_column(Text)
    estado: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'A'")
    )


class Categoria(Base):
    __tablename__ = "categorias"
    __table_args__ = (CheckConstraint("length(descripcion) BETWEEN 1 AND 50"),)

    id_categoria: Mapped[int] = mapped_column(Integer, primary_key=True)
    descripcion: Mapped[str] = mapped_column(Text, nullable=False, unique=True)


class Subcategoria(Base):
    __tablename__ = "subcategorias"
    __table_args__ = (
        CheckConstraint("length(descripcion) BETWEEN 1 AND 50"),
        UniqueConstraint("id_categoria", "descripcion"),
        Index("idx_subcategorias_id_categoria", "id_categoria"),
    )

    id_subcategoria: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_categoria: Mapped[int] = mapped_column(
        ForeignKey("categorias.id_categoria"), nullable=False
    )
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)


class Marca(Base):
    __tablename__ = "marcas"
    __table_args__ = (CheckConstraint("length(nombre) BETWEEN 1 AND 50"),)

    id_marca: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(Text, nullable=False, unique=True)


class Producto(Base):
    __tablename__ = "productos"
    __table_args__ = (
        CheckConstraint("length(descripcion) BETWEEN 1 AND 130"),
        CheckConstraint(
            "descripcion_corta IS NULL OR length(descripcion_corta) <= 50"
        ),
        CheckConstraint("modelo IS NULL OR length(modelo) <= 30"),
        CheckConstraint("length(unidad) BETWEEN 1 AND 3"),
        CheckConstraint("length(moneda) = 3"),
        CheckConstraint("precio >= 0"),
        CheckConstraint("typeof(stock) = 'integer' AND stock BETWEEN 0 AND 99999"),
        CheckConstraint("estado IN ('A', 'I')"),
        Index("idx_productos_id_subcategoria", "id_subcategoria"),
        Index("idx_productos_id_marca", "id_marca"),
    )

    id_producto: Mapped[int] = mapped_column(Integer, primary_key=True)
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    descripcion_corta: Mapped[str | None] = mapped_column(Text)
    modelo: Mapped[str | None] = mapped_column(Text)
    id_subcategoria: Mapped[int] = mapped_column(
        ForeignKey("subcategorias.id_subcategoria"), nullable=False
    )
    id_marca: Mapped[int] = mapped_column(ForeignKey("marcas.id_marca"), nullable=False)
    unidad: Mapped[str] = mapped_column(Text, nullable=False)
    moneda: Mapped[str] = mapped_column(Text, nullable=False)
    precio: Mapped[float] = mapped_column(REAL, nullable=False)
    stock: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    estado: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'A'")
    )


class Caracteristica(Base):
    __tablename__ = "caracteristicas"
    __table_args__ = (
        CheckConstraint("typeof(item) = 'integer' AND item > 0"),
        CheckConstraint("length(nombre) BETWEEN 1 AND 110"),
        CheckConstraint("length(valor) BETWEEN 1 AND 110"),
    )

    id_producto: Mapped[int] = mapped_column(
        ForeignKey("productos.id_producto"), primary_key=True
    )
    item: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(Text, nullable=False)
    valor: Mapped[str] = mapped_column(Text, nullable=False)


class Venta(Base):
    __tablename__ = "ventas"
    __table_args__ = (
        CheckConstraint("length(moneda) = 3"),
        CheckConstraint("modalidad IN ('PR', 'TE')"),
        CheckConstraint("tipo_comprobante IN ('BO', 'FA')"),
        CheckConstraint("importe_bruto >= 0"),
        CheckConstraint("descuento >= 0"),
        CheckConstraint(
            "total > 0 AND abs(total - (importe_bruto - descuento)) < 0.000001"
        ),
        CheckConstraint("importe_pagado >= 0"),
        CheckConstraint(
            "saldo_pendiente >= 0 AND "
            "((estado = 'AN' AND saldo_pendiente = 0) OR "
            "(estado IN ('PA', 'PE') AND "
            "abs(importe_pagado + saldo_pendiente - total) < 0.000001))"
        ),
        CheckConstraint("estado IN ('PA', 'PE', 'AN')"),
        CheckConstraint("motivo_anulacion IS NULL OR length(motivo_anulacion) <= 150"),
        CheckConstraint("descuento < importe_bruto"),
        Index("idx_ventas_id_cliente_fecha", "id_cliente", "fecha_venta"),
        Index("idx_ventas_id_empleado", "id_empleado"),
        Index("idx_ventas_id_empleado_estado", "id_empleado_estado"),
        Index("idx_ventas_fecha", "fecha_venta"),
        Index("idx_ventas_modalidad_estado_fecha", "modalidad", "estado", "fecha_venta"),
    )

    id_venta: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_cliente: Mapped[int] = mapped_column(
        ForeignKey("clientes.id_cliente"), nullable=False
    )
    id_empleado: Mapped[int] = mapped_column(
        ForeignKey("empleados.id_empleado"), nullable=False
    )
    fecha_venta: Mapped[str] = mapped_column(Text, nullable=False)
    modalidad: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'PR'")
    )
    tipo_comprobante: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'BO'")
    )
    moneda: Mapped[str] = mapped_column(Text, nullable=False)
    importe_bruto: Mapped[float] = mapped_column(REAL, nullable=False)
    descuento: Mapped[float] = mapped_column(
        REAL, nullable=False, server_default=text("0")
    )
    total: Mapped[float] = mapped_column(REAL, nullable=False)
    importe_pagado: Mapped[float] = mapped_column(
        REAL, nullable=False, server_default=text("0")
    )
    saldo_pendiente: Mapped[float] = mapped_column(REAL, nullable=False)
    estado: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'PE'")
    )
    fecha_estado: Mapped[str | None] = mapped_column(Text)
    id_empleado_estado: Mapped[int | None] = mapped_column(
        ForeignKey("empleados.id_empleado")
    )
    motivo_anulacion: Mapped[str | None] = mapped_column(Text)


class DetalleVenta(Base):
    __tablename__ = "detalle_venta"
    __table_args__ = (
        CheckConstraint("typeof(cantidad) = 'integer' AND cantidad BETWEEN 1 AND 999"),
        CheckConstraint("length(moneda) = 3"),
        CheckConstraint("precio_unitario >= 0"),
        Index("idx_detalle_venta_id_producto", "id_producto"),
    )

    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"), primary_key=True)
    id_producto: Mapped[int] = mapped_column(
        ForeignKey("productos.id_producto"), primary_key=True
    )
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    moneda: Mapped[str] = mapped_column(Text, nullable=False)
    precio_unitario: Mapped[float] = mapped_column(REAL, nullable=False)


class PagoVenta(Base):
    __tablename__ = "pagos_venta"
    __table_args__ = (
        CheckConstraint("medio_pago IN ('EF', 'TR')"),
        CheckConstraint("length(moneda) = 3"),
        CheckConstraint("importe > 0"),
        CheckConstraint("comentario IS NULL OR length(comentario) <= 150"),
        Index("idx_pagos_venta_id_venta_fecha", "id_venta", "fecha_pago"),
        Index("idx_pagos_venta_id_empleado", "id_empleado"),
    )

    id_pago: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"), nullable=False)
    id_empleado: Mapped[int] = mapped_column(
        ForeignKey("empleados.id_empleado"), nullable=False
    )
    fecha_pago: Mapped[str] = mapped_column(Text, nullable=False)
    medio_pago: Mapped[str] = mapped_column(Text, nullable=False)
    moneda: Mapped[str] = mapped_column(Text, nullable=False)
    importe: Mapped[float] = mapped_column(REAL, nullable=False)
    comentario: Mapped[str | None] = mapped_column(Text)


class TipoComprobante(Base):
    __tablename__ = "tipos_comprobante"
    __table_args__ = (
        CheckConstraint("codigo IN ('FA', 'BO', 'NC', 'ND')"),
        CheckConstraint("length(descripcion) BETWEEN 1 AND 30"),
        CheckConstraint("length(serie) BETWEEN 1 AND 4"),
        CheckConstraint(
            "typeof(numero) = 'integer' AND numero BETWEEN 1 AND 9999999"
        ),
    )

    codigo: Mapped[str] = mapped_column(Text, primary_key=True)
    descripcion: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    serie: Mapped[str] = mapped_column(Text, nullable=False)
    numero: Mapped[int] = mapped_column(Integer, nullable=False)


class Comprobante(Base):
    __tablename__ = "comprobantes"
    __table_args__ = (
        CheckConstraint("tipo_comprobante IN ('BO', 'FA', 'NC', 'ND')"),
        CheckConstraint("length(serie) BETWEEN 1 AND 4"),
        CheckConstraint(
            "typeof(numero) = 'integer' AND numero BETWEEN 1 AND 9999999"
        ),
        CheckConstraint("length(moneda) = 3"),
        CheckConstraint("direccion IS NULL OR length(direccion) <= 100"),
        CheckConstraint("tipo_documento IN ('DNI', 'RUC', 'CE', 'PAS')"),
        CheckConstraint("length(nro_documento) BETWEEN 1 AND 12"),
        CheckConstraint("length(nombre_completo) BETWEEN 1 AND 150"),
        CheckConstraint("importe_bruto >= 0"),
        CheckConstraint("descuento >= 0"),
        CheckConstraint("subtotal IS NULL OR subtotal >= 0"),
        CheckConstraint("igv IS NULL OR igv >= 0"),
        CheckConstraint(
            "total > 0 AND abs(total - (importe_bruto - descuento)) < 0.000001"
        ),
        CheckConstraint(
            "(tipo_comprobante = 'BO' AND subtotal IS NULL AND igv IS NULL) OR "
            "(tipo_comprobante = 'FA' AND subtotal IS NOT NULL AND igv IS NOT NULL "
            "AND (abs(total - (subtotal + igv)) < 0.000001 OR "
            "abs(total - (subtotal - descuento + igv)) < 0.000001)) OR "
            "tipo_comprobante IN ('NC', 'ND')"
        ),
        CheckConstraint("estado IN ('PA', 'AN')"),
        CheckConstraint("descuento < importe_bruto"),
        UniqueConstraint("id_venta"),
        UniqueConstraint("tipo_comprobante", "serie", "numero"),
        Index("idx_comprobantes_id_venta", "id_venta"),
        Index("idx_comprobantes_id_cliente_fecha", "id_cliente", "fecha_emision"),
        Index("idx_comprobantes_id_empleado", "id_empleado"),
        Index("idx_comprobantes_cod_ubigeo", "cod_ubigeo"),
    )

    id_comprobante: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"), nullable=False)
    id_cliente: Mapped[int] = mapped_column(
        ForeignKey("clientes.id_cliente"), nullable=False
    )
    id_empleado: Mapped[int] = mapped_column(
        ForeignKey("empleados.id_empleado"), nullable=False
    )
    tipo_comprobante: Mapped[str] = mapped_column(
        ForeignKey("tipos_comprobante.codigo"), nullable=False
    )
    serie: Mapped[str] = mapped_column(Text, nullable=False)
    numero: Mapped[int] = mapped_column(Integer, nullable=False)
    fecha_emision: Mapped[str] = mapped_column(Text, nullable=False)
    direccion: Mapped[str | None] = mapped_column(Text)
    cod_ubigeo: Mapped[str | None] = mapped_column(ForeignKey("ubigeos.cod_ubigeo"))
    moneda: Mapped[str] = mapped_column(Text, nullable=False)
    descuento: Mapped[float] = mapped_column(
        REAL, nullable=False, server_default=text("0")
    )
    subtotal: Mapped[float | None] = mapped_column(REAL)
    igv: Mapped[float | None] = mapped_column(REAL)
    total: Mapped[float] = mapped_column(REAL, nullable=False)
    estado: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'PA'")
    )
    importe_bruto: Mapped[float] = mapped_column(
        REAL, nullable=False, server_default=text("0")
    )
    tipo_documento: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'DNI'")
    )
    nro_documento: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'00000000'")
    )
    nombre_completo: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'Cliente'")
    )


class DetalleComprobante(Base):
    __tablename__ = "detalle_comprobante"
    __table_args__ = (
        CheckConstraint("length(descripcion) BETWEEN 1 AND 130"),
        CheckConstraint("typeof(cantidad) = 'integer' AND cantidad BETWEEN 1 AND 999"),
        CheckConstraint("precio_unitario >= 0"),
        CheckConstraint("subtotal >= 0"),
        Index("idx_detalle_comprobante_id_producto", "id_producto"),
    )

    id_comprobante: Mapped[int] = mapped_column(
        ForeignKey("comprobantes.id_comprobante"), primary_key=True
    )
    id_producto: Mapped[int] = mapped_column(
        ForeignKey("productos.id_producto"), primary_key=True
    )
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    precio_unitario: Mapped[float] = mapped_column(REAL, nullable=False)
    subtotal: Mapped[float] = mapped_column(REAL, nullable=False)
