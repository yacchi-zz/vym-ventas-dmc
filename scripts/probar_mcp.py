"""Llama una herramienta del servidor MCP Streamable HTTP."""

from __future__ import annotations

import argparse
import asyncio
import sys

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def _llamar_herramienta(url: str, herramienta: str, ruta: str) -> int:
    async with (
        streamable_http_client(url) as (read_stream, write_stream),
        ClientSession(read_stream, write_stream) as session,
    ):
        await session.initialize()
        resultado = await session.call_tool(herramienta, arguments={"ruta": ruta})

    if resultado.structured_content is not None:
        print(resultado.structured_content)
    for contenido in resultado.content:
        texto = getattr(contenido, "text", None)
        if texto is not None and resultado.structured_content is None:
            print(texto)
        elif texto is None:
            print(contenido.model_dump_json())

    return 1 if resultado.is_error else 0


def main() -> int:
    """Conecta al servidor y llama una herramienta para un archivo."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8765/mcp")
    parser.add_argument("--ruta", default="AGENTS.md")
    parser.add_argument(
        "--herramienta",
        choices=("leer_archivo", "contar_lineas"),
        default="leer_archivo",
    )
    args = parser.parse_args()
    return asyncio.run(_llamar_herramienta(args.url, args.herramienta, args.ruta))


if __name__ == "__main__":
    sys.exit(main())
