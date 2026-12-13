import sys
from pathlib import Path

import pytest

from rag import evaluar as evaluar_modulo


def test_posicion_devuelve_indice_basado_en_uno_o_none() -> None:
    assert evaluar_modulo.posicion(
        ["app/api.py", "tests/test_api.py"], "tests/test_api.py"
    ) == 2
    assert evaluar_modulo.posicion(["app/api.py"], "app/ventas_api.py") is None


def test_metricas_calcula_aciertos_y_reciprocal_rank() -> None:
    assert evaluar_modulo.metricas([1, 2, None], k=3) == {
        "casos": 3,
        "acierto@1": pytest.approx(1 / 3),
        "acierto@3": pytest.approx(2 / 3),
        "mrr": pytest.approx(0.5),
    }


def test_metricas_rechaza_lista_vacia() -> None:
    with pytest.raises(ValueError, match="lista de posiciones está vacía"):
        evaluar_modulo.metricas([])


def test_evaluar_inyecta_buscador_y_resume_total_e_idiomas() -> None:
    llamadas: list[tuple[str, int]] = []

    def buscador(pregunta: str, n: int) -> list[dict[str, str]]:
        llamadas.append((pregunta, n))
        if pregunta == "pregunta en español":
            return [{"ruta": "esperado.py"}, {"ruta": "otro.py"}]
        return [{"ruta": "otro.py"}, {"ruta": "esperado.py"}]

    casos = [
        ("pregunta en español", "es", "esperado.py"),
        ("question in English", "en", "esperado.py"),
    ]

    resultado = evaluar_modulo.evaluar(casos, k=3, buscador=buscador)

    assert llamadas == [("pregunta en español", 3), ("question in English", 3)]
    assert resultado["filas"] == [
        {
            "pregunta": "pregunta en español",
            "idioma": "es",
            "esperando": "esperado.py",
            "top": ["esperado.py", "otro.py"],
            "posicion": 1,
        },
        {
            "pregunta": "question in English",
            "idioma": "en",
            "esperando": "esperado.py",
            "top": ["otro.py", "esperado.py"],
            "posicion": 2,
        },
    ]
    assert resultado["resumen"]["total"]["acierto@1"] == pytest.approx(0.5)
    assert resultado["resumen"]["es"]["mrr"] == pytest.approx(1)
    assert resultado["resumen"]["en"]["mrr"] == pytest.approx(0.5)


def test_evaluar_importa_buscador_solo_cuando_no_se_inyecta(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    llamadas: list[tuple[str, int]] = []

    def buscador(pregunta: str, n: int) -> list[dict[str, str]]:
        llamadas.append((pregunta, n))
        return [{"ruta": esperado}]

    esperado = "app/api.py"
    monkeypatch.setattr("rag.buscar.buscar", buscador)

    resultado = evaluar_modulo.evaluar(
        [("pregunta", "es", esperado)],
        k=1,
    )

    assert llamadas == [("pregunta", 1)]
    assert resultado["resumen"]["total"]["acierto@1"] == 1


def test_main_imprime_tabla_resumen_y_falla_si_no_alcanza_minimo(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    resultado = {
        "filas": [
            {
                "pregunta": "question",
                "idioma": "en",
                "esperando": "expected.py",
                "top": [],
                "posicion": None,
            }
        ],
        "resumen": {
            "total": {
                "casos": 1,
                "acierto@1": 0.0,
                "acierto@3": 0.0,
                "mrr": 0.0,
            },
            "en": {
                "casos": 1,
                "acierto@1": 0.0,
                "acierto@3": 0.0,
                "mrr": 0.0,
            },
        },
    }
    monkeypatch.setattr(evaluar_modulo, "evaluar", lambda: resultado)
    monkeypatch.setattr(sys, "argv", ["evaluar.py", "--minimo", "0.5"])

    assert evaluar_modulo.main() == 1
    salida = capsys.readouterr().out
    assert "posición\tidioma\tesperando\tpregunta" in salida
    assert "-\ten\texpected.py\tquestion" in salida
    assert "total: casos=1, acierto@1=0.0%" in salida


def test_casos_tienen_3_preguntas_por_idioma_y_rutas_existentes() -> None:
    assert sum(idioma == "es" for _, idioma, _ in evaluar_modulo.CASOS) == 3
    assert sum(idioma == "en" for _, idioma, _ in evaluar_modulo.CASOS) == 3
    assert all(
        (Path(__file__).resolve().parents[1] / ruta).is_file()
        for _, _, ruta in evaluar_modulo.CASOS
    )
