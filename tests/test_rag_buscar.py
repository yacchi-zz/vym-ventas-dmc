import sys
from pathlib import Path
from typing import Any

import pytest

import rag.buscar as buscar_modulo

_funcion_embeddings_real = buscar_modulo._funcion_embeddings

@pytest.fixture
def embedding_function_falsa(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(buscar_modulo, "_funcion_embeddings", object)


class ColeccionFalsa:
    def __init__(self) -> None:
        self.argumentos: dict[str, Any] | None = None

    def query(self, **argumentos: Any) -> dict[str, list]:
        self.argumentos = argumentos
        return {
            "metadatas": [
                [
                    {
                        "ruta": "src/ventas.py",
                        "nombre": "crear_venta",
                        "tipo": "python",
                        "inicio": 10,
                        "fin": 18,
                    },
                    {
                        "ruta": "docs/guia.md",
                        "nombre": "Ventas",
                        "tipo": "markdown",
                        "inicio": 2,
                        "fin": 6,
                    },
                ]
            ],
            "distances": [[0.123456, 0.7896]],
            "documents": [["fragmento python", "fragmento markdown"]],
        }


class ClienteFalso:
    def __init__(self, colecciones: list[str]) -> None:
        self.colecciones = colecciones
        self.coleccion = ColeccionFalsa()

    def list_collections(self) -> list[str]:
        return self.colecciones

    def get_collection(self, *, name: str, embedding_function: Any) -> ColeccionFalsa:
        assert name == "codigo"
        return self.coleccion


def test_buscar_devuelve_metadatos_distancia_redondeada_y_fragmento(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cliente = ClienteFalso(["codigo"])
    chromadb = pytest.importorskip("chromadb")
    monkeypatch.setattr(buscar_modulo, "RAIZ", tmp_path)
    monkeypatch.setattr(chromadb, "PersistentClient", lambda *, path: cliente)

    resultados = buscar_modulo.buscar("cómo registrar una venta", n=2)

    assert resultados == [
        {
            "ruta": "src/ventas.py",
            "nombre": "crear_venta",
            "tipo": "python",
            "inicio": 10,
            "fin": 18,
            "distancia": 0.123,
            "fragmento": "fragmento python",
        },
        {
            "ruta": "docs/guia.md",
            "nombre": "Ventas",
            "tipo": "markdown",
            "inicio": 2,
            "fin": 6,
            "distancia": 0.79,
            "fragmento": "fragmento markdown",
        },
    ]
    assert cliente.coleccion.argumentos == {
        "query_texts": ["cómo registrar una venta"],
        "n_results": 2,
        "include": ["metadatas", "distances", "documents"],
    }


def test_funcion_embeddings_usa_ollama_con_modelo_nomic(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from chromadb.utils import embedding_functions

    llamadas: list[dict[str, str]] = []
    funcion_falsa = object()

    def crear_embedding_function(**argumentos: str) -> object:
        llamadas.append(argumentos)
        return funcion_falsa

    monkeypatch.setattr(
        embedding_functions,
        "OllamaEmbeddingFunction",
        crear_embedding_function,
    )

    assert _funcion_embeddings_real() is funcion_falsa
    assert llamadas == [{"model_name": "nomic-embed-text"}]


def test_buscar_filtra_por_tipo_de_fragmento(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cliente = ClienteFalso(["codigo"])
    chromadb = pytest.importorskip("chromadb")
    monkeypatch.setattr(buscar_modulo, "RAIZ", tmp_path)
    monkeypatch.setattr(chromadb, "PersistentClient", lambda *, path: cliente)

    buscar_modulo.buscar("validación de stock", tipo="python")

    assert cliente.coleccion.argumentos is not None
    assert cliente.coleccion.argumentos["where"] == {"tipo": "python"}


def test_buscar_filtra_fragmentos_sql(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cliente = ClienteFalso(["codigo"])
    chromadb = pytest.importorskip("chromadb")
    monkeypatch.setattr(buscar_modulo, "RAIZ", tmp_path)
    monkeypatch.setattr(chromadb, "PersistentClient", lambda *, path: cliente)

    buscar_modulo.buscar("columnas de una venta", tipo="sql")

    assert cliente.coleccion.argumentos is not None
    assert cliente.coleccion.argumentos["where"] == {"tipo": "sql"}


def test_buscar_hibrido_prioriza_compartidos_luego_semanticos_y_exactos(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class ColeccionHibrida:
        def __init__(self) -> None:
            self.consultas_exactas: list[dict[str, dict[str, str]]] = []

        def query(self, **_argumentos: Any) -> dict[str, list]:
            return {
                "ids": [["compartido-a", "solo-semantico", "compartido-b"]],
                "metadatas": [
                    [
                        {
                            "ruta": "a.py",
                            "nombre": "a",
                            "tipo": "python",
                            "inicio": 1,
                            "fin": 2,
                        },
                        {
                            "ruta": "b.py",
                            "nombre": "b",
                            "tipo": "python",
                            "inicio": 3,
                            "fin": 4,
                        },
                        {
                            "ruta": "c.py",
                            "nombre": "c",
                            "tipo": "python",
                            "inicio": 5,
                            "fin": 6,
                        },
                    ]
                ],
                "distances": [[0.1, 0.2, 0.3]],
                "documents": [["doc a", "doc b", "doc c"]],
            }

        def get(
            self,
            *,
            where_document: dict[str, str],
            include: list[str],
        ) -> dict[str, list]:
            self.consultas_exactas.append(where_document)
            palabra = where_document["$contains"]
            if palabra == "ventas":
                return {
                    "ids": ["compartido-b", "solo-exacto"],
                    "metadatas": [
                        {
                            "ruta": "c.py",
                            "nombre": "c",
                            "tipo": "python",
                            "inicio": 5,
                            "fin": 6,
                        },
                        {
                            "ruta": "d.py",
                            "nombre": "d",
                            "tipo": "python",
                            "inicio": 7,
                            "fin": 8,
                        },
                    ],
                    "documents": ["doc c", "doc d"],
                }
            return {
                "ids": ["compartido-a"],
                "metadatas": [
                    {
                        "ruta": "a.py",
                        "nombre": "a",
                        "tipo": "python",
                        "inicio": 1,
                        "fin": 2,
                    }
                ],
                "documents": ["doc a"],
            }

    class ClienteHibrido:
        def __init__(self) -> None:
            self.coleccion = ColeccionHibrida()

        def list_collections(self) -> list[str]:
            return ["codigo"]

        def get_collection(
            self, *, name: str, embedding_function: Any
        ) -> ColeccionHibrida:
            assert name == "codigo"
            return self.coleccion

    cliente = ClienteHibrido()
    chromadb = pytest.importorskip("chromadb")
    monkeypatch.setattr(buscar_modulo, "RAIZ", tmp_path)
    monkeypatch.setattr(chromadb, "PersistentClient", lambda *, path: cliente)

    resultados = buscar_modulo.buscar_hibrido("de ventas con stock")

    assert [resultado["ruta"] for resultado in resultados] == [
        "a.py",
        "c.py",
        "b.py",
        "d.py",
    ]
    assert [resultado["distancia"] for resultado in resultados] == [
        0.1,
        0.3,
        0.2,
        None,
    ]
    assert cliente.coleccion.consultas_exactas == [
        {"$contains": "ventas"},
        {"$contains": "stock"},
    ]


def test_buscar_hibrido_omite_palabras_menores_de_cuatro_letras(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class ColeccionSinPalabras:
        def __init__(self) -> None:
            self.get_llamado = False

        def query(self, **_argumentos: Any) -> dict[str, list]:
            return {
                "ids": [[]],
                "metadatas": [[]],
                "distances": [[]],
                "documents": [[]],
            }

        def get(self, **_argumentos: Any) -> dict[str, list]:
            self.get_llamado = True
            return {"ids": [], "metadatas": [], "documents": []}

    class ClienteSinPalabras:
        def __init__(self) -> None:
            self.coleccion = ColeccionSinPalabras()

        def list_collections(self) -> list[str]:
            return ["codigo"]

        def get_collection(
            self, *, name: str, embedding_function: Any
        ) -> ColeccionSinPalabras:
            return self.coleccion

    cliente = ClienteSinPalabras()
    chromadb = pytest.importorskip("chromadb")
    monkeypatch.setattr(buscar_modulo, "RAIZ", tmp_path)
    monkeypatch.setattr(chromadb, "PersistentClient", lambda *, path: cliente)

    assert buscar_modulo.buscar_hibrido("de una y API") == []
    assert not cliente.coleccion.get_llamado


def test_buscar_sin_coleccion_lanza_error_con_instruccion(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cliente = ClienteFalso([])
    chromadb = pytest.importorskip("chromadb")
    monkeypatch.setattr(buscar_modulo, "RAIZ", tmp_path)
    monkeypatch.setattr(chromadb, "PersistentClient", lambda *, path: cliente)

    with pytest.raises(
        RuntimeError,
        match=r"^No hay índice\. Ejecuta: poetry run python rag/indexar\.py$",
    ):
        buscar_modulo.buscar("ventas")


def test_script_imprime_una_linea_por_resultado(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    llamadas: list[tuple[str, str | None]] = []

    def buscador(consulta: str, tipo: str | None = None) -> list[dict]:
        llamadas.append((consulta, tipo))
        return [
            {
                "distancia": 0.125,
                "ruta": "src/ventas.py",
                "inicio": 10,
                "fin": 18,
                "nombre": "crear_venta",
            }
        ]

    monkeypatch.setattr(
        buscar_modulo,
        "buscar",
        buscador,
    )
    monkeypatch.setattr(
        sys,
        "argv",
        ["buscar.py", "--tipo", "sql", "cómo", "crear", "ventas"],
    )

    buscar_modulo.main()

    assert llamadas == [("cómo crear ventas", "sql")]
    assert capsys.readouterr().out == "0.125, src/ventas.py:10-18 (crear_venta)\n"
