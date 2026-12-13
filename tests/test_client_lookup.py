import pytest

from ui.client_lookup import lookup_client_by_document


def test_lookup_client_rejects_empty_document_without_calling_api() -> None:
    llamadas: list[tuple[tuple, dict]] = []

    def request(*args, **kwargs):
        llamadas.append((args, kwargs))

    with pytest.raises(ValueError, match="Ingrese un número de documento"):
        lookup_client_by_document(
            request,
            api_url="http://127.0.0.1:8000",
            token="token",
            document_type="DNI",
            document_number="   ",
        )

    assert llamadas == []


def test_lookup_client_trims_document_number_before_request() -> None:
    llamadas: list[tuple[tuple, dict]] = []

    def request(*args, **kwargs):
        llamadas.append((args, kwargs))
        return {"id_cliente": 40}

    resultado = lookup_client_by_document(
        request,
        api_url="http://127.0.0.1:8000",
        token="token",
        document_type="DNI",
        document_number=" 20000001 ",
    )

    assert resultado == {"id_cliente": 40}
    assert llamadas == [
        (
            ("GET", "/clientes/por-documento"),
            {
                "api_url": "http://127.0.0.1:8000",
                "token": "token",
                "params": {
                    "tipo_documento": "DNI",
                    "nro_documento": "20000001",
                },
            },
        )
    ]
