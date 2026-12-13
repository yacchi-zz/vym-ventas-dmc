from pathlib import Path

import pytest

from rag import indexar


def test_fragmentos_python_incluyen_decoradores_y_definiciones_de_primer_nivel(
    tmp_path: Path,
) -> None:
    archivo = tmp_path / "modulo.py"
    archivo.write_text(
        "import os\n"
        "@decorador(\n"
        "    argumento=True,\n"
        ")\n"
        "class Ejemplo:\n"
        "    def interno(self):\n"
        "        pass\n"
        "\n"
        "async def ejecutar():\n"
        "    pass\n",
        encoding="utf-8",
    )

    fragmentos = indexar._fragmentos_python(archivo, "modulo.py")

    assert [fragmento.id for fragmento in fragmentos] == [
        "modulo.py:2",
        "modulo.py:9",
    ]
    assert [fragmento.metadatos["nombre"] for fragmento in fragmentos] == [
        "Ejemplo",
        "ejecutar",
    ]
    assert fragmentos[0].metadatos == {
        "ruta": "modulo.py",
        "nombre": "Ejemplo",
        "tipo": "python",
        "inicio": 2,
        "fin": 7,
    }
    assert fragmentos[0].texto.startswith("# modulo.py · Ejemplo\n@decorador(")
    assert "def interno" in fragmentos[0].texto


def test_fragmentos_python_indexa_completo_si_no_hay_definiciones(
    tmp_path: Path,
) -> None:
    archivo = tmp_path / "constantes.py"
    archivo.write_text("VALOR = 1\n", encoding="utf-8")

    fragmentos = indexar._fragmentos_python(archivo, "constantes.py")

    assert len(fragmentos) == 1
    assert fragmentos[0].id == "constantes.py:1"
    assert fragmentos[0].metadatos["fin"] == 1
    assert fragmentos[0].texto == "# constantes.py · constantes\nVALOR = 1"


def test_fragmentos_markdown_separan_encabezados_y_ignoran_bloques_de_codigo(
    tmp_path: Path,
) -> None:
    archivo = tmp_path / "guia.md"
    archivo.write_text(
        "Texto introductorio\n"
        "\n"
        "# Inicio\n"
        "Contenido\n"
        "```markdown\n"
        "## No es una sección\n"
        "```\n"
        "## Final\n"
        "Fin\n",
        encoding="utf-8",
    )

    fragmentos = indexar._fragmentos_markdown(archivo, "docs/guia.md")

    assert [fragmento.id for fragmento in fragmentos] == [
        "docs/guia.md:1",
        "docs/guia.md:3",
        "docs/guia.md:8",
    ]
    assert [fragmento.metadatos["nombre"] for fragmento in fragmentos] == [
        "Introducción",
        "Inicio",
        "Final",
    ]
    assert fragmentos[0].metadatos["fin"] == 2
    assert fragmentos[1].metadatos["fin"] == 7
    assert fragmentos[2].metadatos["fin"] == 9
    assert all(fragmento.metadatos["tipo"] == "markdown" for fragmento in fragmentos)


def test_fragmentos_sql_separan_create_table_y_registran_rango_y_nombre(
    tmp_path: Path,
) -> None:
    archivo = tmp_path / "schema.sql"
    archivo.write_text(
        "-- Tablas del sistema\n"
        "CREATE TABLE IF NOT EXISTS ventas (\n"
        "    id_venta INTEGER PRIMARY KEY,\n"
        "    importe REAL NOT NULL\n"
        ");\n"
        "\n"
        "CREATE TABLE detalle_venta (\n"
        "    id_venta INTEGER NOT NULL,\n"
        "    cantidad INTEGER NOT NULL\n"
        ");\n",
        encoding="utf-8",
    )

    fragmentos = indexar._fragmentos_sql(archivo, "db/schema.sql")

    assert [fragmento.id for fragmento in fragmentos] == [
        "db/schema.sql:2",
        "db/schema.sql:7",
    ]
    assert [fragmento.metadatos for fragmento in fragmentos] == [
        {
            "ruta": "db/schema.sql",
            "nombre": "ventas",
            "tipo": "sql",
            "inicio": 2,
            "fin": 5,
        },
        {
            "ruta": "db/schema.sql",
            "nombre": "detalle_venta",
            "tipo": "sql",
            "inicio": 7,
            "fin": 10,
        },
    ]
    assert "importe REAL NOT NULL" in fragmentos[0].texto
    assert "Esquema de pedidos" in fragmentos[0].texto
    assert "columnas del pedido" in fragmentos[0].texto
    assert "cantidad INTEGER NOT NULL" in fragmentos[1].texto


