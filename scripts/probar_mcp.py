"""Llama herramientas MCP por HTTP o al servidor ventasTec-db por stdio."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client
from mcp.types import CallToolResult

ROOT_DIR = Path(__file__).resolve().parents[1]
DB_SERVER_PATH = ROOT_DIR / "mcp_servers" / "db_server.py"
RAG_SERVER_PATH = ROOT_DIR / "mcp_servers" / "rag_server.py"


def _imprimir_resultado(resultado: CallToolResult) -> int:
    if resultado.structured_content is not None:
        print(resultado.structured_content)
    for contenido in resultado.content:
        texto = getattr(contenido, "text", None)
        if texto is not None and resultado.structured_content is None:
            print(texto)
        elif texto is None:
            print(contenido.model_dump_json())
    return 1 if resultado.is_error else 0


async def _llamar_herramienta_http(
    url: str, herramienta: str, ruta: str
) -> int:
    async with (
        streamable_http_client(url) as (read_stream, write_stream),
        ClientSession(read_stream, write_stream) as session,
    ):
        await session.initialize()
        resultado = await session.call_tool(herramienta, arguments={"ruta": ruta})

    return _imprimir_resultado(resultado)


async def _llamar_herramienta_stdio(
    servidor: Path, herramienta: str, argumentos: dict[str, str | int]
) -> int:
    parametros = StdioServerParameters(
        command=sys.executable,
        args=[str(servidor)],
        cwd=str(ROOT_DIR),
    )
    async with (
        stdio_client(parametros) as (read_stream, write_stream),
        ClientSession(read_stream, write_stream) as session,
    ):
        await session.initialize()
        resultado = await session.call_tool(herramienta, arguments=argumentos)

    return _imprimir_resultado(resultado)


def _parsear_argumentos(
    argumentos: list[str], enteros: frozenset[str] = frozenset()
) -> dict[str, str | int]:
    resultado: dict[str, str | int] = {}
    for argumento in argumentos:
        nombre, separador, valor = argumento.partition("=")
        if not separador or not nombre:
            raise ValueError(
                f"Argumento inválido '{argumento}'; use el formato nombre=valor"
            )
        if nombre in resultado:
            raise ValueError(f"El argumento '{nombre}' está repetido")
        if nombre in enteros:
            try:
                resultado[nombre] = int(valor)
            except ValueError as exc:
                raise ValueError(
                    f"El argumento '{nombre}' debe ser un entero"
                ) from exc
        else:
            resultado[nombre] = valor
    return resultado


def main() -> int:
    """Conecta por HTTP o inicia ventasTec-db como cliente MCP stdio."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "servidor",
        nargs="?",
        help=(
            "Ruta mcp_servers/db_server.py o mcp_servers/rag_server.py "
            "para usar transporte stdio"
        ),
    )
    parser.add_argument(
        "nombre_herramienta",
        nargs="?",
        help="Nombre de la herramienta MCP (por ejemplo, listar_tablas)",
    )
    parser.add_argument(
        "argumentos_mcp",
        nargs="*",
        help="Argumentos de la herramienta en formato nombre=valor",
    )
    parser.add_argument("--url", default="http://127.0.0.1:8765/mcp")
    parser.add_argument("--ruta", default="AGENTS.md")
    parser.add_argument(
        "--herramienta",
        choices=("leer_archivo", "contar_lineas"),
        default="leer_archivo",
    )
    args = parser.parse_args()

    if args.servidor is None:
        if args.nombre_herramienta is not None or args.argumentos_mcp:
            parser.error("Para usar argumentos MCP indique también el servidor")
        return asyncio.run(
            _llamar_herramienta_http(args.url, args.herramienta, args.ruta)
        )

    if args.nombre_herramienta is None:
        parser.error("Indique el nombre de la herramienta MCP")
    ruta_servidor = Path(args.servidor)
    if not ruta_servidor.is_absolute():
        ruta_servidor = ROOT_DIR / ruta_servidor
    ruta_servidor = ruta_servidor.resolve()
    servidores_stdio = {DB_SERVER_PATH.resolve(), RAG_SERVER_PATH.resolve()}
    if ruta_servidor not in servidores_stdio:
        parser.error(
            "Solo se admiten mcp_servers/db_server.py y "
            "mcp_servers/rag_server.py por stdio"
        )
    if not ruta_servidor.is_file():
        parser.error(f"No existe el servidor MCP: {ruta_servidor}")
    enteros = (
        frozenset({"cantidad"})
        if ruta_servidor == RAG_SERVER_PATH.resolve()
        and args.nombre_herramienta == "buscar_codigo"
        else frozenset()
    )
    try:
        argumentos = _parsear_argumentos(args.argumentos_mcp, enteros)
    except ValueError as exc:
        parser.error(str(exc))
    return asyncio.run(
        _llamar_herramienta_stdio(
            ruta_servidor, args.nombre_herramienta, argumentos
        )
    )


if __name__ == "__main__":
    sys.exit(main())
