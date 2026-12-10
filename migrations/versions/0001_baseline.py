"""Verify the SQLite schema used before transactional API migrations.

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-09
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


BASELINE_COLUMNS = {
    "empleados_roles": {
        "id_empleado",
        "id_rol",
        "fecha_inicio",
        "fecha_fin",
        "estado",
    },
    "ventas": {
        "id_venta",
        "id_cliente",
        "id_empleado",
        "fecha_venta",
        "moneda",
        "importe_bruto",
        "descuento",
        "total",
        "importe_pagado",
        "saldo_pendiente",
        "estado",
    },
    "comprobantes": {
        "id_comprobante",
        "id_venta",
        "id_cliente",
        "id_empleado",
        "tipo_comprobante",
        "serie",
        "numero",
        "fecha_emision",
        "moneda",
        "descuento",
        "subtotal",
        "igv",
        "total",
        "estado",
    },
}


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    for table, expected_columns in BASELINE_COLUMNS.items():
        if table not in tables:
            raise RuntimeError(
                f"No se puede aplicar la migración: falta la tabla base {table}."
            )
        actual_columns = {column["name"] for column in inspector.get_columns(table)}
        missing_columns = expected_columns - actual_columns
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise RuntimeError(
                f"No se puede aplicar la migración: {table} no coincide con "
                f"el esquema base; faltan columnas {missing}."
            )


def downgrade() -> None:
    pass
