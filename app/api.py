from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.esquemas import (
    ActualizarCliente,
    CrearAsignacionRol,
    CrearCliente,
    FinalizarAsignacionRol,
    RespuestaAsignacionRol,
    RespuestaCaracteristicaProducto,
    RespuestaCliente,
    RespuestaDetalleProducto,
    RespuestaDisponibilidadProducto,
    RespuestaEmpleado,
    RespuestaProducto,
    RespuestaToken,
    RespuestaUbigeo,
)
from app.modelos import (
    Caracteristica,
    Categoria,
    Cliente,
    Empleado,
    EmpleadoRol,
    Marca,
    Producto,
    Rol,
    Subcategoria,
    Ubigeo,
)
from app.passwords import verify_password
from app.security import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    AuthenticatedEmployee,
    active_role_names,
    create_access_token,
    require_roles,
)
from app.time_utils import utc_now_iso

auth_router = APIRouter(prefix="/autenticacion", tags=["Autenticación"])
employee_router = APIRouter(prefix="/empleados", tags=["Empleados"])
client_router = APIRouter(prefix="/clientes", tags=["Clientes"])
ubigeo_router = APIRouter(prefix="/ubigeos", tags=["Ubigeos"])
product_router = APIRouter(prefix="/productos", tags=["Productos"])
form_credentials_dependency = Depends()
database_session_dependency = Depends(get_db)
administrator_dependency = Depends(require_roles("ADMINISTRADOR"))
seller_dependency = Depends(require_roles("VENDEDOR"))


@auth_router.post("/iniciar-sesion", response_model=RespuestaToken)
def iniciar_sesion(
    credentials: OAuth2PasswordRequestForm = form_credentials_dependency,
    session: Session = database_session_dependency,
) -> RespuestaToken:
    employee = session.scalar(
        select(Empleado).where(Empleado.usuario == credentials.username)
    )
    if employee is None or employee.estado != "A" or not verify_password(
        credentials.password, employee.contrasena_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos, o cuenta no autorizada.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    roles = active_role_names(session, employee.id_empleado)
    if not roles:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos, o cuenta no autorizada.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return RespuestaToken(
        access_token=create_access_token(employee.id_empleado),
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        roles=sorted(roles),
    )


@employee_router.get("", response_model=list[RespuestaEmpleado])
def buscar_empleados(
    id_empleado: int | None = None,
    nro_documento: str | None = None,
    nombre: str | None = None,
    estado: Literal["A", "I"] | None = None,
    id_rol: int | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = database_session_dependency,
    _administrator: AuthenticatedEmployee = administrator_dependency,
) -> list[RespuestaEmpleado]:
    statement = select(Empleado)
    if id_empleado is not None:
        statement = statement.where(Empleado.id_empleado == id_empleado)
    if nro_documento:
        statement = statement.where(Empleado.nro_documento == nro_documento)
    if nombre:
        term = f"%{nombre.strip()}%"
        statement = statement.where(
            or_(Empleado.nombres.ilike(term), Empleado.apellidos.ilike(term))
        )
    if estado is not None:
        statement = statement.where(Empleado.estado == estado)
    if id_rol is not None:
        today = date.today().isoformat()
        statement = (
            statement.join(
                EmpleadoRol, EmpleadoRol.id_empleado == Empleado.id_empleado
            )
            .where(
                EmpleadoRol.id_rol == id_rol,
                EmpleadoRol.estado == "A",
                EmpleadoRol.fecha_inicio <= today,
                or_(EmpleadoRol.fecha_fin.is_(None), EmpleadoRol.fecha_fin >= today),
            )
        )

    employees = session.scalars(
        statement.order_by(Empleado.id_empleado).limit(limit).offset(offset)
    ).unique()
    return [
        RespuestaEmpleado(
            id_empleado=employee.id_empleado,
            tipo_documento=employee.tipo_documento,
            nro_documento=employee.nro_documento,
            nombres=employee.nombres,
            apellidos=employee.apellidos,
            estado=employee.estado,
            roles=sorted(active_role_names(session, employee.id_empleado)),
        )
        for employee in employees
    ]


@employee_router.post(
    "/{id_empleado}/roles",
    response_model=RespuestaAsignacionRol,
    status_code=status.HTTP_201_CREATED,
)
def asignar_rol_vendedor(
    id_empleado: int,
    payload: CrearAsignacionRol,
    session: Session = database_session_dependency,
    _administrator: AuthenticatedEmployee = administrator_dependency,
) -> RespuestaAsignacionRol:
    employee = session.get(Empleado, id_empleado)
    if employee is None:
        raise HTTPException(status_code=404, detail="Empleado no encontrado.")
    if employee.estado != "A":
        raise HTTPException(
            status_code=409, detail="No se puede asignar el rol a un empleado inactivo."
        )

    role = session.get(Rol, payload.id_rol)
    if role is None or role.nombre.upper() != "VENDEDOR":
        raise HTTPException(
            status_code=422, detail="La asignación debe corresponder al rol VENDEDOR."
        )

    start_date = payload.fecha_inicio.isoformat()
    existing_assignment = session.scalar(
        select(EmpleadoRol).where(
            EmpleadoRol.id_empleado == id_empleado,
            EmpleadoRol.id_rol == role.id_rol,
            or_(
                EmpleadoRol.fecha_fin.is_(None),
                EmpleadoRol.fecha_fin >= start_date,
            ),
        )
    )
    if existing_assignment is not None:
        raise HTTPException(
            status_code=409,
            detail="El empleado ya tiene un periodo de vendedor que se superpone.",
        )

    assignment = EmpleadoRol(
        id_empleado=id_empleado,
        id_rol=role.id_rol,
        fecha_inicio=start_date,
        fecha_fin=None,
        estado="A",
        id_empleado_asignacion=_administrator.id_empleado,
        fecha_asignacion=utc_now_iso(),
    )
    session.add(assignment)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=409, detail="No se pudo guardar la asignación del rol."
        ) from None
    session.refresh(assignment)
    return RespuestaAsignacionRol(
        id_empleado=assignment.id_empleado,
        id_rol=assignment.id_rol,
        fecha_inicio=payload.fecha_inicio,
        fecha_fin=None,
        estado=assignment.estado,
        id_empleado_asignacion=assignment.id_empleado_asignacion,
        fecha_asignacion=assignment.fecha_asignacion,
    )


