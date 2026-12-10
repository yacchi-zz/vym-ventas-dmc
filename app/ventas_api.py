from datetime import date, timedelta
from decimal import Decimal
from html import escape
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import HTMLResponse
from sqlalchemy import case, func, select, update
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.db import get_db
from app.esquemas_ventas import (
    AnularVenta,
    CrearVenta,
    RegistrarPago,
    RespuestaComprobante,
    RespuestaDetalleComprobante,
    RespuestaDetalleVenta,
    RespuestaPago,
    RespuestaVenta,
    ResumenVenta,
)
from app.modelos import (
    Cliente,
    Comprobante,
    DetalleComprobante,
    DetalleVenta,
    PagoVenta,
    Producto,
    TipoComprobante,
    Venta,
)
from app.money import (
    decimal_value,
    from_database_money,
    round_money,
    to_database_money,
)
from app.security import AuthenticatedEmployee, require_roles
from app.time_utils import utc_now_iso

router = APIRouter(tags=["Ventas", "Pagos", "Comprobantes"])
database_session_dependency = Depends(get_db)
seller_dependency = Depends(require_roles("VENDEDOR"))
MONEY_EPSILON = 0.000001
VAT_RATE = Decimal("1.18")


def _sale_summary(
    session: Session, sale_id: int
) -> ResumenVenta | None:
    row = session.execute(
        select(Venta, Cliente.nombre_completo)
        .join(Cliente, Cliente.id_cliente == Venta.id_cliente)
        .where(Venta.id_venta == sale_id)
    ).one_or_none()
    if row is None:
        return None

    sale, client_name = row
    return ResumenVenta(
        id_venta=sale.id_venta,
        id_cliente=sale.id_cliente,
        nombre_cliente=client_name,
        id_empleado=sale.id_empleado,
        fecha_venta=sale.fecha_venta,
        modalidad=sale.modalidad,
        tipo_comprobante=sale.tipo_comprobante,
        moneda=sale.moneda,
        importe_bruto=float(from_database_money(sale.importe_bruto)),
        descuento=float(from_database_money(sale.descuento)),
        total=float(from_database_money(sale.total)),
        importe_pagado=float(from_database_money(sale.importe_pagado)),
        saldo_pendiente=float(from_database_money(sale.saldo_pendiente)),
        estado=sale.estado,
        fecha_estado=sale.fecha_estado,
        id_empleado_estado=sale.id_empleado_estado,
        motivo_anulacion=sale.motivo_anulacion,
    )


def _sale_items(session: Session, sale_id: int) -> list[RespuestaDetalleVenta]:
    rows = session.execute(
        select(DetalleVenta, Producto.descripcion)
        .join(Producto, Producto.id_producto == DetalleVenta.id_producto)
        .where(DetalleVenta.id_venta == sale_id)
        .order_by(DetalleVenta.id_producto)
    )
    items = []
    for detail, description in rows:
        price = decimal_value(detail.precio_unitario)
        amount = round_money(price * detail.cantidad)
        items.append(
            RespuestaDetalleVenta(
                id_producto=detail.id_producto,
                descripcion=description,
                cantidad=detail.cantidad,
                moneda=detail.moneda,
                precio_unitario=float(price),
                importe=float(amount),
            )
        )
    return items


def _sale_response(session: Session, sale_id: int) -> RespuestaVenta | None:
    summary = _sale_summary(session, sale_id)
    if summary is None:
        return None
    return RespuestaVenta(
        **summary.model_dump(),
        items=_sale_items(session, sale_id),
    )


def _payment_response(payment: PagoVenta, sale_state: str) -> RespuestaPago:
    return RespuestaPago(
        id_pago=payment.id_pago,
        id_venta=payment.id_venta,
        id_empleado=payment.id_empleado,
        fecha_pago=payment.fecha_pago,
        medio_pago=payment.medio_pago,
        moneda=payment.moneda,
        importe=float(from_database_money(payment.importe)),
        comentario=payment.comentario,
        estado_venta=sale_state,
    )


