from datetime import date, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.esquemas_ventas import ResumenVenta
from app.modelos import (
    Categoria,
    Cliente,
    Comprobante,
    DetalleVenta,
    Empleado,
    EmpleadoRol,
    Marca,
    PagoVenta,
    Producto,
    Rol,
    Subcategoria,
    Venta,
)
from app.security import AuthenticatedEmployee, require_roles
from app.ventas_api import (
    _payment_response,
    _receipt_response,
)
from app.ventas_api import (
    sale_filter_statement as _consulta_ventas_por_filtros,
)

router = APIRouter(prefix="/reportes", tags=["Reportes"])
database_session_dependency = Depends(get_db)
administrator_dependency = Depends(require_roles("ADMINISTRADOR"))


class InformeVenta(ResumenVenta):
    antiguedad_dias: int | None = None


def _fila_informe_venta(sale: Venta, client_name: str) -> InformeVenta:
    age = None
    if sale.estado == "PE":
        age = (date.today() - date.fromisoformat(sale.fecha_venta[:10])).days
    return InformeVenta(
        id_venta=sale.id_venta,
        id_cliente=sale.id_cliente,
        nombre_cliente=client_name,
        id_empleado=sale.id_empleado,
        fecha_venta=sale.fecha_venta,
        modalidad=sale.modalidad,
        tipo_comprobante=sale.tipo_comprobante,
        moneda=sale.moneda,
        importe_bruto=round(sale.importe_bruto, 2),
        descuento=round(sale.descuento, 2),
        total=round(sale.total, 2),
        importe_pagado=round(sale.importe_pagado, 2),
        saldo_pendiente=round(sale.saldo_pendiente, 2),
        estado=sale.estado,
        fecha_estado=sale.fecha_estado,
        id_empleado_estado=sale.id_empleado_estado,
        motivo_anulacion=sale.motivo_anulacion,
        antiguedad_dias=age,
    )


@router.get("/asignaciones-vendedor", response_model=list[dict[str, Any]])
def informar_asignaciones_vendedor(
    vigencia: Literal["vigentes", "finalizadas", "todas"] = "todas",
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    session: Session = database_session_dependency,
    _administrator: AuthenticatedEmployee = administrator_dependency,
) -> list[dict[str, Any]]:
    today = date.today().isoformat()
    statement = (
        select(
            EmpleadoRol,
            Empleado.nombres,
            Empleado.apellidos,
            Rol.nombre,
        )
        .join(Empleado, Empleado.id_empleado == EmpleadoRol.id_empleado)
        .join(Rol, Rol.id_rol == EmpleadoRol.id_rol)
        .where(Rol.nombre.ilike("VENDEDOR"))
    )
    if vigencia == "vigentes":
        statement = statement.where(
            EmpleadoRol.estado == "A",
            EmpleadoRol.fecha_inicio <= today,
            or_(EmpleadoRol.fecha_fin.is_(None), EmpleadoRol.fecha_fin >= today),
        )
    elif vigencia == "finalizadas":
        statement = statement.where(
            or_(EmpleadoRol.estado == "I", EmpleadoRol.fecha_fin.is_not(None))
        )
    rows = session.execute(
        statement.order_by(
            EmpleadoRol.fecha_inicio.desc(), EmpleadoRol.id_empleado
        )
        .limit(limit)
        .offset(offset)
    )
    return [
        {
            "id_empleado": assignment.id_empleado,
            "nombre_completo": f"{first_name} {last_name}",
            "id_rol": assignment.id_rol,
            "nombre_rol": role_name,
            "fecha_inicio": assignment.fecha_inicio,
            "fecha_fin": assignment.fecha_fin,
            "estado": assignment.estado,
            "vigente": (
                assignment.estado == "A"
                and assignment.fecha_inicio <= today
                and (
                    assignment.fecha_fin is None
                    or assignment.fecha_fin >= today
                )
            ),
            "id_empleado_asignacion": assignment.id_empleado_asignacion,
            "fecha_asignacion": assignment.fecha_asignacion,
            "id_empleado_fin": assignment.id_empleado_fin,
            "fecha_fin_registro": assignment.fecha_fin_registro,
        }
        for assignment, first_name, last_name, role_name in rows
    ]


