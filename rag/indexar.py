import ast
import os
import re
import subprocess
import sys
import tokenize
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
COLECCION = "codigo"
MODELO_EMBEDDINGS = "nomic-embed-text"
DIRECTORIOS_IGNORADOS = {
    ".venv",
    ".git",
    "data",
    ".chroma",
    "logs",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
}


def _funcion_embeddings():
    from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

    return OllamaEmbeddingFunction(model_name=MODELO_EMBEDDINGS)


_ENCABEZADO = re.compile(r"^ {0,3}(#{1,3})(?:[ \t]+(.*)|[ \t]*)$")
_APERTURA_VALLA = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_CIERRE_VALLA = re.compile(r"^ {0,3}(`+|~+)[ \t]*$")
_CREATE_TABLE = re.compile(
    r"^[ \t]*CREATE\s+TABLE(?:\s+IF\s+NOT\s+EXISTS)?\s+"
    r"(?P<nombre>(?:\"[^\"]+\"|`[^`]+`|\[[^\]]+\]|[\w.]+))"
    r"[ \t]*\([\s\S]*?^[ \t]*\);",
    re.IGNORECASE | re.MULTILINE,
)


@dataclass(frozen=True)
class Fragmento:
    id: str
    texto: str
    metadatos: dict[str, str | int]


def _crear_fragmento(
    ruta: str,
    nombre: str,
    tipo: str,
    inicio: int,
    fin: int,
    contenido: str,
) -> Fragmento:
    return Fragmento(
        id=f"{ruta}:{inicio}",
        texto=f"# {ruta} · {nombre}\n{contenido}",
        metadatos={
            "ruta": ruta,
            "nombre": nombre,
            "tipo": tipo,
            "inicio": inicio,
            "fin": fin,
        },
    )


def _fragmentos_python(archivo: Path, ruta: str) -> list[Fragmento]:
    with tokenize.open(archivo) as fuente:
        contenido = fuente.read()

    lineas = contenido.splitlines()
    arbol = ast.parse(contenido, filename=ruta)
    definiciones = [
        nodo
        for nodo in arbol.body
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    ]

    if not definiciones:
        return [
            _crear_fragmento(
                ruta,
                archivo.stem,
                "python",
                1,
                max(1, len(lineas)),
                "\n".join(lineas),
            )
        ]

    fragmentos = []
    for nodo in definiciones:
        inicio = min(
            [nodo.lineno, *(decorador.lineno for decorador in nodo.decorator_list)]
        )
        fin = nodo.end_lineno
        if fin is None:
            raise ValueError(f"No se pudo determinar el final de {nodo.name} en {ruta}")
        fragmentos.append(
            _crear_fragmento(
                ruta,
                nodo.name,
                "python",
                inicio,
                fin,
                "\n".join(lineas[inicio - 1 : fin]),
            )
        )
    return fragmentos


def _nombre_encabezado(linea: str) -> str | None:
    coincidencia = _ENCABEZADO.match(linea)
    if coincidencia is None:
        return None
    nombre = coincidencia.group(2) or ""
    return re.sub(r"[ \t]+#+[ \t]*$", "", nombre).strip()


def _fragmentos_markdown(archivo: Path, ruta: str) -> list[Fragmento]:
    contenido = archivo.read_text(encoding="utf-8")
    lineas = contenido.splitlines()
    encabezados: list[tuple[int, str]] = []
    valla: tuple[str, int] | None = None

    for numero, linea in enumerate(lineas, start=1):
        if valla is not None:
            cierre = _CIERRE_VALLA.match(linea)
            if (
                cierre
                and cierre.group(1)[0] == valla[0]
                and len(cierre.group(1)) >= valla[1]
            ):
                valla = None
            continue

        apertura = _APERTURA_VALLA.match(linea)
        if apertura:
            marcador = apertura.group(1)
            valla = (marcador[0], len(marcador))
            continue

        nombre = _nombre_encabezado(linea)
        if nombre is not None:
            encabezados.append((numero, nombre))

    if not encabezados:
        return [
            _crear_fragmento(
                ruta,
                archivo.stem,
                "markdown",
                1,
                max(1, len(lineas)),
                "\n".join(lineas),
            )
        ]

    fragmentos = []
    primera_linea = encabezados[0][0]
    preambulo = "\n".join(lineas[: primera_linea - 1])
    if preambulo.strip():
        fragmentos.append(
            _crear_fragmento(
                ruta,
                "Introducción",
                "markdown",
                1,
                primera_linea - 1,
                preambulo,
            )
        )

    for indice, (inicio, nombre) in enumerate(encabezados):
        fin = (
            encabezados[indice + 1][0] - 1
            if indice + 1 < len(encabezados)
            else max(1, len(lineas))
        )
        fragmentos.append(
            _crear_fragmento(
                ruta,
                nombre or archivo.stem,
                "markdown",
                inicio,
                fin,
                "\n".join(lineas[inicio - 1 : fin]),
            )
        )
    return fragmentos