@employee_router.patch(
    "/{id_empleado}/roles/{id_rol}/{fecha_inicio}",
    response_model=RespuestaAsignacionRol,
)
def finalizar_rol_vendedor(
    id_empleado: int,
    id_rol: int,
    fecha_inicio: date,
    payload: FinalizarAsignacionRol,
    session: Session = database_session_dependency,
    _administrator: AuthenticatedEmployee = administrator_dependency,
) -> RespuestaAsignacionRol:
    role = session.get(Rol, id_rol)
    if role is None or role.nombre.upper() != "VENDEDOR":
        raise HTTPException(status_code=404, detail="Asignación no encontrada.")

    start_date = fecha_inicio.isoformat()
    assignment = session.get(
        EmpleadoRol, (id_empleado, id_rol, start_date)
    )
    if assignment is None:
        raise HTTPException(status_code=404, detail="Asignación no encontrada.")
    if assignment.estado != "A" or assignment.fecha_fin is not None:
        raise HTTPException(status_code=409, detail="La asignación ya está finalizada.")
    if payload.fecha_fin.isoformat() < start_date:
        raise HTTPException(
            status_code=422, detail="La fecha de fin no puede ser anterior al inicio."
        )

    assignment.fecha_fin = payload.fecha_fin.isoformat()
    assignment.estado = "I"
    assignment.id_empleado_fin = _administrator.id_empleado
    assignment.fecha_fin_registro = utc_now_iso()
    session.commit()
    return RespuestaAsignacionRol(
        id_empleado=assignment.id_empleado,
        id_rol=assignment.id_rol,
        fecha_inicio=fecha_inicio,
        fecha_fin=payload.fecha_fin,
        estado=assignment.estado,
        id_empleado_asignacion=assignment.id_empleado_asignacion,
        fecha_asignacion=assignment.fecha_asignacion,
        id_empleado_fin=assignment.id_empleado_fin,
        fecha_fin_registro=assignment.fecha_fin_registro,
    )


