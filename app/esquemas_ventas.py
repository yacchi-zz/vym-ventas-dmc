from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CrearDetalleVenta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_producto: int = Field(gt=0)
    cantidad: int = Field(ge=1, le=999)


class CrearVenta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_cliente: int = Field(gt=0)
    modalidad: Literal["PR", "TE"] = "PR"
    tipo_comprobante: Literal["BO", "FA"] = "BO"
    descuento: Decimal = Field(
        default=Decimal("0.00"),
        ge=Decimal(0),
        max_digits=12,
        decimal_places=2,
    )
    items: list[CrearDetalleVenta] = Field(min_length=1, max_length=100)
    pago_inicial: Decimal = Field(
        default=Decimal("0.00"),
        ge=Decimal(0),
        max_digits=12,
        decimal_places=2,
    )
    medio_pago: Literal["EF", "TR"] | None = None
    comentario_pago: str | None = Field(default=None, max_length=150)

    @model_validator(mode="after")
    def validar_venta(self) -> "CrearVenta":
        product_ids = [item.id_producto for item in self.items]
        if len(product_ids) != len(set(product_ids)):
            raise ValueError("No repita productos en el detalle de la venta.")
        if self.pago_inicial > 0 and self.medio_pago is None:
            raise ValueError("Indique el medio de pago para el pago inicial.")
        return self


class RegistrarPago(BaseModel):
    model_config = ConfigDict(extra="forbid")

    importe: Decimal = Field(
        gt=Decimal(0),
        max_digits=12,
        decimal_places=2,
    )
    medio_pago: Literal["EF", "TR"]
    comentario: str | None = Field(default=None, max_length=150)


class AnularVenta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    motivo: str = Field(min_length=1, max_length=150)


class RespuestaDetalleVenta(BaseModel):
    id_producto: int
    descripcion: str
    cantidad: int
    moneda: str
    precio_unitario: float
    importe: float


class ResumenVenta(BaseModel):
    id_venta: int
    id_cliente: int
    nombre_cliente: str
    id_empleado: int
    fecha_venta: str
    modalidad: str
    tipo_comprobante: str
    moneda: str
    importe_bruto: float
    descuento: float
    total: float
    importe_pagado: float
    saldo_pendiente: float
    estado: str
    fecha_estado: str | None
    id_empleado_estado: int | None
    motivo_anulacion: str | None


class RespuestaVenta(ResumenVenta):
    items: list[RespuestaDetalleVenta]


class RespuestaPago(BaseModel):
    id_pago: int
    id_venta: int
    id_empleado: int
    fecha_pago: str
    medio_pago: str
    moneda: str
    importe: float
    comentario: str | None
    estado_venta: str


class RespuestaDetalleComprobante(BaseModel):
    id_producto: int
    descripcion: str
    cantidad: int
    precio_unitario: float
    importe: float


class RespuestaComprobante(BaseModel):
    id_comprobante: int
    id_venta: int
    id_cliente: int
    id_empleado: int
    tipo_comprobante: str
    serie: str
    numero: int
    fecha_emision: str
    tipo_documento: str
    nro_documento: str
    nombre_completo: str
    direccion: str | None
    cod_ubigeo: str | None
    moneda: str
    importe_bruto: float
    descuento: float
    subtotal: float | None
    igv: float | None
    total: float
    estado: str
    estado_venta: str
    items: list[RespuestaDetalleComprobante]
