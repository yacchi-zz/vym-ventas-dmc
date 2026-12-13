import argparse
import logging
import os
import re
import sys
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ResourceError, ToolError
from mcp.types import ToolAnnotations

MAX_BYTES = 100_000
MAX_SEARCH_RESULTS = 30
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


@server.tool(annotations=ToolAnnotations(read_only_hint=True))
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


@server.tool(annotations=ToolAnnotations(read_only_hint=True))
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


@server.tool(annotations=ToolAnnotations(read_only_hint=True))
def contar_lineas(ruta: str) -> int:
    """Cuenta las líneas de un archivo UTF-8 permitido del proyecto.

    Se aplican las mismas restricciones de ruta que al leer archivos. Un archivo
    vacío tiene cero líneas; una última línea sin salto final también se cuenta.
    """
    archivo = _ruta_segura(ruta)
    if not archivo.is_file():
        raise ToolError(f"El archivo '{ruta}' no existe o no es un archivo")

    try:
        with archivo.open(encoding="utf-8") as contenido:
            return sum(1 for _ in contenido)
    except OSError as exc:
        raise ToolError(f"No se pudo leer el archivo '{ruta}'") from exc
    except UnicodeDecodeError as exc:
        raise ToolError(f"El archivo '{ruta}' no contiene texto UTF-8 válido") from exc


@server.tool(annotations=ToolAnnotations(read_only_hint=True))
def buscar_texto(patron: str) -> list[str]:
    """Busca un texto literal, sin distinguir mayúsculas, en archivos .py y .md.

    Devuelve como máximo 30 coincidencias en formato ruta:línea: texto. Se
    omiten las carpetas y rutas protegidas.
    """
    if not patron.strip():
        raise ToolError("El patrón de búsqueda no puede estar vacío")

    resultados: list[str] = []
    patron_normalizado = patron.casefold()
    for ruta in RAIZ.rglob("*"):
        relativa = ruta.relative_to(RAIZ)
        if any(parte.casefold() in _BLOQUEADOS_CASEFOLD for parte in relativa.parts):
            continue
        if ruta.suffix.casefold() not in {".py", ".md"}:
            continue

        try:
            archivo_seguro = _ruta_segura(ruta)
        except ToolError:
            continue
        if not archivo_seguro.is_file():
            continue

        try:
            with archivo_seguro.open(encoding="utf-8") as contenido:
                for numero, linea in enumerate(contenido, start=1):
                    if patron_normalizado in linea.casefold():
                        texto = linea.rstrip("\r\n")
                        resultados.append(f"{relativa.as_posix()}:{numero}: {texto}")
                        if len(resultados) == MAX_SEARCH_RESULTS:
                            return resultados
        except OSError as exc:
            raise ToolError(f"No se pudo leer el archivo '{relativa.as_posix()}'") from exc
        except UnicodeDecodeError as exc:
            raise ToolError(
                f"El archivo '{relativa.as_posix()}' no contiene texto UTF-8 válido"
            ) from exc

    return resultados


@server.tool(
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False)
)
def guardar_nota(nombre: str, texto: str) -> str:
    """Crea una nota Markdown nueva en docs/notas sin sobrescribir archivos.

    El nombre debe ser un slug de 1 a 40 caracteres en minúsculas, números o
    guiones; el texto puede tener hasta 5 000 caracteres.
    """
    if re.fullmatch(r"[a-z0-9-]{1,40}", nombre) is None:
        raise ToolError(
            "El nombre debe tener de 1 a 40 caracteres: minúsculas, números o guiones"
        )
    if len(texto) > 5_000:
        raise ToolError("El texto de la nota no puede superar los 5 000 caracteres")

    directorio = _ruta_segura("docs/notas")
    destino = _ruta_segura(directorio / f"{nombre}.md")
    try:
        directorio.mkdir(parents=True, exist_ok=True)
        if not directorio.is_dir():
            raise ToolError("La ruta docs/notas no es una carpeta")
        destino = _ruta_segura(directorio / f"{nombre}.md")
        with destino.open("x", encoding="utf-8") as archivo:
            archivo.write(texto)
    except FileExistsError as exc:
        if not destino.exists():
            raise ToolError("No se pudo crear la carpeta docs/notas") from exc
        raise ToolError(f"La nota '{nombre}' ya existe; no se sobrescribió") from exc
    except OSError as exc:
        raise ToolError("No se pudo guardar la nota en docs/notas") from exc

    return f"Nota guardada en docs/notas/{nombre}.md"


@server.resource(
    "adr://lista",
    name="Lista de ADR",
    description="Nombres de los registros de decisiones de arquitectura del proyecto.",
    mime_type="text/plain",
)
def lista_adr() -> str:
    """Devuelve, uno por línea, los nombres de las ADR en docs/adr."""
    try:
        directorio = _ruta_segura("docs/adr")
    except ToolError as exc:
        raise ResourceError(str(exc)) from exc

    if not directorio.is_dir():
        raise ResourceError("No existe la carpeta docs/adr")

    nombres: list[str] = []
    try:
        for entrada in directorio.iterdir():
            if entrada.suffix.casefold() != ".md":
                continue
            try:
                archivo_seguro = _ruta_segura(entrada)
            except ToolError:
                continue
            if archivo_seguro.is_file():
                nombres.append(entrada.name)
    except OSError as exc:
        raise ResourceError("No se pudo listar la carpeta docs/adr") from exc

    return "\n".join(sorted(nombres))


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
