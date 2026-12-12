"""Llama una herramienta del servidor MCP Streamable HTTP."""

from __future__ import annotations

import argparse
import asyncio
import sys

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def _leer_archivo(url: str, ruta: str) -> int:
    async with (
        streamable_http_client(url) as (read_stream, write_stream),
        ClientSession(read_stream, write_stream) as session,
    ):
        await session.initialize()
        resultado = await session.call_tool("leer_archivo", arguments={"ruta": ruta})

    for contenido in resultado.content:
        texto = getattr(contenido, "text", None)
        print(texto if texto is not None else contenido.model_dump_json())

    return 1 if resultado.is_error else 0


def main() -> int:
    """Conecta al servidor y lee un archivo usando la herramienta MCP."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8765/mcp")
    parser.add_argument("--ruta", default="AGENTS.md")
    args = parser.parse_args()
    return asyncio.run(_leer_archivo(args.url, args.ruta))


if __name__ == "__main__":
    sys.exit(main())