def _fragmentos_sql(archivo: Path, ruta: str) -> list[Fragmento]:
    contenido = archivo.read_text(encoding="utf-8")
    fragmentos = []
    for coincidencia in _CREATE_TABLE.finditer(contenido):
        inicio = contenido.count("\n", 0, coincidencia.start()) + 1
        fin = contenido.count("\n", 0, coincidencia.end()) + 1
        nombre = coincidencia.group("nombre").strip('"`[]')
        descripcion = f"Definición de columnas de la tabla SQL {nombre}."
        if nombre.casefold() == "ventas":
            descripcion += (
                " Esquema de pedidos: la tabla ventas registra cada pedido u "
                "orden de venta y define las columnas del pedido."
            )
        fragmentos.append(
            _crear_fragmento(
                ruta,
                nombre,
                "sql",
                inicio,
                fin,
                f"{descripcion}\n{coincidencia.group(0).strip()}",
            )
        )
    return fragmentos


def _iterar_archivos(raiz: Path) -> Iterator[Path]:
    for directorio, subdirectorios, archivos in os.walk(raiz):
        subdirectorios[:] = sorted(
            nombre
            for nombre in subdirectorios
            if nombre not in DIRECTORIOS_IGNORADOS
        )
        for nombre in sorted(archivos):
            archivo = Path(directorio) / nombre
            if archivo.suffix in {".py", ".md", ".sql"} and not archivo.is_symlink():
                yield archivo


def _iterar_fragmentos(raiz: Path) -> Iterator[Fragmento]:
    for archivo in _iterar_archivos(raiz):
        ruta = archivo.relative_to(raiz).as_posix()
        if archivo.suffix == ".py":
            yield from _fragmentos_python(archivo, ruta)
        elif archivo.suffix == ".md":
            yield from _fragmentos_markdown(archivo, ruta)
        else:
            yield from _fragmentos_sql(archivo, ruta)


def _rutas_actualizables(rutas: Sequence[str]) -> list[tuple[str, Path]]:
    actualizables = []
    for valor in rutas:
        ruta = Path(valor)
        if ruta.is_absolute() or ".." in ruta.parts:
            raise ValueError(f"Ruta de indexación fuera del repositorio: {valor}")
        ruta_relativa = ruta.as_posix()
        if ruta.suffix not in {".py", ".md", ".sql"}:
            continue
        if any(parte in DIRECTORIOS_IGNORADOS for parte in ruta.parts):
            continue
        archivo = RAIZ / ruta
        if archivo.is_symlink():
            continue
        actualizables.append((ruta_relativa, archivo))
    return sorted(set(actualizables), key=lambda entrada: entrada[0])


def actualizar_archivos(rutas: Sequence[str]) -> None:
    actualizables = _rutas_actualizables(rutas)
    if not actualizables:
        return

    import chromadb

    cliente = chromadb.PersistentClient(path=str(RAIZ / ".chroma"))
    if not any(
        getattr(coleccion, "name", coleccion) == COLECCION
        for coleccion in cliente.list_collections()
    ):
        indexar()
        return

    coleccion = cliente.get_collection(
        name=COLECCION,
        embedding_function=_funcion_embeddings(),
    )
    fragmentos: list[Fragmento] = []
    for ruta, archivo in actualizables:
        coleccion.delete(where={"ruta": ruta})
        if not archivo.is_file():
            continue
        if archivo.suffix == ".py":
            fragmentos.extend(_fragmentos_python(archivo, ruta))
        elif archivo.suffix == ".md":
            fragmentos.extend(_fragmentos_markdown(archivo, ruta))
        else:
            fragmentos.extend(_fragmentos_sql(archivo, ruta))

    if fragmentos:
        coleccion.add(
            ids=[fragmento.id for fragmento in fragmentos],
            documents=[fragmento.texto for fragmento in fragmentos],
            metadatas=[fragmento.metadatos for fragmento in fragmentos],
        )

    print(
        f"✅ {len(fragmentos)} fragmentos actualizados en .chroma/ "
        "(colección 'codigo')",
        file=sys.stderr,
    )


def actualizar_ultimo_commit() -> None:
    resultado = subprocess.run(
        [
            "git",
            "diff-tree",
            "--root",
            "--no-commit-id",
            "--name-only",
            "--no-renames",
            "-r",
            "HEAD",
            "--",
            "*.py",
            "*.md",
        ],
        cwd=RAIZ,
        check=True,
        capture_output=True,
        encoding="utf-8",
    )
    rutas = resultado.stdout.splitlines()
    if rutas:
        actualizar_archivos(rutas)


def indexar() -> None:
    import chromadb

    fragmentos = list(_iterar_fragmentos(RAIZ))
    cliente = chromadb.PersistentClient(path=str(RAIZ / ".chroma"))
    if any(
        getattr(coleccion, "name", coleccion) == COLECCION
        for coleccion in cliente.list_collections()
    ):
        cliente.delete_collection(COLECCION)
    funcion_embeddings = _funcion_embeddings()
    coleccion = cliente.create_collection(
        name=COLECCION,
        metadata={"hnsw:space": "cosine"},
        embedding_function=funcion_embeddings,
    )
    if fragmentos:
        coleccion.add(
            ids=[fragmento.id for fragmento in fragmentos],
            documents=[fragmento.texto for fragmento in fragmentos],
            metadatas=[fragmento.metadatos for fragmento in fragmentos],
        )

    print(
        f"✅ {len(fragmentos)} fragmentos indexados en .chroma/ "
        "(colección 'codigo')",
        file=sys.stderr,
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Indexa código y documentación en Chroma.")
    parser.add_argument(
        "--incremental-commit",
        action="store_true",
        help="Actualiza solo archivos .py y .md del último commit.",
    )
    argumentos = parser.parse_args()
    if argumentos.incremental_commit:
        actualizar_ultimo_commit()
    else:
        indexar()