def _receipt_response(
    session: Session, receipt_id: int
) -> RespuestaComprobante | None:
    row = session.execute(
        select(Comprobante, Venta.estado)
        .join(Venta, Venta.id_venta == Comprobante.id_venta)
        .where(Comprobante.id_comprobante == receipt_id)
    ).one_or_none()
    if row is None:
        return None

    receipt, sale_state = row
    details = session.scalars(
        select(DetalleComprobante)
        .where(DetalleComprobante.id_comprobante == receipt_id)
        .order_by(DetalleComprobante.id_producto)
    )
    return RespuestaComprobante(
        id_comprobante=receipt.id_comprobante,
        id_venta=receipt.id_venta,
        id_cliente=receipt.id_cliente,
        id_empleado=receipt.id_empleado,
        tipo_comprobante=receipt.tipo_comprobante,
        serie=receipt.serie,
        numero=receipt.numero,
        fecha_emision=receipt.fecha_emision,
        tipo_documento=receipt.tipo_documento,
        nro_documento=receipt.nro_documento,
        nombre_completo=receipt.nombre_completo,
        direccion=receipt.direccion,
        cod_ubigeo=receipt.cod_ubigeo,
        moneda=receipt.moneda,
        importe_bruto=float(from_database_money(receipt.importe_bruto)),
        descuento=float(from_database_money(receipt.descuento)),
        subtotal=(
            float(from_database_money(receipt.subtotal))
            if receipt.subtotal is not None
            else None
        ),
        igv=(
            float(from_database_money(receipt.igv)) if receipt.igv is not None else None
        ),
        total=float(from_database_money(receipt.total)),
        estado=receipt.estado,
        estado_venta=sale_state,
        items=[
            RespuestaDetalleComprobante(
                id_producto=detail.id_producto,
                descripcion=detail.descripcion,
                cantidad=detail.cantidad,
                precio_unitario=float(from_database_money(detail.precio_unitario)),
                importe=float(from_database_money(detail.subtotal)),
            )
            for detail in details
        ],
    )


def _create_receipt(
    session: Session, sale: Venta, issuing_employee_id: int
) -> Comprobante:
    if sale.estado != "PA":
        raise HTTPException(
            status_code=409, detail="Solo se emite comprobante para ventas pagadas."
        )
    if session.scalar(
        select(Comprobante.id_comprobante).where(
            Comprobante.id_venta == sale.id_venta
        )
    ) is not None:
        raise HTTPException(
            status_code=409, detail="La venta ya tiene un comprobante."
        )

    client = session.get(Cliente, sale.id_cliente)
    document = session.get(TipoComprobante, sale.tipo_comprobante)
    if client is None or document is None:
        raise HTTPException(
            status_code=409,
            detail="No se encontró el cliente o tipo de comprobante requerido.",
        )
    if sale.tipo_comprobante == "FA" and client.tipo_documento != "RUC":
        raise HTTPException(
            status_code=409, detail="La factura requiere un cliente registrado con RUC."
        )
    next_number = document.numero + 1
    if next_number > 9_999_999:
        raise HTTPException(
            status_code=409, detail="Se agotó la numeración del comprobante."
        )

    total = from_database_money(sale.total)
    subtotal = round_money(total / VAT_RATE) if sale.tipo_comprobante == "FA" else None
    igv = round_money(total - subtotal) if subtotal is not None else None
    if subtotal is not None and igv is not None and round_money(subtotal + igv) != total:
        raise HTTPException(
            status_code=409, detail="No se pudo cuadrar el subtotal y el IGV."
        )

    document.numero = next_number
    receipt = Comprobante(
        id_venta=sale.id_venta,
        id_cliente=sale.id_cliente,
        id_empleado=issuing_employee_id,
        tipo_comprobante=sale.tipo_comprobante,
        serie=document.serie,
        numero=next_number,
        fecha_emision=utc_now_iso(),
        direccion=client.direccion,
        cod_ubigeo=client.cod_ubigeo,
        moneda=sale.moneda,
        descuento=to_database_money(sale.descuento),
        subtotal=to_database_money(subtotal) if subtotal is not None else None,
        igv=to_database_money(igv) if igv is not None else None,
        total=to_database_money(total),
        estado="PA",
        importe_bruto=to_database_money(sale.importe_bruto),
        tipo_documento=client.tipo_documento,
        nro_documento=client.nro_documento,
        nombre_completo=client.nombre_completo,
    )
    session.add(receipt)
    session.flush()

    details = session.execute(
        select(DetalleVenta, Producto.descripcion)
        .join(Producto, Producto.id_producto == DetalleVenta.id_producto)
        .where(DetalleVenta.id_venta == sale.id_venta)
    )
    for detail, description in details:
        line_amount = round_money(
            decimal_value(detail.precio_unitario) * detail.cantidad
        )
        session.add(
            DetalleComprobante(
                id_comprobante=receipt.id_comprobante,
                id_producto=detail.id_producto,
                descripcion=description,
                cantidad=detail.cantidad,
                precio_unitario=detail.precio_unitario,
                subtotal=to_database_money(line_amount),
            )
        )
    session.flush()
    return receipt


