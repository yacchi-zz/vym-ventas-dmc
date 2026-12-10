import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.modelos import Empleado, EmpleadoRol, Rol

ACCESS_TOKEN_EXPIRE_MINUTES = 60
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/autenticacion/iniciar-sesion")
token_dependency = Depends(oauth2_scheme)
database_session_dependency = Depends(get_db)


@dataclass(frozen=True)
class AuthenticatedEmployee:
    id_empleado: int
    usuario: str
    roles: frozenset[str]


def _secret_key() -> str:
    secret = os.environ.get("VENTASTEC_SECRET_KEY")
    if not secret or len(secret.encode("utf-8")) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="La autenticación no está configurada.",
        )
    return secret


def create_access_token(employee_id: int) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(employee_id),
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, _secret_key(), algorithm="HS256")


def active_role_names(
    session: Session, employee_id: int, as_of: date | None = None
) -> frozenset[str]:
    today = (as_of or date.today()).isoformat()
    statement = (
        select(Rol.nombre)
        .join(EmpleadoRol, EmpleadoRol.id_rol == Rol.id_rol)
        .where(
            EmpleadoRol.id_empleado == employee_id,
            EmpleadoRol.estado == "A",
            EmpleadoRol.fecha_inicio <= today,
            or_(EmpleadoRol.fecha_fin.is_(None), EmpleadoRol.fecha_fin >= today),
        )
    )
    return frozenset(name.upper() for name in session.scalars(statement))


def get_current_employee(
    token: str = token_dependency,
    session: Session = database_session_dependency,
) -> AuthenticatedEmployee:
    try:
        payload = jwt.decode(
            token,
            _secret_key(),
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
        employee_id = int(payload["sub"])
    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas o vencidas.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

    employee = session.get(Empleado, employee_id)
    if employee is None or employee.estado != "A":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas o vencidas.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    roles = active_role_names(session, employee_id)
    if not roles:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El empleado no tiene un rol vigente.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return AuthenticatedEmployee(employee.id_empleado, employee.usuario, roles)


def require_roles(*allowed_roles: str) -> Callable[..., AuthenticatedEmployee]:
    normalized_roles = {role.upper() for role in allowed_roles}
    current_employee_dependency = Depends(get_current_employee)

    def dependency(
        employee: AuthenticatedEmployee = current_employee_dependency,
    ) -> AuthenticatedEmployee:
        if not employee.roles.intersection(normalized_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para esta operación.",
            )
        return employee

    return dependency