def test_indexar_recrea_coleccion_coseno_y_omite_directorios_ignorados(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text(
        "def inicio():\n    return True\n", encoding="utf-8"
    )
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guia.md").write_text(
        "# Guía\nContenido\n", encoding="utf-8"
    )
    (tmp_path / "db").mkdir()
    (tmp_path / "db" / "schema.sql").write_text(
        "CREATE TABLE productos (\n    stock INTEGER\n);\n",
        encoding="utf-8",
    )
    for ignorado in (
        ".venv",
        ".git",
        "data",
        ".chroma",
        "logs",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
    ):
        carpeta = tmp_path / ignorado
        carpeta.mkdir()
        (carpeta / "oculto.py").write_text(
            "def secreto():\n    pass\n", encoding="utf-8"
        )

    class ColeccionFalsa:
        def __init__(self) -> None:
            self.argumentos: dict[str, list] | None = None

        def add(self, **argumentos: list) -> None:
            self.argumentos = argumentos

    class ClienteFalso:
        def __init__(self) -> None:
            self.eliminada: str | None = None
            self.nombre_creado: str | None = None
            self.metadatos: dict[str, str] | None = None
            self.funcion_embeddings: object | None = None
            self.coleccion = ColeccionFalsa()

        def list_collections(self) -> list[str]:
            return ["codigo"]

        def delete_collection(self, nombre: str) -> None:
            self.eliminada = nombre

        def create_collection(
            self,
            *,
            name: str,
            metadata: dict[str, str],
            embedding_function: object,
        ) -> ColeccionFalsa:
            self.nombre_creado = name
            self.metadatos = metadata
            self.funcion_embeddings = embedding_function
            return self.coleccion

    cliente = ClienteFalso()
    funcion_embeddings = object()
    monkeypatch.setattr(indexar, "RAIZ", tmp_path)
    monkeypatch.setattr(indexar, "_funcion_embeddings", lambda: funcion_embeddings)
    chromadb = pytest.importorskip("chromadb")
    monkeypatch.setattr(chromadb, "PersistentClient", lambda *, path: cliente)
    indexar.indexar()

    assert cliente.eliminada == "codigo"
    assert cliente.nombre_creado == "codigo"
    assert cliente.metadatos == {"hnsw:space": "cosine"}
    assert cliente.funcion_embeddings is funcion_embeddings
    assert cliente.coleccion.argumentos is not None
    assert cliente.coleccion.argumentos["ids"] == [
        "db/schema.sql:1",
        "docs/guia.md:1",
        "src/app.py:1",
    ]
    assert all(
        "oculto.py" not in documento
        for documento in cliente.coleccion.argumentos["documents"]
    )
    assert capsys.readouterr().err == (
        "✅ 3 fragmentos indexados en .chroma/ (colección 'codigo')\n"
    )


def test_actualizar_archivos_reemplaza_solo_rutas_cambiadas(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "actualizado.py").write_text(
        "def nuevo():\n    return True\n", encoding="utf-8"
    )

    class ColeccionFalsa:
        def __init__(self) -> None:
            self.rutas_eliminadas: list[dict[str, dict[str, str]]] = []
            self.argumentos_agregados: dict[str, list] | None = None

        def delete(self, *, where: dict[str, str]) -> None:
            self.rutas_eliminadas.append(where)

        def add(self, **argumentos: list) -> None:
            self.argumentos_agregados = argumentos

    class ClienteFalso:
        def __init__(self) -> None:
            self.coleccion = ColeccionFalsa()
            self.embedding_function: object | None = None

        def list_collections(self) -> list[str]:
            return ["codigo"]

        def get_collection(
            self, *, name: str, embedding_function: object
        ) -> ColeccionFalsa:
            assert name == "codigo"
            self.embedding_function = embedding_function
            return self.coleccion

    cliente = ClienteFalso()
    funcion_embeddings = object()
    monkeypatch.setattr(indexar, "RAIZ", tmp_path)
    monkeypatch.setattr(indexar, "_funcion_embeddings", lambda: funcion_embeddings)
    chromadb = pytest.importorskip("chromadb")
    monkeypatch.setattr(chromadb, "PersistentClient", lambda *, path: cliente)

    indexar.actualizar_archivos(
        ["src/actualizado.py", "docs/eliminado.md", ".venv/ignorado.py", "notas.txt"]
    )

    assert cliente.embedding_function is funcion_embeddings
    assert cliente.coleccion.rutas_eliminadas == [
        {"ruta": "docs/eliminado.md"},
        {"ruta": "src/actualizado.py"},
    ]
    assert cliente.coleccion.argumentos_agregados is not None
    assert cliente.coleccion.argumentos_agregados["ids"] == ["src/actualizado.py:1"]
    assert "docs/eliminado.md" not in cliente.coleccion.argumentos_agregados["ids"]
    assert capsys.readouterr().err == (
        "✅ 1 fragmentos actualizados en .chroma/ (colección 'codigo')\n"
    )


def test_actualizar_archivos_reconstruye_indice_si_no_existe(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class ClienteFalso:
        def list_collections(self) -> list[str]:
            return []

    indexaciones: list[bool] = []
    monkeypatch.setattr(indexar, "RAIZ", tmp_path)
    monkeypatch.setattr(
        indexar,
        "indexar",
        lambda: indexaciones.append(True),
    )
    chromadb = pytest.importorskip("chromadb")
    monkeypatch.setattr(chromadb, "PersistentClient", lambda *, path: ClienteFalso())

    indexar.actualizar_archivos(["src/cambiado.py"])

    assert indexaciones == [True]


def test_actualizar_archivos_rechaza_rutas_fuera_de_la_raiz(
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError, match="fuera del repositorio"):
        indexar._rutas_actualizables(["../otro/proyecto.py"])
