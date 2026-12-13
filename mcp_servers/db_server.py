"""Servidor MCP de acceso seguro a la base de datos VentasTec."""

from __future__ import annotations

import json
import logging
import re
import sqlite3
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import TypeVar

import httpx
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ResourceError, ToolError

ROOT_DIR = Path(__file__).resolve().parents[1]
DATABASE_PATH = ROOT_DIR / "data" / "ventasTec.db"
SCHEMA_PATH = ROOT_DIR / "db" / "schema.sql"
AUDIT_PATH = ROOT_DIR / "logs" / "auditoria.json"
MAX_ROWS = 50
QUERY_TIMEOUT_SECONDS = 2.0
PROGRESS_CHECK_INTERVAL = 10_000
EMAIL_PATTERN = re.compile(
    r"([^@\s]+)@((?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+[A-Za-z]{2,})"
)
ALLOWED_SQLITE_ACTIONS = frozenset(
    {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}
)

logging.basicConfig(level=logging.INFO, stream=sys.stderr)
logger = logging.getLogger(__name__)

server = MCPServer(name="ventasTec-db", version="0.1.0")
T = TypeVar("T")


def _registrar_auditoria(
    herramienta: str, entrada: dict[str, object], resultado: object
) -> None:
    registro = {
        "fecha": datetime.now(UTC).isoformat(),
        "herramienta": herramienta,
        "entrada": entrada,
        "resultado": resultado,
    }
    try:
        AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
        with AUDIT_PATH.open("a", encoding="utf-8") as archivo:
            archivo.write(json.dumps(registro, ensure_ascii=False, default=str) + "\n")
    except OSError as exc:
        logger.exception("No se pudo escribir la auditoría MCP")
        raise ToolError("No se pudo escribir la auditoría") from exc


def _auditar(
    herramienta: str, entrada: dict[str, object], accion: Callable[[], T]
) -> T:
    try:
        resultado = accion()
    except Exception as exc:
        _registrar_auditoria(
            herramienta, entrada, {"error": str(exc), "bloqueado": True}
        )
        raise

    _registrar_auditoria(herramienta, entrada, resultado)
    return resultado


def _conectar_db() -> sqlite3.Connection:
    ruta = DATABASE_PATH.resolve().as_posix()
    conexion = sqlite3.connect(f"file:{ruta}?mode=ro", uri=True)
    conexion.row_factory = sqlite3.Row
    conexion.set_authorizer(
        lambda accion, *_: (
            sqlite3.SQLITE_OK
            if accion in ALLOWED_SQLITE_ACTIONS
            else sqlite3.SQLITE_DENY
        )
    )
    return conexion


def _enmascarar_email(valor: str) -> str:
    coincidencia = EMAIL_PATTERN.fullmatch(valor)
    if coincidencia is None:
        return valor
    return f"{coincidencia.group(1)[0]}***@{coincidencia.group(2)}"


def _valor_enmascarado(
    valor: str | bytes | float | None,
) -> str | int | float | None:
    if isinstance(valor, bytes):
        valor = valor.decode("utf-8", errors="replace")
    if isinstance(valor, str):
        return _enmascarar_email(valor)
    return valor


def _consulta_sql(sql: str) -> list[dict[str, str | int | float | None]]:
    consulta = sql.strip()
    if consulta.endswith(";"):
        consulta = consulta[:-1].rstrip()
    if ";" in consulta:
        raise ToolError("Solo se permite una sentencia por consulta")
    if re.match(r"^(?:SELECT|WITH)\b", consulta, flags=re.IGNORECASE) is None:
        raise ToolError("Solo se permiten consultas SELECT")

    conexion: sqlite3.Connection | None = None
    limite_tiempo = 0.0
    tiempo_agotado = False

    def comprobar_tiempo() -> int:
        nonlocal tiempo_agotado
        if time.monotonic() >= limite_tiempo:
            tiempo_agotado = True
            return 1
        return 0

    try:
        conexion = _conectar_db()
        limite_tiempo = time.monotonic() + QUERY_TIMEOUT_SECONDS
        conexion.set_progress_handler(comprobar_tiempo, PROGRESS_CHECK_INTERVAL)
        cursor = conexion.execute(consulta)
        nombres = [columna[0] for columna in cursor.description or ()]
        filas = cursor.fetchmany(MAX_ROWS)
        return [
            {
                nombre: _valor_enmascarado(valor)
                for nombre, valor in zip(nombres, fila, strict=True)
            }
            for fila in filas
        ]
    except sqlite3.Error as exc:
        if tiempo_agotado:
            raise ToolError(
                f"La consulta superó el límite de {QUERY_TIMEOUT_SECONDS:g} segundos"
            ) from exc
        raise ToolError(f"La base rechazó la consulta: {exc}") from exc
    finally:
        if conexion is not None:
            conexion.close()


