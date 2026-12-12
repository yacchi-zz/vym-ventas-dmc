"""Genera configuraciones MCP locales para los clientes del proyecto."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
SERVIDORES = (
    ("ventasTec-archivos", Path("mcp_servers/fs_server.py")),
    ("ventasTec-db", Path("mcp_servers/db_server.py")),
    ("ventasTec-contexto", Path("mcp_servers/rag_server.py")),
)
ARCHIVOS_CONFIG = (
    Path(".mcp.json"),
    Path(".agents/mcp_config.json"),
    Path(".gemini/settings.json"),
    Path(".codex/config.toml"),
)


def _toml_string(valor: str) -> str:
    """Codifica una cadena como una cadena básica TOML."""
    return json.dumps(valor, ensure_ascii=False)


def main() -> None:
    """Escribe la configuración para los servidores y clientes MCP disponibles."""
    configuraciones_servidor = {
        nombre: {
            "command": sys.executable,
            "args": [str((ROOT_DIR / ruta).resolve())],
        }
        for nombre, ruta in SERVIDORES
        if (ROOT_DIR / ruta).is_file()
    }

    configuracion_clientes = (
        {"mcpServers": configuraciones_servidor},
        {"mcpServers": configuraciones_servidor},
        {
            "context": {"fileName": ["AGENTS.md"]},
            "mcpServers": configuraciones_servidor,
        },
    )
    rutas_json = ARCHIVOS_CONFIG[:3]

    for ruta, configuracion in zip(
        rutas_json, configuracion_clientes, strict=True
    ):
        destino = ROOT_DIR / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(
            json.dumps(configuracion, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    lineas_toml: list[str] = []
    for nombre, configuracion in configuraciones_servidor.items():
        args = ", ".join(_toml_string(argumento) for argumento in configuracion["args"])
        lineas_toml.extend(
            [
                f"[mcp_servers.{nombre}]",
                f"command = {_toml_string(configuracion['command'])}",
                f"args = [{args}]",
                "startup_timeout_sec = 30",
                "",
            ]
        )

    ruta_toml = ROOT_DIR / ARCHIVOS_CONFIG[3]
    ruta_toml.parent.mkdir(parents=True, exist_ok=True)
    ruta_toml.write_text("\n".join(lineas_toml), encoding="utf-8")

    nombres = ", ".join(configuraciones_servidor) or "(ninguno)"
    print(f"✅ Configuración escrita para: {nombres}")
    print("Archivos:")
    for ruta in ARCHIVOS_CONFIG:
        print(f"- {ruta.as_posix()}")
    print(f"Python usado: {sys.executable}")


if __name__ == "__main__":
    main()
