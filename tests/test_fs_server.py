import asyncio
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


@pytest.mark.parametrize(
    "ruta",
    ["../x", "docs/../../x", ".env", ".git/config", "data/ventasTec.db"],
)
def test_ruta_segura_rejects_requested_relative_paths(
    project_root: Path, ruta: str
) -> None:
    with pytest.raises(ToolError, match="Acceso denegado"):
        fs_server._ruta_segura(ruta)


def test_ruta_segura_rejects_absolute_path_outside_project(
    project_root: Path,
) -> None:
    outside = project_root.parent / "outside.txt"

    with pytest.raises(ToolError, match="está fuera del proyecto"):
        fs_server._ruta_segura(outside)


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


def test_contar_lineas_counts_lines_and_rejects_protected_paths(
    project_root: Path,
) -> None:
    (project_root / "lineas.txt").write_text("uno\ndos\nfinal", encoding="utf-8")
    assert fs_server.contar_lineas("lineas.txt") == 3

    (project_root / "vacio.txt").write_text("", encoding="utf-8")
    assert fs_server.contar_lineas("vacio.txt") == 0

    with pytest.raises(ToolError, match="es una carpeta o archivo protegido"):
        fs_server.contar_lineas("data/ventas.db")


def test_buscar_texto_matches_py_and_md_but_skips_blocked_dirs(
    project_root: Path,
) -> None:
    (project_root / "app.py").write_text("needle en Python\n", encoding="utf-8")
    (project_root / "README.md").write_text("NEEDLE en Markdown\n", encoding="utf-8")
    (project_root / "ignore.txt").write_text("needle ignorado\n", encoding="utf-8")
    (project_root / "data").mkdir()
    (project_root / "data" / "secreto.md").write_text(
        "needle protegido\n", encoding="utf-8"
    )
    (project_root / ".git").mkdir()
    (project_root / ".git" / "oculto.py").write_text(
        "needle protegido\n", encoding="utf-8"
    )

    resultados = fs_server.buscar_texto("Needle")

    assert set(resultados) == {
        "app.py:1: needle en Python",
        "README.md:1: NEEDLE en Markdown",
    }


def test_buscar_texto_limits_results_to_30(project_root: Path) -> None:
    for indice in range(35):
        archivo = project_root / f"archivo_{indice:02}.py"
        archivo.write_text(f"coincidencia {indice}\n", encoding="utf-8")

    resultados = fs_server.buscar_texto("coincidencia")

    assert len(resultados) == 30
    assert all(":1: coincidencia " in resultado for resultado in resultados)


def test_buscar_texto_rejects_empty_pattern() -> None:
    with pytest.raises(ToolError, match="no puede estar vacío"):
        fs_server.buscar_texto("  ")


def test_adr_lista_resource_returns_sorted_markdown_names(
    project_root: Path,
) -> None:
    adr_dir = project_root / "docs" / "adr"
    adr_dir.mkdir(parents=True)
    (adr_dir / "0002-second.md").write_text("", encoding="utf-8")
    (adr_dir / "0001-first.md").write_text("", encoding="utf-8")
    (adr_dir / "not-an-adr.txt").write_text("", encoding="utf-8")

    resources = asyncio.run(fs_server.server.list_resources())
    contents = asyncio.run(fs_server.server.read_resource("adr://lista"))

    assert any(str(resource.uri) == "adr://lista" for resource in resources)
    assert [content.content for content in contents] == [
        "0001-first.md\n0002-second.md"
    ]


@pytest.mark.parametrize("nombre", ["../x", "a/b", "a\\b", ".env", "UPPER", ""])
def test_guardar_nota_rejects_invalid_names(
    nombre: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    root = tmp_path / "project"
    root.mkdir()
    monkeypatch.setattr(fs_server, "RAIZ", root)

    with pytest.raises(ToolError, match="El nombre debe"):
        fs_server.guardar_nota(nombre, "texto")

    assert not (root / "docs" / "notas").exists()


def test_guardar_nota_creates_file_without_overwriting(
    project_root: Path,
) -> None:
    assert fs_server.guardar_nota("mi-nota-1", "contenido") == (
        "Nota guardada en docs/notas/mi-nota-1.md"
    )
    nota = project_root / "docs" / "notas" / "mi-nota-1.md"
    assert nota.read_text(encoding="utf-8") == "contenido"

    with pytest.raises(ToolError, match="ya existe"):
        fs_server.guardar_nota("mi-nota-1", "otro contenido")

    assert nota.read_text(encoding="utf-8") == "contenido"


def test_guardar_nota_allows_5000_characters_and_rejects_more(
    project_root: Path,
) -> None:
    assert fs_server.guardar_nota("limite", "x" * 5_000).endswith("limite.md")

    with pytest.raises(ToolError, match="5 000 caracteres"):
        fs_server.guardar_nota("demasiado-larga", "x" * 5_001)

    assert not (project_root / "docs" / "notas" / "demasiado-larga.md").exists()


def test_tool_annotations_mark_readers_and_note_writer() -> None:
    tools = {tool.name: tool for tool in fs_server.server._tool_manager.list_tools()}

    for name in ("listar_archivos", "leer_archivo", "contar_lineas", "buscar_texto"):
        assert tools[name].annotations.read_only_hint is True

    note_annotations = tools["guardar_nota"].annotations
    assert note_annotations.read_only_hint is False
    assert note_annotations.destructive_hint is False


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
