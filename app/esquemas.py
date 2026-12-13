from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RespuestaToken(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    roles: list[str]


class RespuestaRolEmpleado(BaseModel):
    id_rol: int
    nombre_rol: str
    fecha_inicio: date
    fecha_fin: date | None
    estado: str


class RespuestaEmpleado(BaseModel):
    id_empleado: int
    tipo_documento: str
    nro_documento: str
    nombres: str
    apellidos: str
    estado: str
    roles: list[str]


class CrearAsignacionRol(BaseModel):
    id_rol: int
    fecha_inicio: date = Field(default_factory=date.today)


class FinalizarAsignacionRol(BaseModel):
    fecha_fin: date = Field(default_factory=date.today)


class RespuestaAsignacionRol(BaseModel):
    id_empleado: int
    id_rol: int
    fecha_inicio: date
    fecha_fin: date | None
    estado: str
    id_empleado_asignacion: int | None = None
    fecha_asignacion: str | None = None
    id_empleado_fin: int | None = None
    fecha_fin_registro: str | None = None


class RespuestaUbigeo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    cod_ubigeo: str
    departamento: str
    provincia: str | None
    distrito: str | None


class CrearCliente(BaseModel):
    tipo_documento: Literal["DNI", "RUC", "CE", "PAS"]
    nro_documento: str = Field(min_length=1, max_length=12)
    nombre_completo: str = Field(min_length=1, max_length=150)
    tipo_cliente: Literal["N", "J"]
    direccion: str = Field(min_length=1, max_length=100)
    cod_ubigeo: str = Field(min_length=6, max_length=6)
    telefono: str | None = Field(default=None, max_length=12)
    celular: str | None = Field(default=None, max_length=9)
    email: str | None = Field(default=None, max_length=100)

    @model_validator(mode="after")
    def validar_documento_legal(self) -> "CrearCliente":
        if self.tipo_cliente == "J" and self.tipo_documento != "RUC":
            raise ValueError("Una persona jurídica debe registrarse con RUC.")
        return self


class ActualizarCliente(BaseModel):
    nombre_completo: str | None = Field(default=None, min_length=1, max_length=150)
    direccion: str | None = Field(default=None, min_length=1, max_length=100)
    cod_ubigeo: str | None = Field(default=None, min_length=6, max_length=6)
    telefono: str | None = Field(default=None, max_length=12)
    celular: str | None = Field(default=None, max_length=9)
    email: str | None = Field(default=None, max_length=100)
    estado: Literal["A", "I"] | None = None

    @model_validator(mode="after")
    def validar_actualizacion(self) -> "ActualizarCliente":
        if not self.model_fields_set:
            raise ValueError("Debe proporcionar al menos un campo para actualizar.")
        required_fields = {"nombre_completo", "direccion", "cod_ubigeo"}
        invalid_nulls = required_fields.intersection(self.model_fields_set)
        if any(getattr(self, name) is None for name in invalid_nulls):
            raise ValueError("Nombre, dirección y ubigeo no pueden quedar vacíos.")
        return self


class RespuestaCliente(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_cliente: int
    tipo_documento: str
    nro_documento: str
    nombre_completo: str
    tipo_cliente: str
    direccion: str | None
    cod_ubigeo: str | None
    telefono: str | None
    celular: str | None
    email: str | None
    estado: str


class RespuestaProducto(BaseModel):
    id_producto: int
    descripcion: str
    descripcion_corta: str | None
    modelo: str | None
    categoria: str
    subcategoria: str
    marca: str
    unidad: str
    moneda: str
    precio: float
    stock: int
    estado: str


class RespuestaDisponibilidadProducto(BaseModel):
    disponible: bool
    stock: int


class RespuestaCaracteristicaProducto(BaseModel):
    item: int
    nombre: str
    valor: str


class RespuestaDetalleProducto(RespuestaProducto):
    precio_final: float
    precio_incluye_igv: bool = True
    caracteristicas: list[RespuestaCaracteristicaProducto]
