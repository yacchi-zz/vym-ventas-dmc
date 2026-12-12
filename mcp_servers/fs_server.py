import argparse
import logging
import os
import sys
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

MAX_BYTES = 100_000
BLOQUEADOS = {".env", ".git", ".venv", "data", ".chroma", "logs", "__pycache__"}
_BLOQUEADOS_CASEFOLD = frozenset(nombre.casefold() for nombre in BLOQUEADOS)
RAIZ = Path(
    os.environ.get("FS_RAIZ", Path(__file__).resolve().parents[1])
).resolve()

logging.basicConfig(level=logging.INFO, stream=sys.stderr)
logger = logging.getLogger(__name__)

server = MCPServer(name="ventasTec-archivos", version="0.1.0")


def _ruta_segura(relativa: str | Path) -> Path:
    """Resuelve una ruta del proyecto y rechaza escapes o directorios protegidos."""
    ruta = Path(relativa)
    destino = (ruta if ruta.is_absolute() else RAIZ / ruta).resolve()

    try:
        partes = destino.relative_to(RAIZ).parts
    except ValueError as exc:
        raise ToolError(
            f"Acceso denegado: '{relativa}' está fuera del proyecto"
        ) from exc

    if any(parte.casefold() in _BLOQUEADOS_CASEFOLD for parte in partes):
        raise ToolError(
            f"Acceso denegado: '{relativa}' es una carpeta o archivo protegido"
        )

    return destino


@server.tool()
def listar_archivos(carpeta: str = ".") -> list[str]:
    """Lista los archivos y carpetas visibles dentro de una carpeta del proyecto.

    Los nombres se devuelven en orden alfabético; las carpetas terminan en "/".
    Las rutas externas y los archivos o directorios protegidos no se muestran.
    """
    directorio = _ruta_segura(carpeta)
    if not directorio.is_dir():
        raise ToolError(f"La ruta '{carpeta}' no existe o no es una carpeta")

    nombres: list[tuple[str, str]] = []
    try:
        for entrada in directorio.iterdir():
            try:
                ruta_segura = _ruta_segura(entrada)
            except ToolError:
                continue
            nombre = entrada.name + ("/" if ruta_segura.is_dir() else "")
            nombres.append((entrada.name.casefold(), nombre))
    except OSError as exc:
        raise ToolError(f"No se pudo listar la carpeta '{carpeta}'") from exc

    return [nombre for _, nombre in sorted(nombres)]


@server.tool()
def leer_archivo(ruta: str) -> str:
    """Lee y devuelve como texto UTF-8 un archivo no protegido del proyecto.

    Solo se permiten archivos de hasta 100 000 bytes. Las rutas fuera del
    proyecto, los archivos protegidos, los archivos inexistentes y los archivos
    demasiado grandes se rechazan.
    """
    archivo = _ruta_segura(ruta)
    if not archivo.is_file():
        raise ToolError(f"El archivo '{ruta}' no existe o no es un archivo")

    try:
        with archivo.open("rb") as contenido:
            datos = contenido.read(MAX_BYTES + 1)
    except OSError as exc:
        raise ToolError(f"No se pudo leer el archivo '{ruta}'") from exc

    if len(datos) > MAX_BYTES:
        raise ToolError(f"El archivo '{ruta}' supera el máximo de {MAX_BYTES} bytes")

    try:
        return datos.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ToolError(f"El archivo '{ruta}' no contiene texto UTF-8 válido") from exc


def main() -> None:
    """Inicia el servidor por stdio o por HTTP según los argumentos recibidos."""
    parser = argparse.ArgumentParser(description="Servidor MCP de archivos del proyecto")
    parser.add_argument(
        "--http",
        action="store_true",
        help="Usa streamable-http en 127.0.0.1:8765",
    )
    args = parser.parse_args()

    if args.http:
        logger.info("Iniciando ventasTec-archivos por streamable-http")
        server.run(transport="streamable-http", host="127.0.0.1", port=8765)
    else:
        logger.info("Iniciando ventasTec-archivos por stdio")
        server.run()


if __name__ == "__main__":
    main()
