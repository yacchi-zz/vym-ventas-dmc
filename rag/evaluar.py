import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

K = 3
CASOS: list[tuple[str, str, str]] = [
    (
        "¿Dónde se valida que el stock alcance antes de descontarlo al confirmar una venta?",
        "es",
        "app/ventas_api.py",
    ),
    (
        "¿Dónde se procesa el inicio de sesión del vendedor?",
        "es",
        "app/api.py",
    ),
    (
        "¿Dónde se prueba la disponibilidad según la cantidad solicitada?",
        "es",
        "tests/test_api.py",
    ),
    (
        "How are paths outside the project root rejected?",
        "en",
        "mcp_servers/fs_server.py",
    ),
    (
        "How are Python source files split into top-level functions and classes for indexing?",
        "en",
        "rag/indexar.py",
    ),
    (
        "How is the availability endpoint tested when the requested quantity exceeds stock?",
        "en",
        "tests/test_api.py",
    ),
]

Buscador = Callable[[str, int], list[dict]]


def posicion(rutas: Sequence[str], esperado: str) -> int | None:
    """Devuelve la posición, empezando en 1, de la ruta esperada."""
    try:
        return rutas.index(esperado) + 1
    except ValueError:
        return None


def metricas(posiciones: Sequence[int | None], k: int = K) -> dict[str, int | float]:
    """Calcula acierto@1, acierto@k y MRR para una colección de posiciones."""
    if not posiciones:
        raise ValueError("No se pueden calcular métricas: la lista de posiciones está vacía.")
    if k < 1:
        raise ValueError("k debe ser un entero mayor o igual que 1.")

    cantidad = len(posiciones)
    return {
        "casos": cantidad,
        "acierto@1": sum(posicion == 1 for posicion in posiciones) / cantidad,
        f"acierto@{k}": sum(
            posicion is not None and posicion <= k for posicion in posiciones
        )
        / cantidad,
        "mrr": sum(
            1 / posicion if posicion is not None else 0 for posicion in posiciones
        )
        / cantidad,
    }


def evaluar(
    casos: Sequence[tuple[str, str, str]] = CASOS,
    k: int = K,
    buscador: Buscador | None = None,
) -> dict[str, object]:
    """Evalúa la recuperación de archivos esperados y resume métricas por idioma."""
    if buscador is None:
        from rag.buscar import buscar

        buscador = buscar

    filas: list[dict[str, object]] = []
    posiciones_total: list[int | None] = []
    posiciones_idioma: dict[str, list[int | None]] = {}

    for pregunta, idioma, esperado in casos:
        resultados = buscador(pregunta, k)
        rutas = [resultado["ruta"] for resultado in resultados]
        posicion_esperada = posicion(rutas, esperado)
        filas.append(
            {
                "pregunta": pregunta,
                "idioma": idioma,
                "esperando": esperado,
                "top": rutas,
                "posicion": posicion_esperada,
            }
        )
        posiciones_total.append(posicion_esperada)
        posiciones_idioma.setdefault(idioma, []).append(posicion_esperada)

    resumen: dict[str, dict[str, int | float]] = {
        "total": metricas(posiciones_total, k)
    }
    resumen.update(
        {
            idioma: metricas(posiciones, k)
            for idioma, posiciones in sorted(posiciones_idioma.items())
        }
    )
    return {"filas": filas, "resumen": resumen}


def _imprimir_metricas(nombre: str, datos: dict[str, int | float], k: int) -> None:
    print(
        f"{nombre}: casos={datos['casos']}, "
        f"acierto@1={datos['acierto@1']:.1%}, "
        f"acierto@{k}={datos[f'acierto@{k}']:.1%}, "
        f"mrr={datos['mrr']:.3f}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evalúa la búsqueda semántica del repo.")
    parser.add_argument(
        "--minimo",
        type=float,
        help="Código de salida 1 si acierto@1 total queda bajo este umbral.",
    )
    argumentos = parser.parse_args(argv)
    if argumentos.minimo is not None and not 0 <= argumentos.minimo <= 1:
        parser.error("--minimo debe estar entre 0 y 1.")

    resultado = evaluar()
    print("posición\tidioma\tesperando\tpregunta")
    for fila in resultado["filas"]:
        posicion_esperada = fila["posicion"]
        print(
            f"{posicion_esperada if posicion_esperada is not None else '-'}\t"
            f"{fila['idioma']}\t{fila['esperando']}\t{fila['pregunta']}"
        )

    resumen = resultado["resumen"]
    _imprimir_metricas("total", resumen["total"], K)
    for idioma in sorted(clave for clave in resumen if clave != "total"):
        _imprimir_metricas(idioma, resumen[idioma], K)

    if (
        argumentos.minimo is not None
        and resumen["total"]["acierto@1"] < argumentos.minimo
    ):
        return 1
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.exit(main())
