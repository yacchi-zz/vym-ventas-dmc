import sys

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from mcp_servers import rag_server


def test_server_exposes_only_buscar_codigo() -> None:
    tools = rag_server.server._tool_manager.list_tools()

    assert [tool.name for tool in tools] == ["buscar_codigo"]
    assert tools[0].description == (
        "Busca por significado en código y documentación; devuelve ruta, líneas "
        "y fragmento.\n\nEl parámetro tipo permite filtrar por \"python\", "
        "\"markdown\" o \"sql\".\n"
    )
    parametros_tipo = tools[0].parameters["properties"]["tipo"]
    assert parametros_tipo["anyOf"][0]["enum"] == ["python", "markdown", "sql"]
    assert "tipo" not in tools[0].parameters["required"]
    assert str(rag_server.ROOT_DIR) in sys.path


@pytest.mark.parametrize(
    ("cantidad", "esperada"),
    [(-2, 1), (1, 1), (4, 4), (8, 8), (20, 8)],
)
def test_buscar_codigo_limita_cantidad(
    cantidad: int,
    esperada: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    llamadas: list[tuple[str, int, str | None]] = []

    def buscar_falso(
        consulta: str, n: int, tipo: str | None
    ) -> list[dict]:
        llamadas.append((consulta, n, tipo))
        return []

    monkeypatch.setattr(rag_server, "buscar", buscar_falso)

    assert rag_server.buscar_codigo("ventas", cantidad) == []
    assert llamadas == [("ventas", esperada, None)]


@pytest.mark.parametrize("tipo", ["python", "markdown", "sql"])
def test_buscar_codigo_pasa_el_filtro_de_tipo(
    tipo: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    llamadas: list[tuple[str, int, str | None]] = []

    def buscar_falso(
        consulta: str, n: int, tipo: str | None
    ) -> list[dict]:
        llamadas.append((consulta, n, tipo))
        return []

    monkeypatch.setattr(rag_server, "buscar", buscar_falso)

    assert rag_server.buscar_codigo("ventas", tipo=tipo) == []
    assert llamadas == [("ventas", 4, tipo)]


def test_buscar_codigo_convierte_error_de_indice_a_tool_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mensaje = "No hay índice. Ejecuta: poetry run python rag/indexar.py"

    def buscar_falso(
        _consulta: str, n: int, tipo: str | None
    ) -> list[dict]:
        raise RuntimeError(mensaje)

    monkeypatch.setattr(rag_server, "buscar", buscar_falso)

    with pytest.raises(ToolError, match=r"^No hay índice\. Ejecuta: poetry run python rag/indexar\.py$"):
        rag_server.buscar_codigo("ventas")
