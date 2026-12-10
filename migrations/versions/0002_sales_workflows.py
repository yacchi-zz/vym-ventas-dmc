"""Add transactional sales, audit fields, and receipt snapshots.

Revision ID: 0002_sales_workflows
Revises: 0001_baseline
Create Date: 2026-12-09
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_sales_workflows"
down_revision: str | None = "0001_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RECEIPT_COLUMNS = {
    "importe_bruto",
    "tipo_documento",
    "nro_documento",
    "nombre_completo",
}


def _column_names(connection: sa.Connection, table: str) -> set[str]:
    return {
        column["name"]
        for column in sa.inspect(connection).get_columns(table)
    }


def _rebuild_receipts(connection: sa.Connection) -> None:
    duplicate_sale = connection.execute(
        sa.text(
            "SELECT id_venta FROM comprobantes "
            "GROUP BY id_venta HAVING COUNT(*) > 1 LIMIT 1"
        )
    ).first()
    if duplicate_sale is not None:
        raise RuntimeError(
            "No se puede garantizar un comprobante por venta: "
            "hay ventas con documentos duplicados."
        )

    connection.exec_driver_sql(
        "CREATE TEMP TABLE _detalle_comprobante_backup AS "
        "SELECT id_comprobante, id_producto, descripcion, cantidad, "
        "precio_unitario, subtotal FROM detalle_comprobante"
    )
    connection.exec_driver_sql("DROP TABLE detalle_comprobante")
    connection.exec_driver_sql(
        "ALTER TABLE comprobantes RENAME TO comprobantes_legacy"
    )
    connection.exec_driver_sql(
        """
        CREATE TABLE comprobantes (
            id_comprobante INTEGER PRIMARY KEY,
            id_venta INTEGER NOT NULL,
            id_cliente INTEGER NOT NULL,
            id_empleado INTEGER NOT NULL,
            tipo_comprobante TEXT NOT NULL,
            serie TEXT NOT NULL CHECK (length(serie) BETWEEN 1 AND 4),
            numero INTEGER NOT NULL
                CHECK (typeof(numero) = 'integer' AND numero BETWEEN 1 AND 9999999),
            fecha_emision TEXT NOT NULL,
            direccion TEXT CHECK (direccion IS NULL OR length(direccion) <= 100),
            cod_ubigeo TEXT,
            moneda TEXT NOT NULL CHECK (length(moneda) = 3),
            descuento REAL NOT NULL DEFAULT 0 CHECK (descuento >= 0),
            subtotal REAL CHECK (subtotal IS NULL OR subtotal >= 0),
            igv REAL CHECK (igv IS NULL OR igv >= 0),
            total REAL NOT NULL,
            estado TEXT NOT NULL DEFAULT 'PA' CHECK (estado IN ('PA', 'AN')),
            importe_bruto REAL NOT NULL DEFAULT 0 CHECK (importe_bruto >= 0),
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
        )
        """
    )
    connection.exec_driver_sql(
        """
        INSERT INTO comprobantes (
            id_comprobante, id_venta, id_cliente, id_empleado, tipo_comprobante,
            serie, numero, fecha_emision, direccion, cod_ubigeo, moneda, descuento,
            subtotal, igv, total, estado, importe_bruto, tipo_documento,
            nro_documento, nombre_completo
        )
        SELECT
            c.id_comprobante, c.id_venta, c.id_cliente, c.id_empleado,
            c.tipo_comprobante, c.serie, c.numero, c.fecha_emision, c.direccion,
            c.cod_ubigeo, c.moneda, c.descuento,
            CASE WHEN c.tipo_comprobante = 'BO' THEN NULL ELSE c.subtotal END,
            CASE WHEN c.tipo_comprobante = 'BO' THEN NULL ELSE c.igv END,
            c.total, c.estado, c.total + c.descuento,
            COALESCE(cl.tipo_documento, 'DNI'),
            COALESCE(cl.nro_documento, '00000000'),
            COALESCE(cl.nombre_completo, 'Cliente')
        FROM comprobantes_legacy c
        LEFT JOIN clientes cl ON cl.id_cliente = c.id_cliente
        """
    )
    connection.exec_driver_sql("DROP TABLE comprobantes_legacy")
    connection.exec_driver_sql(
        "CREATE INDEX idx_comprobantes_id_venta ON comprobantes (id_venta)"
    )
    connection.exec_driver_sql(
        "CREATE INDEX idx_comprobantes_id_cliente_fecha "
        "ON comprobantes (id_cliente, fecha_emision)"
    )
    connection.exec_driver_sql(
        "CREATE INDEX idx_comprobantes_id_empleado ON comprobantes (id_empleado)"
    )
    connection.exec_driver_sql(
        "CREATE INDEX idx_comprobantes_cod_ubigeo ON comprobantes (cod_ubigeo)"
    )
    connection.exec_driver_sql(
        """
        CREATE TABLE detalle_comprobante (
            id_comprobante INTEGER NOT NULL,
            id_producto INTEGER NOT NULL,
            descripcion TEXT NOT NULL
                CHECK (length(descripcion) BETWEEN 1 AND 130),
            cantidad INTEGER NOT NULL
                CHECK (typeof(cantidad) = 'integer' AND cantidad BETWEEN 1 AND 999),
            precio_unitario REAL NOT NULL CHECK (precio_unitario >= 0),
            subtotal REAL NOT NULL CHECK (subtotal >= 0),
            PRIMARY KEY (id_comprobante, id_producto),
            FOREIGN KEY (id_comprobante) REFERENCES comprobantes (id_comprobante),
            FOREIGN KEY (id_producto) REFERENCES productos (id_producto)
        )
        """
    )
    connection.exec_driver_sql(
        """
        INSERT INTO detalle_comprobante (
            id_comprobante, id_producto, descripcion, cantidad, precio_unitario,
            subtotal
        )
        SELECT id_comprobante, id_producto, descripcion, cantidad, precio_unitario,
               subtotal
        FROM _detalle_comprobante_backup
        """
    )
    connection.exec_driver_sql("DROP TABLE _detalle_comprobante_backup")
    connection.exec_driver_sql(
        "CREATE INDEX idx_detalle_comprobante_id_producto "
        "ON detalle_comprobante (id_producto)"
    )


def _rebuild_sales(connection: sa.Connection) -> None:
    columns = _column_names(connection, "ventas")
    connection.exec_driver_sql(
        """
        CREATE TABLE ventas_new (
            id_venta INTEGER PRIMARY KEY,
            id_cliente INTEGER NOT NULL,
            id_empleado INTEGER NOT NULL,
            fecha_venta TEXT NOT NULL,
            modalidad TEXT NOT NULL DEFAULT 'PR'
                CHECK (modalidad IN ('PR', 'TE')),
            tipo_comprobante TEXT NOT NULL DEFAULT 'BO'
                CHECK (tipo_comprobante IN ('BO', 'FA')),
            moneda TEXT NOT NULL CHECK (length(moneda) = 3),
            importe_bruto REAL NOT NULL CHECK (importe_bruto >= 0),
            descuento REAL NOT NULL DEFAULT 0 CHECK (descuento >= 0),
            total REAL NOT NULL
                CHECK (total > 0
                    AND abs(total - (importe_bruto - descuento)) < 0.000001),
            importe_pagado REAL NOT NULL DEFAULT 0 CHECK (importe_pagado >= 0),
            saldo_pendiente REAL NOT NULL
                CHECK (saldo_pendiente >= 0
                    AND ((estado = 'AN' AND saldo_pendiente = 0)
                        OR (estado IN ('PA', 'PE')
                            AND abs(importe_pagado + saldo_pendiente - total)
                                < 0.000001))),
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
        )
        """
    )
    target_columns = (
        "id_venta",
        "id_cliente",
        "id_empleado",
        "fecha_venta",
        "modalidad",
        "tipo_comprobante",
        "moneda",
        "importe_bruto",
        "descuento",
        "total",
        "importe_pagado",
        "saldo_pendiente",
        "estado",
        "fecha_estado",
        "id_empleado_estado",
        "motivo_anulacion",
    )
    defaults = {
        "modalidad": "'PR'",
        "tipo_comprobante": "'BO'",
        "fecha_estado": "NULL",
        "id_empleado_estado": "NULL",
        "motivo_anulacion": "NULL",
    }
    expressions = [
        (
            "CASE WHEN estado = 'AN' THEN 0 ELSE saldo_pendiente END"
            if column == "saldo_pendiente"
            else column
            if column in columns
            else defaults[column]
        )
        for column in target_columns
    ]
    selected_columns = ", ".join(target_columns)
    selected_expressions = ", ".join(expressions)
    connection.exec_driver_sql(
        f"INSERT INTO ventas_new ({selected_columns}) "
        f"SELECT {selected_expressions} FROM ventas"
    )
    connection.exec_driver_sql("DROP TABLE ventas")
    connection.exec_driver_sql("ALTER TABLE ventas_new RENAME TO ventas")
    for index_name, index_columns in (
        ("idx_ventas_id_cliente_fecha", "id_cliente, fecha_venta"),
        ("idx_ventas_id_empleado", "id_empleado"),
        ("idx_ventas_id_empleado_estado", "id_empleado_estado"),
        ("idx_ventas_fecha", "fecha_venta"),
        (
            "idx_ventas_modalidad_estado_fecha",
            "modalidad, estado, fecha_venta",
        ),
    ):
        connection.exec_driver_sql(
            f"CREATE INDEX {index_name} ON ventas ({index_columns})"
        )


def upgrade() -> None:
    connection = op.get_bind()
    _rebuild_sales(connection)

    role_columns = _column_names(connection, "empleados_roles")
    audit_columns = {
        "id_empleado_asignacion": (
            "INTEGER REFERENCES empleados (id_empleado)"
        ),
        "fecha_asignacion": "TEXT",
        "id_empleado_fin": "INTEGER REFERENCES empleados (id_empleado)",
        "fecha_fin_registro": "TEXT",
    }
    for column, definition in audit_columns.items():
        if column not in role_columns:
            connection.exec_driver_sql(
                f"ALTER TABLE empleados_roles ADD COLUMN {column} {definition}"
            )

    receipt_columns = _column_names(connection, "comprobantes")
    detail_schema = connection.execute(
        sa.text(
            "SELECT sql FROM sqlite_master "
            "WHERE type = 'table' AND name = 'detalle_comprobante'"
        )
    ).scalar_one()
    if (
        not RECEIPT_COLUMNS.issubset(receipt_columns)
        or "between 1 and 130" not in detail_schema.lower()
    ):
        _rebuild_receipts(connection)


def downgrade() -> None:
    raise RuntimeError(
        "La reversión de esta revisión puede perder trazabilidad, modalidades y "
        "comprobantes nuevos; realice una copia y una reversión de datos planificada."
    )
