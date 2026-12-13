import logging
import sys
from pathlib import Path
from typing import Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

ROOT_DIR = Path(__file__).resolve().parents[1]
RUTA_RAIZ = str(ROOT_DIR)
if RUTA_RAIZ not in sys.path:
    sys.path.insert(0, RUTA_RAIZ)

from rag.buscar import buscar

logging.basicConfig(level=logging.INFO, stream=sys.stderr)
logger = logging.getLogger(__name__)

server = MCPServer(name="ventasTec-contexto", version="0.1.0")


@server.tool()
def buscar_codigo(
    consulta: str,
    cantidad: int = 4,
    tipo: Literal["python", "markdown", "sql"] | None = None,
) -> list[dict]:
    """Busca por significado en código y documentación; devuelve ruta, líneas y fragmento.

    El parámetro tipo permite filtrar por "python", "markdown" o "sql".
    """
    try:
        return buscar(
            consulta,
            n=min(max(cantidad, 1), 8),
            tipo=tipo,
        )
    except RuntimeError as exc:
        raise ToolError(str(exc)) from exc


def main() -> None:
    logger.info("Iniciando ventasTec-contexto por stdio")
    server.run()


if __name__ == "__main__":
    main()
