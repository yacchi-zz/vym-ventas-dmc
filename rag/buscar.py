import argparse
import re
from pathlib import Path
from typing import Literal

RAIZ = Path(__file__).resolve().parents[1]
COLECCION = "codigo"
ERROR_SIN_INDICE = "No hay índice. Ejecuta: poetry run python rag/indexar.py"
CAMPOS_METADATOS = ("ruta", "nombre", "tipo", "inicio", "fin")
MODELO_EMBEDDINGS = "nomic-embed-text"


def _funcion_embeddings():
    from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

    return OllamaEmbeddingFunction(model_name=MODELO_EMBEDDINGS)


def buscar(
    consulta: str,
    n: int = 3,
    tipo: Literal["python", "markdown", "sql"] | None = None,
) -> list[dict]:
    import chromadb

    cliente = chromadb.PersistentClient(path=str(RAIZ / ".chroma"))
    if not any(
        getattr(coleccion, "name", coleccion) == COLECCION
        for coleccion in cliente.list_collections()
    ):
        raise RuntimeError(ERROR_SIN_INDICE)

    coleccion = cliente.get_collection(
        name=COLECCION,
        embedding_function=_funcion_embeddings(),
    )
    argumentos = {
        "query_texts": [consulta],
        "n_results": n,
        "include": ["metadatas", "distances", "documents"],
    }
    if tipo is not None:
        argumentos["where"] = {"tipo": tipo}
    resultados = coleccion.query(
        **argumentos,
    )
    metadatos = resultados["metadatas"][0] or []
    distancias = resultados["distances"][0] or []
    documentos = resultados["documents"][0] or []

    return [
        {
            **{campo: metadata[campo] for campo in CAMPOS_METADATOS},
            "distancia": round(distancia, 3),
            "fragmento": documento,
        }
        for metadata, distancia, documento in zip(
            metadatos,
            distancias,
            documentos,
            strict=True,
        )
    ]


def buscar_hibrido(consulta: str) -> list[dict]:
    import chromadb

    cliente = chromadb.PersistentClient(path=str(RAIZ / ".chroma"))
    if not any(
        getattr(coleccion, "name", coleccion) == COLECCION
        for coleccion in cliente.list_collections()
    ):
        raise RuntimeError(ERROR_SIN_INDICE)

    coleccion = cliente.get_collection(
        name=COLECCION,
        embedding_function=_funcion_embeddings(),
    )
    semanticos = coleccion.query(
        query_texts=[consulta],
        n_results=3,
        include=["metadatas", "distances", "documents"],
    )
    ids_semanticos = semanticos["ids"][0] or []
    metadatos_semanticos = semanticos["metadatas"][0] or []
    distancias_semanticas = semanticos["distances"][0] or []
    documentos_semanticos = semanticos["documents"][0] or []
    resultados_semanticos = {
        identificador: {
            **{
                campo: metadata[campo]
                for campo in CAMPOS_METADATOS
            },
            "distancia": round(distancia, 3),
            "fragmento": documento,
        }
        for identificador, metadata, distancia, documento in zip(
            ids_semanticos,
            metadatos_semanticos,
            distancias_semanticas,
            documentos_semanticos,
            strict=True,
        )
    }

    resultados_exactos: dict[str, dict] = {}
    palabras = dict.fromkeys(
        palabra
        for palabra in re.findall(r"[^\W\d_]+", consulta, flags=re.UNICODE)
        if len(palabra) >= 4
    )
    for palabra in palabras:
        exactos = coleccion.get(
            where_document={"$contains": palabra},
            include=["metadatas", "documents"],
        )
        for identificador, metadata, documento in zip(
            exactos["ids"],
            exactos["metadatas"] or [],
            exactos["documents"] or [],
            strict=True,
        ):
            resultados_exactos[identificador] = {
                **{campo: metadata[campo] for campo in CAMPOS_METADATOS},
                "distancia": None,
                "fragmento": documento,
            }

    compartidos = [
        resultado
        for identificador, resultado in resultados_semanticos.items()
        if identificador in resultados_exactos
    ]
    solo_semanticos = [
        resultado
        for identificador, resultado in resultados_semanticos.items()
        if identificador not in resultados_exactos
    ]
    solo_exactos = [
        resultado
        for identificador, resultado in resultados_exactos.items()
        if identificador not in resultados_semanticos
    ]
    return compartidos + solo_semanticos + solo_exactos


def main() -> None:
    parser = argparse.ArgumentParser(description="Busca fragmentos indexados en Chroma.")
    parser.add_argument("consulta", nargs="+", help="Pregunta o texto de búsqueda")
    parser.add_argument(
        "--tipo",
        choices=("python", "markdown", "sql"),
        help="Limita la búsqueda a un tipo de archivo.",
    )
    argumentos = parser.parse_args()

    for resultado in buscar(
        " ".join(argumentos.consulta),
        tipo=argumentos.tipo,
    ):
        print(
            f"{resultado['distancia']:.3f}, "
            f"{resultado['ruta']}:{resultado['inicio']}-{resultado['fin']} "
            f"({resultado['nombre']})"
        )


if __name__ == "__main__":
    main()
