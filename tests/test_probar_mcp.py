import sys
from pathlib import Path

from scripts import probar_mcp


def test_stdio_mode_passes_sql_as_one_argument(
    monkeypatch,
) -> None:
    llamada: dict[str, object] = {}

    async def llamar(
        servidor: Path, herramienta: str, argumentos: dict[str, str | int]
    ) -> int:
        llamada["servidor"] = servidor
        llamada["herramienta"] = herramienta
        llamada["argumentos"] = argumentos
        return 0

    monkeypatch.setattr(probar_mcp, "_llamar_herramienta_stdio", llamar)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "probar_mcp.py",
            "mcp_servers/db_server.py",
            "consulta_sql",
            "sql=SELECT 1; DROP TABLE productos",
        ],
    )

    assert probar_mcp.main() == 0
    assert llamada == {
        "servidor": probar_mcp.DB_SERVER_PATH,
        "herramienta": "consulta_sql",
        "argumentos": {"sql": "SELECT 1; DROP TABLE productos"},
    }


def test_stdio_mode_calls_rag_tool_with_typed_arguments(
    monkeypatch,
) -> None:
    llamada: dict[str, object] = {}

    async def llamar(
        servidor: Path, herramienta: str, argumentos: dict[str, str | int]
    ) -> int:
        llamada["servidor"] = servidor
        llamada["herramienta"] = herramienta
        llamada["argumentos"] = argumentos
        return 0

    monkeypatch.setattr(probar_mcp, "_llamar_herramienta_stdio", llamar)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "probar_mcp.py",
            "mcp_servers/rag_server.py",
            "buscar_codigo",
            "consulta=validación de stock",
            "cantidad=2",
        ],
    )

    assert probar_mcp.main() == 0
    assert llamada == {
        "servidor": probar_mcp.RAG_SERVER_PATH,
        "herramienta": "buscar_codigo",
        "argumentos": {"consulta": "validación de stock", "cantidad": 2},
    }


def test_http_mode_preserves_existing_cli(monkeypatch) -> None:
    llamada: list[tuple[str, str, str]] = []

    async def llamar(url: str, herramienta: str, ruta: str) -> int:
        llamada.append((url, herramienta, ruta))
        return 0

    monkeypatch.setattr(probar_mcp, "_llamar_herramienta_http", llamar)
    monkeypatch.setattr(
        sys,
        "argv",
        ["probar_mcp.py", "--herramienta", "contar_lineas", "--ruta", "AGENTS.md"],
    )

    assert probar_mcp.main() == 0
    assert llamada == [
        ("http://127.0.0.1:8765/mcp", "contar_lineas", "AGENTS.md")
    ]