@ubigeo_router.get("", response_model=list[RespuestaUbigeo])
def buscar_ubigeos(
    departamento: str | None = None,
    provincia: str | None = None,
    distrito: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    session: Session = database_session_dependency,
    _seller: AuthenticatedEmployee = seller_dependency,
) -> list[RespuestaUbigeo]:
    statement = select(Ubigeo)
    for column, value in (
        (Ubigeo.departamento, departamento),
        (Ubigeo.provincia, provincia),
        (Ubigeo.distrito, distrito),
    ):
        if value:
            statement = statement.where(column.ilike(f"%{value.strip()}%"))
    ubigeos = session.scalars(
        statement.order_by(
            Ubigeo.departamento, Ubigeo.provincia, Ubigeo.distrito, Ubigeo.cod_ubigeo
        )
        .limit(limit)
        .offset(offset)
    )
    return [RespuestaUbigeo.model_validate(row) for row in ubigeos]


@client_router.get("/por-documento", response_model=RespuestaCliente)
def identificar_cliente(
    tipo_documento: Literal["DNI", "RUC", "CE", "PAS"],
    nro_documento: str = Query(min_length=1, max_length=12),
    session: Session = database_session_dependency,
    _seller: AuthenticatedEmployee = seller_dependency,
) -> RespuestaCliente:
    client = session.scalar(
        select(Cliente).where(
            Cliente.tipo_documento == tipo_documento,
            Cliente.nro_documento == nro_documento,
        )
    )
    if client is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado.")
    return RespuestaCliente.model_validate(client)


@client_router.post(
    "", response_model=RespuestaCliente, status_code=status.HTTP_201_CREATED
)
def crear_cliente(
    payload: CrearCliente,
    session: Session = database_session_dependency,
    _seller: AuthenticatedEmployee = seller_dependency,
) -> RespuestaCliente:
    if session.get(Ubigeo, payload.cod_ubigeo) is None:
        raise HTTPException(status_code=422, detail="El ubigeo no existe.")
    existing = session.scalar(
        select(Cliente.id_cliente).where(
            Cliente.tipo_documento == payload.tipo_documento,
            Cliente.nro_documento == payload.nro_documento,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="El documento ya está registrado.")

    client = Cliente(**payload.model_dump(), estado="A")
    session.add(client)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="No se pudo registrar el cliente; verifique el documento y el ubigeo.",
        ) from None
    session.refresh(client)
    return RespuestaCliente.model_validate(client)


@client_router.patch("/{id_cliente}", response_model=RespuestaCliente)
def actualizar_cliente(
    id_cliente: int,
    payload: ActualizarCliente,
    session: Session = database_session_dependency,
    _seller: AuthenticatedEmployee = seller_dependency,
) -> RespuestaCliente:
    client = session.get(Cliente, id_cliente)
    if client is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado.")

    updates = payload.model_dump(exclude_unset=True)
    if "cod_ubigeo" in updates and session.get(Ubigeo, updates["cod_ubigeo"]) is None:
        raise HTTPException(status_code=422, detail="El ubigeo no existe.")
    for field, value in updates.items():
        setattr(client, field, value)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=422, detail="Los datos del cliente no cumplen las restricciones."
        ) from None
    session.refresh(client)
    return RespuestaCliente.model_validate(client)