@server.tool()
def consulta_sql(sql: str) -> list[dict[str, str | int | float | None]]:
    """Ejecuta una consulta SELECT de solo lectura y devuelve hasta 50 filas."""
    return _auditar("consulta_sql", {"sql": sql}, lambda: _consulta_sql(sql))


def _productos_por_subcategoria(
    subcategoria: str,
) -> list[dict[str, str | int | float | None]]:
    conexion: sqlite3.Connection | None = None
    try:
        conexion = _conectar_db()
        filas = conexion.execute(
            """
            SELECT p.id_producto AS codigo,
                   p.descripcion_corta AS nombre_corto,
                   p.stock,
                   p.precio
            FROM productos AS p
            JOIN subcategorias AS s
              ON s.id_subcategoria = p.id_subcategoria
            WHERE s.descripcion = ?
            ORDER BY p.precio ASC, p.id_producto ASC
            LIMIT ?
            """,
            (subcategoria, MAX_ROWS),
        ).fetchmany(MAX_ROWS)
        return [dict(fila) for fila in filas]
    except sqlite3.Error as exc:
        raise ToolError(f"La base rechazó la consulta: {exc}") from exc
    finally:
        if conexion is not None:
            conexion.close()


@server.tool()
def productos_por_subcategoria(
    subcategoria: str,
) -> list[dict[str, str | int | float | None]]:
    """Lista hasta 50 productos de una subcategoría, ordenados por precio ascendente."""
    return _auditar(
        "productos_por_subcategoria",
        {"subcategoria": subcategoria},
        lambda: _productos_por_subcategoria(subcategoria),
    )


def _listar_tablas() -> list[str]:
    conexion: sqlite3.Connection | None = None
    try:
        conexion = _conectar_db()
        filas = conexion.execute(
            "SELECT name FROM sqlite_schema "
            "WHERE type = ? AND name NOT LIKE ? ORDER BY name",
            ("table", "sqlite_%"),
        ).fetchmany(MAX_ROWS)
        return [fila["name"] for fila in filas]
    except sqlite3.Error as exc:
        raise ToolError(f"La base rechazó la consulta: {exc}") from exc
    finally:
        if conexion is not None:
            conexion.close()


@server.tool()
def listar_tablas() -> list[str]:
    """Lista las tablas de usuario de la base de datos."""
    return _auditar("listar_tablas", {}, _listar_tablas)


def _describir_tabla(tabla: str) -> str:
    conexion: sqlite3.Connection | None = None
    try:
        conexion = _conectar_db()
        fila = conexion.execute(
            "SELECT sql FROM sqlite_schema WHERE type = ? AND name = ?",
            ("table", tabla),
        ).fetchone()
        if fila is None:
            raise ToolError(f"No existe la tabla '{tabla}'")
        return fila["sql"] or ""
    except sqlite3.Error as exc:
        raise ToolError(f"La base rechazó la consulta: {exc}") from exc
    finally:
        if conexion is not None:
            conexion.close()


@server.tool()
def describir_tabla(tabla: str) -> str:
    """Devuelve la definición SQL de una tabla existente."""
    return _auditar(
        "describir_tabla", {"tabla": tabla}, lambda: _describir_tabla(tabla)
    )


def _detalle_respuesta_api(respuesta: httpx.Response) -> object:
    try:
        cuerpo = respuesta.json()
    except ValueError:
        return respuesta.text
    return cuerpo.get("detail", cuerpo) if isinstance(cuerpo, dict) else cuerpo