def _commit_or_conflict(session: Session, error: IntegrityError) -> None:
    session.rollback()
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="La operación entra en conflicto con el estado actual de los datos.",
    ) from error


def _handle_database_lock(session: Session, error: OperationalError) -> None:
    session.rollback()
    if "locked" in str(error).lower() or "busy" in str(error).lower():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La base de datos está procesando otra operación; vuelva a intentar.",
        ) from error
    raise error


@router.post(
    "/ventas",
    response_model=RespuestaVenta,
    status_code=status.HTTP_201_CREATED,
)
def crear_venta(
    payload: CrearVenta,
    session: Session = database_session_dependency,
    employee: AuthenticatedEmployee = seller_dependency,
) -> RespuestaVenta:
    client = session.get(Cliente, payload.id_cliente)
    if client is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado.")
    if client.estado != "A":
        raise HTTPException(status_code=409, detail="El cliente está inactivo.")
    if payload.tipo_comprobante == "FA" and client.tipo_documento != "RUC":
        raise HTTPException(
            status_code=422, detail="La factura requiere un cliente registrado con RUC."
        )
    if session.get(TipoComprobante, payload.tipo_comprobante) is None:
        raise HTTPException(
            status_code=409, detail="El tipo de comprobante no está configurado."
        )

    products: dict[int, Producto] = {}
    currencies = set()
    for item in payload.items:
        product = session.get(Producto, item.id_producto)
        if product is None or product.estado != "A":
            raise HTTPException(
                status_code=422,
                detail=f"El producto {item.id_producto} no existe o está inactivo.",
            )
        products[item.id_producto] = product
        currencies.add(product.moneda)
    if len(currencies) != 1:
        raise HTTPException(
            status_code=422,
            detail="No se pueden mezclar monedas distintas en una venta.",
        )

    line_amounts = {
        item.id_producto: round_money(
            Decimal(str(products[item.id_producto].precio)) * item.cantidad
        )
        for item in payload.items
    }
    gross = round_money(sum(line_amounts.values(), start=Decimal(0)))
    discount = round_money(payload.descuento)
    if discount >= gross:
        raise HTTPException(
            status_code=422,
            detail="El descuento debe ser menor que el importe bruto.",
        )
    total = round_money(gross - discount)
    initial_payment = round_money(payload.pago_inicial)
    if initial_payment > total:
        raise HTTPException(
            status_code=422, detail="El pago inicial supera el total de la venta."
        )
    sale_state = "PA" if initial_payment == total else "PE"
    now = utc_now_iso()

    sale = Venta(
        id_cliente=client.id_cliente,
        id_empleado=employee.id_empleado,
        fecha_venta=now,
        modalidad=payload.modalidad,
        tipo_comprobante=payload.tipo_comprobante,
        moneda=next(iter(currencies)),
        importe_bruto=to_database_money(gross),
        descuento=to_database_money(discount),
        total=to_database_money(total),
        importe_pagado=to_database_money(initial_payment),
        saldo_pendiente=to_database_money(total - initial_payment),
        estado=sale_state,
        fecha_estado=now,
        id_empleado_estado=employee.id_empleado,
    )

    try:
        session.add(sale)
        session.flush()
        for item in payload.items:
            product = products[item.id_producto]
            result = session.execute(
                update(Producto)
                .where(
                    Producto.id_producto == product.id_producto,
                    Producto.estado == "A",
                    Producto.stock >= item.cantidad,
                )
                .values(stock=Producto.stock - item.cantidad)
            )
            if result.rowcount != 1:
                raise HTTPException(
                    status_code=409,
                    detail=f"Stock insuficiente para el producto {item.id_producto}.",
                )
            session.add(
                DetalleVenta(
                    id_venta=sale.id_venta,
                    id_producto=product.id_producto,
                    cantidad=item.cantidad,
                    moneda=product.moneda,
                    precio_unitario=product.precio,
                )
            )

        if initial_payment > 0:
            session.add(
                PagoVenta(
                    id_venta=sale.id_venta,
                    id_empleado=employee.id_empleado,
                    fecha_pago=now,
                    medio_pago=payload.medio_pago,
                    moneda=sale.moneda,
                    importe=to_database_money(initial_payment),
                    comentario=(payload.comentario_pago or "").strip() or None,
                )
            )
        session.flush()
        if sale_state == "PA":
            _create_receipt(session, sale, employee.id_empleado)
        response = _sale_response(session, sale.id_venta)
        if response is None:
            raise RuntimeError("No se pudo recuperar la venta recién confirmada.")
        session.commit()
        return response
    except IntegrityError as error:
        _commit_or_conflict(session, error)
    except OperationalError as error:
        _handle_database_lock(session, error)


