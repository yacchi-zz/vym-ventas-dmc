import json
import sys
import tomllib
from pathlib import Path

from scripts import configurar_mcp


def test_main_writes_configs_for_existing_servers(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    server_path = tmp_path / "mcp_servers" / "fs_server.py"
    server_path.parent.mkdir()
    server_path.write_text("", encoding="utf-8")
    python_path = str(tmp_path / "venv" / "python.exe")
    monkeypatch.setattr(configurar_mcp, "ROOT_DIR", tmp_path)
    monkeypatch.setattr(sys, "executable", python_path)

    configurar_mcp.main()

    expected_server = {
        "command": python_path,
        "args": [str(server_path.resolve())],
    }
    for ruta in (
        tmp_path / ".mcp.json",
        tmp_path / ".agents" / "mcp_config.json",
    ):
        assert json.loads(ruta.read_text(encoding="utf-8")) == {
            "mcpServers": {"ventasTec-archivos": expected_server}
        }

    gemini = json.loads(
        (tmp_path / ".gemini" / "settings.json").read_text(encoding="utf-8")
    )
    assert gemini == {
        "context": {"fileName": ["AGENTS.md"]},
        "mcpServers": {"ventasTec-archivos": expected_server},
    }

    codex = tomllib.loads(
        (tmp_path / ".codex" / "config.toml").read_text(encoding="utf-8")
    )
    assert codex == {
        "mcp_servers": {
            "ventasTec-archivos": {
                **expected_server,
                "startup_timeout_sec": 30,
            }
        }
    }

    output = capsys.readouterr().out
    assert "✅ Configuración escrita para: ventasTec-archivos" in output
    assert "Python usado: " + python_path in output
    for ruta in configurar_mcp.ARCHIVOS_CONFIG:
        assert ruta.as_posix() in output
