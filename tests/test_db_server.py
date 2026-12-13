import asyncio
import json
import sqlite3
import time
from pathlib import Path
from typing import Any

import pytest
from mcp import ClientSession
from mcp.client._memory import InMemoryTransport
from mcp.server.mcpserver.exceptions import ToolError

from mcp_servers import db_server


@pytest.fixture
def database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "ventasTec.db"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE productos (id INTEGER, stock INTEGER)")
        connection.executemany(
            "INSERT INTO productos VALUES (?, ?)",
            [(indice, indice) for indice in range(55)],
        )
    monkeypatch.setattr(db_server, "DATABASE_PATH", path)
    monkeypatch.setattr(db_server, "AUDIT_PATH", tmp_path / "logs" / "auditoria.json")
    return path


def _registros_auditoria() -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in db_server.AUDIT_PATH.read_text(encoding="utf-8").splitlines()
    ]


def test_database_tools_through_in_memory_mcp_client(database: Path) -> None:
    async def verificar_herramientas() -> None:
        async with (
            InMemoryTransport(db_server.server) as (read_stream, write_stream),
            ClientSession(read_stream, write_stream) as session,
        ):
            await session.initialize()

            tablas = await session.call_tool("listar_tablas", {})
            assert not tablas.is_error
            assert tablas.structured_content == {"result": ["productos"]}

            consulta = await session.call_tool(
                "consulta_sql",
                {"sql": "SELECT id, stock FROM productos WHERE id = 0"},
            )
            assert not consulta.is_error
            assert consulta.structured_content == {
                "result": [{"id": 0, "stock": 0}]
            }

            ataques = [
                (
                    "DROP TABLE productos",
                    "Solo se permiten consultas SELECT",
                ),
                (
                    "SELECT 1; DROP TABLE productos",
                    "Solo se permite una sentencia por consulta",
                ),
                (
                    "WITH x AS (SELECT 1) DELETE FROM productos",
                    "La base rechazó la consulta: not authorized",
                ),
            ]
            for sql, mensaje in ataques:
                resultado = await session.call_tool("consulta_sql", {"sql": sql})
                assert resultado.is_error
                texto = "\n".join(
                    getattr(contenido, "text", "")
                    for contenido in resultado.content
                )
                assert mensaje in texto

            consulta_final = await session.call_tool(
                "consulta_sql",
                {"sql": "SELECT stock FROM productos WHERE id = 0"},
            )
            assert not consulta_final.is_error
            assert consulta_final.structured_content == {
                "result": [{"stock": 0}]
            }

    asyncio.run(verificar_herramientas())


def test_consulta_sql_limits_rows_and_audits(database: Path) -> None:
    filas = db_server.consulta_sql("SELECT id, stock FROM productos ORDER BY id;")

    assert len(filas) == 50
    assert filas[0] == {"id": 0, "stock": 0}
    registro = _registros_auditoria()[0]
    assert registro["herramienta"] == "consulta_sql"
    assert registro["entrada"] == {"sql": "SELECT id, stock FROM productos ORDER BY id;"}
    assert len(registro["resultado"]) == 50
    assert registro["fecha"]


def test_consulta_sql_interrupts_cartesian_query_after_timeout(
    database: Path,
) -> None:
    aliases = ", ".join(f"productos {alias}" for alias in "abcdefghij")
    sql = f"SELECT count(*) FROM {aliases}"
    inicio = time.monotonic()

    with pytest.raises(ToolError, match="La consulta superó el límite de 2 segundos"):
        db_server.consulta_sql(sql)

    assert time.monotonic() - inicio < db_server.QUERY_TIMEOUT_SECONDS + 1
    registro = _registros_auditoria()[0]
    assert registro["resultado"]["bloqueado"] is True
    assert db_server.consulta_sql(
        "SELECT count(*) AS cantidad FROM productos"
    ) == [{"cantidad": 55}]


def test_consulta_sql_masks_email_values_before_returning_and_auditing(
    database: Path,
) -> None:
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE correos (email TEXT, nota TEXT)")
        connection.executemany(
            "INSERT INTO correos VALUES (?, ?)",
            [
                ("ana@ejemplo.com", "Mensaje para ana@ejemplo.com"),
                ("juan.perez+ventas@empresa.co", None),
            ],
        )

    filas = db_server.consulta_sql("SELECT email, nota FROM correos ORDER BY email")

    assert filas == [
        {"email": "a***@ejemplo.com", "nota": "Mensaje para ana@ejemplo.com"},
        {"email": "j***@empresa.co", "nota": None},
    ]
    assert _registros_auditoria()[0]["resultado"] == filas