@router.get("/ventas", response_model=list[InformeVenta])
def informar_ventas(
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    id_empleado: int | None = None,
    id_cliente: int | None = None,
    modalidad: Literal["PR", "TE"] | None = None,
    estado: Literal["PA", "PE", "AN"] | None = None,
    con_descuento: bool | None = None,
    antiguedad_min_dias: int | None = Query(default=None, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    session: Session = database_session_dependency,
    _administrator: AuthenticatedEmployee = administrator_dependency,
) -> list[InformeVenta]:
    statement = _consulta_ventas_por_filtros(
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        id_empleado=id_empleado,
        id_cliente=id_cliente,
        modalidad=modalidad,
        estado=estado,
        con_descuento=con_descuento,
    )
    if antiguedad_min_dias is not None:
        cutoff = (date.today() - timedelta(days=antiguedad_min_dias)).isoformat()
        statement = statement.where(
            Venta.estado == "PE",
            func.substr(Venta.fecha_venta, 1, 10) <= cutoff,
        )
    rows = session.execute(
        statement.order_by(Venta.fecha_venta.desc(), Venta.id_venta.desc())
        .limit(limit)
        .offset(offset)
    )
    return [
        _fila_informe_venta(sale, client_name)
        for sale, client_name in rows
    ]


@router.get(
    "/ventas/{id_venta}/pagos",
    response_model=list[dict[str, Any]],
)
def informar_pagos_venta(
    id_venta: int,
    session: Session = database_session_dependency,
    _administrator: AuthenticatedEmployee = administrator_dependency,
) -> list[dict[str, Any]]:
    sale = session.get(Venta, id_venta)
    if sale is None:
        raise HTTPException(status_code=404, detail="Venta no encontrada.")
    payments = session.scalars(
        select(PagoVenta)
        .where(PagoVenta.id_venta == id_venta)
        .order_by(PagoVenta.fecha_pago, PagoVenta.id_pago)
    )
    return [
        _payment_response(payment, sale.estado).model_dump()
        for payment in payments
    ]


@router.get("/pagos", response_model=list[dict[str, Any]])
def informar_pagos(
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    medio_pago: Literal["EF", "TR"] | None = None,
    estado_venta: Literal["vigente", "anulada", "todas"] = "todas",
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    session: Session = database_session_dependency,
    _administrator: AuthenticatedEmployee = administrator_dependency,
) -> list[dict[str, Any]]:
    statement = select(PagoVenta, Venta).join(
        Venta, Venta.id_venta == PagoVenta.id_venta
    )
    if fecha_desde is not None:
        statement = statement.where(
            func.substr(PagoVenta.fecha_pago, 1, 10) >= fecha_desde.isoformat()
        )
    if fecha_hasta is not None:
        statement = statement.where(
            func.substr(PagoVenta.fecha_pago, 1, 10) <= fecha_hasta.isoformat()
        )
    if medio_pago is not None:
        statement = statement.where(PagoVenta.medio_pago == medio_pago)
    if estado_venta == "vigente":
        statement = statement.where(Venta.estado != "AN")
    elif estado_venta == "anulada":
        statement = statement.where(Venta.estado == "AN")
    rows = session.execute(
        statement.order_by(PagoVenta.fecha_pago.desc(), PagoVenta.id_pago.desc())
        .limit(limit)
        .offset(offset)
    )
    return [
        {
            **_payment_response(payment, sale.estado).model_dump(),
            "saldo_pendiente": round(sale.saldo_pendiente, 2),
        }
        for payment, sale in rows
    ]


@router.get("/productos", response_model=list[dict[str, Any]])
def informar_productos(
    reporte: Literal[
        "por_categoria",
        "por_subcategoria",
        "por_marca",
        "mas_vendidos",
        "con_stock",
        "sin_stock",
    ] = "mas_vendidos",
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    session: Session = database_session_dependency,
    _administrator: AuthenticatedEmployee = administrator_dependency,
) -> list[dict[str, Any]]:
    product_labels = (
        Producto,
        Subcategoria.descripcion,
        Categoria.descripcion,
        Marca.nombre,
    )
    if reporte in {"con_stock", "sin_stock"}:
        statement = (
            select(*product_labels)
            .join(Subcategoria, Subcategoria.id_subcategoria == Producto.id_subcategoria)
            .join(Categoria, Categoria.id_categoria == Subcategoria.id_categoria)
            .join(Marca, Marca.id_marca == Producto.id_marca)
        )
        statement = statement.where(
            Producto.stock > 0 if reporte == "con_stock" else Producto.stock == 0
        )
        rows = session.execute(
            statement.order_by(Producto.descripcion, Producto.id_producto)
            .limit(limit)
            .offset(offset)
        )
        return [
            {
                "id_producto": product.id_producto,
                "descripcion": product.descripcion,
                "categoria": category,
                "subcategoria": subcategory,
                "marca": brand,
                "stock": product.stock,
                "moneda": product.moneda,
                "precio": round(product.precio, 2),
            }
            for product, subcategory, category, brand in rows
        ]

    sale_lines = (
        select(
            DetalleVenta,
            Producto.id_producto.label("product_id"),
            Producto.descripcion.label("product_name"),
            Subcategoria.id_categoria.label("category_id"),
            Categoria.descripcion.label("category_name"),
            Subcategoria.id_subcategoria.label("subcategory_id"),
            Subcategoria.descripcion.label("subcategory_name"),
            Marca.id_marca.label("brand_id"),
            Marca.nombre.label("brand_name"),
        )
        .join(Producto, Producto.id_producto == DetalleVenta.id_producto)
        .join(Subcategoria, Subcategoria.id_subcategoria == Producto.id_subcategoria)
        .join(Categoria, Categoria.id_categoria == Subcategoria.id_categoria)
        .join(Marca, Marca.id_marca == Producto.id_marca)
        .join(Venta, Venta.id_venta == DetalleVenta.id_venta)
        .where(Venta.estado != "AN")
        .subquery()
    )
    if reporte == "por_categoria":
        id_column = sale_lines.c.category_id
        label_column = sale_lines.c.category_name
    elif reporte == "por_subcategoria":
        id_column = sale_lines.c.subcategory_id
        label_column = sale_lines.c.subcategory_name
    elif reporte == "por_marca":
        id_column = sale_lines.c.brand_id
        label_column = sale_lines.c.brand_name
    else:
        id_column = sale_lines.c.product_id
        label_column = sale_lines.c.product_name

    statement = select(
        id_column.label("id"),
        label_column.label("nombre"),
        func.sum(sale_lines.c.cantidad).label("cantidad_vendida"),
        func.round(
            func.sum(sale_lines.c.cantidad * sale_lines.c.precio_unitario), 2
        ).label("importe_bruto"),
    ).group_by(id_column, label_column)
    ordering = (
        func.sum(sale_lines.c.cantidad).desc()
        if reporte == "mas_vendidos"
        else label_column
    )
    rows = session.execute(
        statement.order_by(ordering, id_column).limit(limit).offset(offset)
    )
    return [
        {
            "id": row.id,
            "nombre": row.nombre,
            "cantidad_vendida": row.cantidad_vendida,
            "importe_bruto": round(row.importe_bruto or 0, 2),
        }
        for row in rows
    ]


@router.get("/comprobantes", response_model=list[dict[str, Any]])
def informar_comprobantes(
    tipo_comprobante: Literal["BO", "FA"] | None = None,
    venta_anulada: bool | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    session: Session = database_session_dependency,
    _administrator: AuthenticatedEmployee = administrator_dependency,
) -> list[dict[str, Any]]:
    statement = select(Comprobante.id_comprobante).join(
        Venta, Venta.id_venta == Comprobante.id_venta
    )
    if tipo_comprobante is not None:
        statement = statement.where(Comprobante.tipo_comprobante == tipo_comprobante)
    if venta_anulada is True:
        statement = statement.where(Venta.estado == "AN")
    elif venta_anulada is False:
        statement = statement.where(Venta.estado != "AN")
    receipt_ids = session.scalars(
        statement.order_by(Comprobante.fecha_emision.desc())
        .limit(limit)
        .offset(offset)
    )
    return [
        receipt.model_dump()
        for receipt_id in receipt_ids
        if (receipt := _receipt_response(session, receipt_id)) is not None
    ]


@router.get(
    "/clientes/{id_cliente}/compras",
    response_model=list[InformeVenta],
)
def informar_compras_cliente(
    id_cliente: int,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    session: Session = database_session_dependency,
    _administrator: AuthenticatedEmployee = administrator_dependency,
) -> list[InformeVenta]:
    if session.get(Cliente, id_cliente) is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado.")
    rows = session.execute(
        _consulta_ventas_por_filtros(id_cliente=id_cliente)
        .order_by(Venta.fecha_venta.desc(), Venta.id_venta.desc())
        .limit(limit)
        .offset(offset)
    )
    return [
        _fila_informe_venta(sale, client_name)
        for sale, client_name in rows
    ]