@router.get("/ventas", response_model=list[ResumenVenta])
def buscar_ventas(
    id_cliente: int | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    modalidad: Literal["PR", "TE"] | None = None,
    estado: Literal["PA", "PE", "AN"] | None = None,
    con_descuento: bool | None = None,
    antiguedad_min_dias: int | None = Query(default=None, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = database_session_dependency,
    employee: AuthenticatedEmployee = seller_dependency,
) -> list[ResumenVenta]:
    statement = (
        select(Venta, Cliente.nombre_completo)
        .join(Cliente, Cliente.id_cliente == Venta.id_cliente)
        .where(Venta.id_empleado == employee.id_empleado)
    )
    if id_cliente is not None:
        statement = statement.where(Venta.id_cliente == id_cliente)
    if fecha_desde:
        statement = statement.where(Venta.fecha_venta >= fecha_desde)
    if fecha_hasta:
        statement = statement.where(Venta.fecha_venta <= fecha_hasta)
    if modalidad is not None:
        statement = statement.where(Venta.modalidad == modalidad)
    if estado is not None:
        statement = statement.where(Venta.estado == estado)
    if con_descuento is True:
        statement = statement.where(Venta.descuento > 0)
    elif con_descuento is False:
        statement = statement.where(Venta.descuento == 0)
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
    results = []
    for sale, client_name in rows:
        results.append(
            ResumenVenta(
                id_venta=sale.id_venta,
                id_cliente=sale.id_cliente,
                nombre_cliente=client_name,
                id_empleado=sale.id_empleado,
                fecha_venta=sale.fecha_venta,
                modalidad=sale.modalidad,
                tipo_comprobante=sale.tipo_comprobante,
                moneda=sale.moneda,
                importe_bruto=float(from_database_money(sale.importe_bruto)),
                descuento=float(from_database_money(sale.descuento)),
                total=float(from_database_money(sale.total)),
                importe_pagado=float(from_database_money(sale.importe_pagado)),
                saldo_pendiente=float(from_database_money(sale.saldo_pendiente)),
                estado=sale.estado,
                fecha_estado=sale.fecha_estado,
                id_empleado_estado=sale.id_empleado_estado,
                motivo_anulacion=sale.motivo_anulacion,
            )
        )
    return results


@router.get("/ventas/{id_venta}", response_model=RespuestaVenta)
def obtener_venta(
    id_venta: int,
    session: Session = database_session_dependency,
    _employee: AuthenticatedEmployee = seller_dependency,
) -> RespuestaVenta:
    response = _sale_response(session, id_venta)
    if response is None:
        raise HTTPException(status_code=404, detail="Venta no encontrada.")
    return response


@router.post(
    "/ventas/{id_venta}/pagos",
    response_model=RespuestaPago,
    status_code=status.HTTP_201_CREATED,
)
def registrar_pago(
    id_venta: int,
    payload: RegistrarPago,
    session: Session = database_session_dependency,
    employee: AuthenticatedEmployee = seller_dependency,
) -> RespuestaPago:
    sale = session.get(Venta, id_venta)
    if sale is None:
        raise HTTPException(status_code=404, detail="Venta no encontrada.")
    if sale.estado != "PE":
        raise HTTPException(
            status_code=409,
            detail="Solo se aceptan pagos para ventas pendientes.",
        )
    amount = round_money(payload.importe)
    current_balance = from_database_money(sale.saldo_pendiente)
    if amount > current_balance:
        raise HTTPException(
            status_code=422, detail="El pago supera el saldo pendiente."
        )

    now = utc_now_iso()
    payment_float = to_database_money(amount)
    try:
        result = session.execute(
            update(Venta)
            .where(
                Venta.id_venta == id_venta,
                Venta.estado == "PE",
                Venta.saldo_pendiente >= payment_float - MONEY_EPSILON,
            )
            .values(
                importe_pagado=func.round(
                    Venta.importe_pagado + payment_float, 2
                ),
                saldo_pendiente=case(
                    (
                        Venta.saldo_pendiente <= payment_float + MONEY_EPSILON,
                        0,
                    ),
                    else_=func.round(Venta.saldo_pendiente - payment_float, 2),
                ),
                estado=case(
                    (
                        Venta.saldo_pendiente <= payment_float + MONEY_EPSILON,
                        "PA",
                    ),
                    else_="PE",
                ),
                fecha_estado=case(
                    (
                        Venta.saldo_pendiente <= payment_float + MONEY_EPSILON,
                        now,
                    ),
                    else_=Venta.fecha_estado,
                ),
                id_empleado_estado=case(
                    (
                        Venta.saldo_pendiente <= payment_float + MONEY_EPSILON,
                        employee.id_empleado,
                    ),
                    else_=Venta.id_empleado_estado,
                ),
            )
        )
        if result.rowcount != 1:
            raise HTTPException(
                status_code=409,
                detail="La venta cambió mientras se registraba el pago.",
            )
        payment = PagoVenta(
            id_venta=id_venta,
            id_empleado=employee.id_empleado,
            fecha_pago=now,
            medio_pago=payload.medio_pago,
            moneda=sale.moneda,
            importe=payment_float,
            comentario=(payload.comentario or "").strip() or None,
        )
        session.add(payment)
        session.flush()
        session.refresh(sale)
        if sale.estado == "PA":
            _create_receipt(session, sale, employee.id_empleado)
        response = _payment_response(payment, sale.estado)
        session.commit()
        return response
    except IntegrityError as error:
        _commit_or_conflict(session, error)
    except OperationalError as error:
        _handle_database_lock(session, error)


@router.get("/ventas/{id_venta}/pagos", response_model=list[RespuestaPago])
def listar_pagos_venta(
    id_venta: int,
    session: Session = database_session_dependency,
    _employee: AuthenticatedEmployee = seller_dependency,
) -> list[RespuestaPago]:
    sale = session.get(Venta, id_venta)
    if sale is None:
        raise HTTPException(status_code=404, detail="Venta no encontrada.")
    payments = session.scalars(
        select(PagoVenta)
        .where(PagoVenta.id_venta == id_venta)
        .order_by(PagoVenta.fecha_pago, PagoVenta.id_pago)
    )
    return [_payment_response(payment, sale.estado) for payment in payments]


@router.post("/ventas/{id_venta}/anulacion", response_model=RespuestaVenta)
def anular_venta(
    id_venta: int,
    payload: AnularVenta,
    session: Session = database_session_dependency,
    employee: AuthenticatedEmployee = seller_dependency,
) -> RespuestaVenta:
    reason = payload.motivo.strip()
    if not reason:
        raise HTTPException(status_code=422, detail="El motivo es obligatorio.")
    sale = session.get(Venta, id_venta)
    if sale is None:
        raise HTTPException(status_code=404, detail="Venta no encontrada.")
    if sale.estado not in {"PE", "PA"}:
        raise HTTPException(status_code=409, detail="La venta ya está anulada.")
    details = list(
        session.scalars(
            select(DetalleVenta).where(DetalleVenta.id_venta == id_venta)
        )
    )
    now = utc_now_iso()
    try:
        result = session.execute(
            update(Venta)
            .where(Venta.id_venta == id_venta, Venta.estado.in_(("PE", "PA")))
            .values(
                estado="AN",
                fecha_estado=now,
                id_empleado_estado=employee.id_empleado,
                motivo_anulacion=reason,
                saldo_pendiente=0,
            )
        )
        if result.rowcount != 1:
            raise HTTPException(
                status_code=409,
                detail="La venta cambió mientras se procesaba la anulación.",
            )
        for detail in details:
            stock_result = session.execute(
                update(Producto)
                .where(Producto.id_producto == detail.id_producto)
                .values(stock=Producto.stock + detail.cantidad)
            )
            if stock_result.rowcount != 1:
                raise HTTPException(
                    status_code=409,
                    detail="No se pudo revertir el stock de la venta.",
                )
        response = _sale_response(session, id_venta)
        if response is None:
            raise RuntimeError("No se pudo recuperar la venta anulada.")
        session.commit()
        return response
    except IntegrityError as error:
        _commit_or_conflict(session, error)
    except OperationalError as error:
        _handle_database_lock(session, error)


@router.get("/comprobantes", response_model=list[RespuestaComprobante])
def buscar_comprobantes(
    tipo_comprobante: Literal["BO", "FA"] | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    venta_anulada: bool | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = database_session_dependency,
    _employee: AuthenticatedEmployee = seller_dependency,
) -> list[RespuestaComprobante]:
    statement = select(Comprobante.id_comprobante).join(
        Venta, Venta.id_venta == Comprobante.id_venta
    )
    if tipo_comprobante is not None:
        statement = statement.where(Comprobante.tipo_comprobante == tipo_comprobante)
    if fecha_desde is not None:
        statement = statement.where(
            func.substr(Comprobante.fecha_emision, 1, 10) >= fecha_desde.isoformat()
        )
    if fecha_hasta is not None:
        statement = statement.where(
            func.substr(Comprobante.fecha_emision, 1, 10) <= fecha_hasta.isoformat()
        )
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
        receipt
        for receipt_id in receipt_ids
        if (receipt := _receipt_response(session, receipt_id)) is not None
    ]