def test_productos_por_subcategoria_filters_orders_and_audits(
    database: Path,
) -> None:
    with sqlite3.connect(database) as connection:
        connection.execute("ALTER TABLE productos ADD COLUMN id_producto INTEGER")
        connection.execute("UPDATE productos SET id_producto = id")
        connection.execute("ALTER TABLE productos ADD COLUMN descripcion_corta TEXT")
        connection.execute("ALTER TABLE productos ADD COLUMN precio REAL")
        connection.execute("ALTER TABLE productos ADD COLUMN id_subcategoria INTEGER")
        connection.execute(
            "CREATE TABLE subcategorias (id_subcategoria INTEGER, descripcion TEXT)"
        )
        connection.executemany(
            "INSERT INTO subcategorias VALUES (?, ?)",
            [(1, "MEMORIA RAM"), (2, "ALMACENAMIENTO")],
        )
        connection.executemany(
            """
            UPDATE productos
            SET descripcion_corta = ?, precio = ?, id_subcategoria = ?
            WHERE id = ?
            """,
            [
                ("RAM lenta", 30.0, 1, 1),
                ("SSD", 10.0, 2, 2),
                ("RAM media", 20.0, 1, 3),
                ("RAM rápida", 10.0, 1, 4),
            ],
        )

    filas = db_server.productos_por_subcategoria("MEMORIA RAM")

    assert filas == [
        {"codigo": 4, "nombre_corto": "RAM rápida", "stock": 4, "precio": 10.0},
        {"codigo": 3, "nombre_corto": "RAM media", "stock": 3, "precio": 20.0},
        {"codigo": 1, "nombre_corto": "RAM lenta", "stock": 1, "precio": 30.0},
    ]
    registro = _registros_auditoria()[0]
    assert registro["herramienta"] == "productos_por_subcategoria"
    assert registro["entrada"] == {"subcategoria": "MEMORIA RAM"}


def test_productos_por_subcategoria_treats_name_as_a_parameter(
    database: Path,
) -> None:
    with sqlite3.connect(database) as connection:
        connection.execute("ALTER TABLE productos ADD COLUMN id_producto INTEGER")
        connection.execute("UPDATE productos SET id_producto = id")
        connection.execute("ALTER TABLE productos ADD COLUMN descripcion_corta TEXT")
        connection.execute("ALTER TABLE productos ADD COLUMN precio REAL")
        connection.execute("ALTER TABLE productos ADD COLUMN id_subcategoria INTEGER")
        connection.execute(
            "CREATE TABLE subcategorias (id_subcategoria INTEGER, descripcion TEXT)"
        )
        connection.execute("INSERT INTO subcategorias VALUES (?, ?)", (1, "MEMORIA RAM"))
        connection.execute(
            "UPDATE productos SET id_subcategoria = ? WHERE id = ?",
            (1, 1),
        )

    assert (
        db_server.productos_por_subcategoria("MEMORIA RAM' OR 1=1 --") == []
    )


@pytest.mark.parametrize(
    ("sql", "mensaje"),
    [
        ("SELECT 1; SELECT 2", "Solo se permite una sentencia por consulta"),
        ("DELETE FROM productos", "Solo se permiten consultas SELECT"),
    ],
)
def test_consulta_sql_blocks_invalid_statements_and_audits(
    database: Path, sql: str, mensaje: str
) -> None:
    with pytest.raises(ToolError, match=mensaje):
        db_server.consulta_sql(sql)

    assert _registros_auditoria()[0]["resultado"]["bloqueado"] is True


def test_authorizer_blocks_writes_from_with_clause(database: Path) -> None:
    with pytest.raises(ToolError, match="La base rechazó la consulta: not authorized"):
        db_server.consulta_sql(
            "WITH objetivo AS (SELECT 0) DELETE FROM productos WHERE id = 0"
        )

    assert db_server.consulta_sql(
        "SELECT stock FROM productos WHERE id = 0"
    ) == [{"stock": 0}]


def test_database_tools_list_tables_and_describe_existing_table(database: Path) -> None:
    assert db_server.listar_tablas() == ["productos"]
    assert "CREATE TABLE productos" in db_server.describir_tabla("productos")
    with pytest.raises(ToolError, match="No existe la tabla"):
        db_server.describir_tabla("desconocida")


