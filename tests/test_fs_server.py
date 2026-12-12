import sys
from pathlib import Path

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from mcp_servers import fs_server


@pytest.fixture
def project_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "project"
    root.mkdir()
    monkeypatch.setattr(fs_server, "RAIZ", root)
    return root


def test_ruta_segura_rejects_paths_outside_project(
    project_root: Path,
) -> None:
    with pytest.raises(ToolError, match="Acceso denegado"):
        fs_server._ruta_segura(project_root / "..")


def test_ruta_segura_rejects_protected_parts(project_root: Path) -> None:
    assert fs_server._ruta_segura(project_root) == project_root
    with pytest.raises(ToolError, match="es una carpeta o archivo protegido"):
        fs_server._ruta_segura("data/ventas.db")


def test_ruta_segura_resolves_symlinks_outside_project(
    project_root: Path, tmp_path: Path
) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    link = project_root / "outside-link"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("El entorno no permite crear enlaces simbólicos")

    with pytest.raises(ToolError, match="está fuera del proyecto"):
        fs_server._ruta_segura("outside-link/file.txt")


def test_listar_archivos_sorts_and_hides_protected_entries(
    project_root: Path,
) -> None:
    (project_root / "zeta.txt").write_text("z", encoding="utf-8")
    (project_root / "alfa").mkdir()
    (project_root / "data").mkdir()
    (project_root / ".env").write_text("secret", encoding="utf-8")

    assert fs_server.listar_archivos() == ["alfa/", "zeta.txt"]


def test_leer_archivo_reads_utf8_and_enforces_size_limit(
    project_root: Path,
) -> None:
    archivo = project_root / "texto.txt"
    archivo.write_text("café", encoding="utf-8")
    assert fs_server.leer_archivo("texto.txt") == "café"

    archivo.write_bytes(b"a" * fs_server.MAX_BYTES)
    assert len(fs_server.leer_archivo("texto.txt")) == fs_server.MAX_BYTES

    archivo.write_bytes(b"a" * (fs_server.MAX_BYTES + 1))
    with pytest.raises(ToolError, match="supera el máximo"):
        fs_server.leer_archivo("texto.txt")


def test_leer_archivo_reports_missing_files(project_root: Path) -> None:
    with pytest.raises(ToolError, match="no existe o no es un archivo"):
        fs_server.leer_archivo(str(project_root / "inexistente.txt"))


@pytest.mark.parametrize(
    ("arguments", "expected_kwargs"),
    [
        ([], {}),
        (
            ["--http"],
            {
                "transport": "streamable-http",
                "host": "127.0.0.1",
                "port": 8765,
            },
        ),
    ],
)
def test_main_selects_transport(
    arguments: list[str], expected_kwargs: dict[str, object], monkeypatch
) -> None:
    calls: list[dict[str, object]] = []
    monkeypatch.setattr(sys, "argv", ["fs_server", *arguments])
    monkeypatch.setattr(
        fs_server.server,
        "run",
        lambda **kwargs: calls.append(kwargs),
    )

    fs_server.main()

    assert calls == [expected_kwargs]