@router.get("/comprobantes/{id_comprobante}", response_model=RespuestaComprobante)
def obtener_comprobante(
    id_comprobante: int,
    session: Session = database_session_dependency,
    _employee: AuthenticatedEmployee = seller_dependency,
) -> RespuestaComprobante:
    receipt = _receipt_response(session, id_comprobante)
    if receipt is None:
        raise HTTPException(status_code=404, detail="Comprobante no encontrado.")
    return receipt


@router.get(
    "/comprobantes/{id_comprobante}/impresion",
    response_class=HTMLResponse,
    responses={200: {"content": {"text/html": {}}}},
)
def imprimir_comprobante(
    id_comprobante: int,
    session: Session = database_session_dependency,
    _employee: AuthenticatedEmployee = seller_dependency,
) -> HTMLResponse:
    receipt = _receipt_response(session, id_comprobante)
    if receipt is None:
        raise HTTPException(status_code=404, detail="Comprobante no encontrado.")
    item_rows = "".join(
        "<tr>"
        f"<td>{escape(item.descripcion)}</td>"
        f"<td>{item.cantidad}</td>"
        f"<td>{item.precio_unitario:.2f}</td>"
        f"<td>{item.importe:.2f}</td>"
        "</tr>"
        for item in receipt.items
    )
    title = "Boleta" if receipt.tipo_comprobante == "BO" else "Factura"
    html = (
        "<!doctype html><html lang=\"es\"><meta charset=\"utf-8\">"
        f"<title>{title} {escape(receipt.serie)}-{receipt.numero}</title>"
        "<body><main>"
        f"<h1>{title} {escape(receipt.serie)}-{receipt.numero}</h1>"
        f"<p>{escape(receipt.nombre_completo)} · "
        f"{escape(receipt.tipo_documento)} {escape(receipt.nro_documento)}</p>"
        f"<p>{escape(receipt.fecha_emision)} · {escape(receipt.moneda)}</p>"
        "<table><thead><tr><th>Producto</th><th>Cantidad</th>"
        "<th>Precio</th><th>Importe</th></tr></thead>"
        f"<tbody>{item_rows}</tbody></table>"
        f"<p>Bruto: {receipt.importe_bruto:.2f}</p>"
        f"<p>Descuento: {receipt.descuento:.2f}</p>"
        f"<p>Subtotal: {receipt.subtotal if receipt.subtotal is not None else '—'}</p>"
        f"<p>IGV: {receipt.igv if receipt.igv is not None else '—'}</p>"
        f"<strong>Total: {receipt.total:.2f}</strong>"
        "</main></body></html>"
    )
    return HTMLResponse(content=html)