def test_read_only_connection_uses_posix_file_uri(database: Path) -> None:
    connection = db_server._conectar_db()
    try:
        connection.set_authorizer(None)
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            connection.execute("INSERT INTO productos VALUES (99, 99)")
    finally:
        connection.close()


def test_crear_cliente_posts_to_api_and_redacts_token_in_audit(
    database: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Respuesta:
        status_code = 201
        text = '{"id_cliente": 4}'

    llamadas: list[tuple[str, dict[str, Any]]] = []

    def post(url: str, **kwargs: Any) -> Respuesta:
        llamadas.append((url, kwargs))
        return Respuesta()

    monkeypatch.setattr(db_server.httpx, "post", post)
    resultado = db_server.crear_cliente(
        "DNI",
        "12345678",
        "Ana Ejemplo",
        "N",
        "Calle 1",
        "123456",
        token="secreto",
    )

    assert resultado == '{"id_cliente": 4}'
    assert llamadas[0][0] == "http://127.0.0.1:8000/clientes"
    assert llamadas[0][1]["headers"] == {"Authorization": "Bearer secreto"}
    assert _registros_auditoria()[0]["entrada"]["token"] == "[REDACTADO]"


def test_crear_cliente_reports_api_error(
    database: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Respuesta:
        status_code = 409
        text = '{"detail":"El documento ya está registrado."}'

        @staticmethod
        def json() -> dict[str, str]:
            return {"detail": "El documento ya está registrado."}

    monkeypatch.setattr(db_server.httpx, "post", lambda *_args, **_kwargs: Respuesta())

    with pytest.raises(
        ToolError,
        match=r"La API rechazó el registro \(409\): El documento ya está registrado\.",
    ):
        db_server.crear_cliente(
            "DNI", "12345678", "Ana Ejemplo", "N", "Calle 1", "123456"
        )


def test_buscar_cliente_gets_api_without_opening_sqlite(
    database: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Respuesta:
        status_code = 200
        text = '{"id_cliente":4,"nombre_completo":"Ana Ejemplo"}'

    llamadas: list[tuple[str, dict[str, Any]]] = []

    def get(url: str, **kwargs: Any) -> Respuesta:
        llamadas.append((url, kwargs))
        return Respuesta()

    monkeypatch.setattr(db_server.httpx, "get", get)
    monkeypatch.setattr(
        db_server,
        "_conectar_db",
        lambda: pytest.fail("buscar_cliente no debe abrir una conexión SQLite"),
    )

    resultado = db_server.buscar_cliente(
        "DNI", "12345678", token="secreto"
    )

    assert resultado == Respuesta.text
    assert llamadas == [
        (
            "http://127.0.0.1:8000/clientes/por-documento",
            {
                "params": {
                    "tipo_documento": "DNI",
                    "nro_documento": "12345678",
                },
                "headers": {"Authorization": "Bearer secreto"},
                "timeout": 10.0,
            },
        )
    ]
    assert _registros_auditoria()[0]["entrada"]["token"] == "[REDACTADO]"


def test_buscar_cliente_reports_api_error(
    database: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Respuesta:
        status_code = 404
        text = '{"detail":"Cliente no encontrado."}'

        @staticmethod
        def json() -> dict[str, str]:
            return {"detail": "Cliente no encontrado."}

    monkeypatch.setattr(db_server.httpx, "get", lambda *_args, **_kwargs: Respuesta())

    with pytest.raises(
        ToolError,
        match=r"La API rechazó la consulta \(404\): Cliente no encontrado\.",
    ):
        db_server.buscar_cliente("DNI", "12345678")


def test_schema_resource_and_analysis_prompt(
    database: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    schema = database.parent / "schema.sql"
    schema.write_text("CREATE TABLE productos (id INTEGER);", encoding="utf-8")
    monkeypatch.setattr(db_server, "SCHEMA_PATH", schema)

    assert db_server.esquema_ventasTec() == "CREATE TABLE productos (id INTEGER);"
    prompt = db_server.analizar_Productos("existencias")
    assert "1. Lee el recurso esquema://ventasTec" in prompt
    assert "2. Consulta los datos usando consulta_sql con una consulta SELECT." in prompt
    assert "tabla de resultados y exactamente 3 conclusiones" in prompt