@product_router.get("", response_model=list[RespuestaProducto])
def buscar_productos(
    id_producto: int | None = None,
    descripcion: str | None = None,
    id_categoria: int | None = None,
    id_subcategoria: int | None = None,
    id_marca: int | None = None,
    precio_min: float | None = Query(default=None, ge=0),
    precio_max: float | None = Query(default=None, ge=0),
    stock_min: int | None = Query(default=None, ge=0),
    stock_max: int | None = Query(default=None, ge=0),
    estado: Literal["A", "I"] | None = "A",
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = database_session_dependency,
    _seller: AuthenticatedEmployee = seller_dependency,
) -> list[RespuestaProducto]:
    if precio_min is not None and precio_max is not None and precio_min > precio_max:
        raise HTTPException(
            status_code=422, detail="precio_min no puede ser mayor que precio_max."
        )
    if stock_min is not None and stock_max is not None and stock_min > stock_max:
        raise HTTPException(
            status_code=422, detail="stock_min no puede ser mayor que stock_max."
        )

    statement = (
        select(Producto, Categoria.descripcion, Subcategoria.descripcion, Marca.nombre)
        .join(Subcategoria, Producto.id_subcategoria == Subcategoria.id_subcategoria)
        .join(Categoria, Subcategoria.id_categoria == Categoria.id_categoria)
        .join(Marca, Producto.id_marca == Marca.id_marca)
    )
    if id_producto is not None:
        statement = statement.where(Producto.id_producto == id_producto)
    if descripcion:
        statement = statement.where(
            Producto.descripcion.ilike(f"%{descripcion.strip()}%")
        )
    if id_categoria is not None:
        statement = statement.where(Subcategoria.id_categoria == id_categoria)
    if id_subcategoria is not None:
        statement = statement.where(Producto.id_subcategoria == id_subcategoria)
    if id_marca is not None:
        statement = statement.where(Producto.id_marca == id_marca)
    if precio_min is not None:
        statement = statement.where(Producto.precio >= precio_min)
    if precio_max is not None:
        statement = statement.where(Producto.precio <= precio_max)
    if stock_min is not None:
        statement = statement.where(Producto.stock >= stock_min)
    if stock_max is not None:
        statement = statement.where(Producto.stock <= stock_max)
    if estado is not None:
        statement = statement.where(Producto.estado == estado)

    rows = session.execute(
        statement.order_by(Producto.id_producto).limit(limit).offset(offset)
    )
    return [
        RespuestaProducto(
            id_producto=product.id_producto,
            descripcion=product.descripcion,
            descripcion_corta=product.descripcion_corta,
            modelo=product.modelo,
            categoria=category,
            subcategoria=subcategory,
            marca=brand,
            unidad=product.unidad,
            moneda=product.moneda,
            precio=product.precio,
            stock=product.stock,
            estado=product.estado,
        )
        for product, category, subcategory, brand in rows
    ]


@product_router.get(
    "/{producto_id}/disponible",
    response_model=RespuestaDisponibilidadProducto,
)
def consultar_disponibilidad_producto(
    producto_id: int,
    cantidad: int = Query(ge=1),
    session: Session = database_session_dependency,
    _seller: AuthenticatedEmployee = seller_dependency,
) -> RespuestaDisponibilidadProducto:
    stock = session.scalar(
        select(Producto.stock).where(Producto.id_producto == producto_id)
    )
    if stock is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado.")

    return RespuestaDisponibilidadProducto(
        disponible=cantidad <= stock,
        stock=stock,
    )


@product_router.get("/{id_producto}", response_model=RespuestaDetalleProducto)
def obtener_producto(
    id_producto: int,
    session: Session = database_session_dependency,
    _seller: AuthenticatedEmployee = seller_dependency,
) -> RespuestaDetalleProducto:
    row = session.execute(
        select(Producto, Categoria.descripcion, Subcategoria.descripcion, Marca.nombre)
        .join(Subcategoria, Producto.id_subcategoria == Subcategoria.id_subcategoria)
        .join(Categoria, Subcategoria.id_categoria == Categoria.id_categoria)
        .join(Marca, Producto.id_marca == Marca.id_marca)
        .where(Producto.id_producto == id_producto)
    ).one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado.")

    product, category, subcategory, brand = row
    characteristics = session.scalars(
        select(Caracteristica)
        .where(Caracteristica.id_producto == id_producto)
        .order_by(Caracteristica.item)
    )
    return RespuestaDetalleProducto(
        id_producto=product.id_producto,
        descripcion=product.descripcion,
        descripcion_corta=product.descripcion_corta,
        modelo=product.modelo,
        categoria=category,
        subcategoria=subcategory,
        marca=brand,
        unidad=product.unidad,
        moneda=product.moneda,
        precio=product.precio,
        precio_final=product.precio,
        stock=product.stock,
        estado=product.estado,
        caracteristicas=[
            RespuestaCaracteristicaProducto(
                item=item.item,
                nombre=item.nombre,
                valor=item.valor,
            )
            for item in characteristics
        ],
    )