def sale_filter_statement(
    *,
    fecha_desde: str | None = None,
    fecha_hasta: str | None = None,
    id_empleado: int | None = None,
    id_cliente: int | None = None,
    modalidad: Literal["PR", "TE"] | None = None,
    estado: Literal["PA", "PE", "AN"] | None = None,
    con_descuento: bool | None = None,
) -> Any:
    statement = (
        select(Venta, Cliente.nombre_completo)
        .join(Cliente, Cliente.id_cliente == Venta.id_cliente)
    )
    if fecha_desde:
        statement = statement.where(
            func.substr(Venta.fecha_venta, 1, 10) >= fecha_desde.isoformat()
        )
    if fecha_hasta:
        statement = statement.where(
            func.substr(Venta.fecha_venta, 1, 10) <= fecha_hasta.isoformat()
        )
    if id_empleado is not None:
        statement = statement.where(Venta.id_empleado == id_empleado)
    if id_cliente is not None:
        statement = statement.where(Venta.id_cliente == id_cliente)
    if modalidad is not None:
        statement = statement.where(Venta.modalidad == modalidad)
    if estado is not None:
        statement = statement.where(Venta.estado == estado)
    if con_descuento is True:
        statement = statement.where(Venta.descuento > 0)
    elif con_descuento is False:
        statement = statement.where(Venta.descuento == 0)
    return statement