@server.tool()
def buscar_cliente(
    tipo_documento: str,
    nro_documento: str,
    api: str = "http://127.0.0.1:8000/clientes/por-documento",
    token: str | None = None,
) -> str:
    """Busca un cliente mediante GET a la API; no consulta ni escribe en SQLite."""
    entrada: dict[str, object] = {
        "api": api,
        "tipo_documento": tipo_documento,
        "nro_documento": nro_documento,
    }
    if token is not None:
        entrada["token"] = "[REDACTADO]"

    def consultar() -> str:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            respuesta = httpx.get(
                api,
                params={
                    "tipo_documento": tipo_documento,
                    "nro_documento": nro_documento,
                },
                headers=headers,
                timeout=10.0,
            )
        except httpx.HTTPError as exc:
            raise ToolError(f"No se pudo conectar con la API: {exc}") from exc

        if respuesta.status_code != 200:
            detalle = _detalle_respuesta_api(respuesta)
            raise ToolError(
                f"La API rechazó la consulta ({respuesta.status_code}): {detalle}"
            )
        return respuesta.text

    return _auditar("buscar_cliente", entrada, consultar)


@server.tool()
def crear_cliente(
    tipo_documento: str,
    nro_documento: str,
    nombre_completo: str,
    tipo_cliente: str,
    direccion: str,
    cod_ubigeo: str,
    telefono: str | None = None,
    celular: str | None = None,
    email: str | None = None,
    api: str = "http://127.0.0.1:8000/clientes",
    token: str | None = None,
) -> str:
    """Registra un cliente en el endpoint API indicado; nunca escribe en SQLite.

    api debe ser el endpoint completo (por defecto /clientes). Proporcione un
    token Bearer de vendedor si la API requiere autenticación.
    """
    payload = {
        "tipo_documento": tipo_documento,
        "nro_documento": nro_documento,
        "nombre_completo": nombre_completo,
        "tipo_cliente": tipo_cliente,
        "direccion": direccion,
        "cod_ubigeo": cod_ubigeo,
        "telefono": telefono,
        "celular": celular,
        "email": email,
    }
    entrada: dict[str, object] = {"api": api, **payload}
    if token is not None:
        entrada["token"] = "[REDACTADO]"

    def enviar() -> str:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            respuesta = httpx.post(
                api,
                json=payload,
                headers=headers,
                timeout=10.0,
            )
        except httpx.HTTPError as exc:
            raise ToolError(f"No se pudo conectar con la API: {exc}") from exc

        if respuesta.status_code != 201:
            detalle = _detalle_respuesta_api(respuesta)
            raise ToolError(
                f"La API rechazó el registro ({respuesta.status_code}): {detalle}"
            )
        return respuesta.text

    return _auditar("crear_cliente", entrada, enviar)


@server.resource(
    "esquema://ventasTec",
    name="Esquema de VentasTec",
    description="Esquema SQL de la base de datos VentasTec.",
    mime_type="text/plain",
)
def esquema_ventasTec() -> str:
    """Devuelve el contenido de db/schema.sql."""

    def leer_esquema() -> str:
        try:
            return SCHEMA_PATH.read_text(encoding="utf-8")
        except OSError as exc:
            raise ResourceError("No se pudo leer db/schema.sql") from exc

    return _auditar("esquema_ventasTec", {}, leer_esquema)


@server.prompt()
def analizar_Productos(enfoque: str = "productos con mayor stock ") -> str:
    """Genera una solicitud de análisis de productos en tres pasos."""
    def crear_prompt() -> str:
        return (
            f"Analiza los datos con este enfoque: {enfoque.strip()}.\n"
            "1. Lee el recurso esquema://ventasTec para conocer el esquema.\n"
            "2. Consulta los datos usando consulta_sql con una consulta SELECT.\n"
            "3. Responde con una tabla de resultados y exactamente 3 conclusiones."
        )

    return _auditar("analizar_Productos", {"enfoque": enfoque}, crear_prompt)


def main() -> None:
    """Inicia el servidor MCP exclusivamente por stdio."""
    logger.info("Iniciando ventasTec-db por stdio")
    server.run()


if __name__ == "__main__":
    main()
