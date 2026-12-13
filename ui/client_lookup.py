from collections.abc import Callable
from typing import Any


def lookup_client_by_document(
    request: Callable[..., Any],
    *,
    api_url: str,
    token: str,
    document_type: str,
    document_number: str,
) -> Any:
    document_number = document_number.strip()
    if not document_number:
        raise ValueError("Ingrese un número de documento.")

    return request(
        "GET",
        "/clientes/por-documento",
        api_url=api_url,
        token=token,
        params={
            "tipo_documento": document_type,
            "nro_documento": document_number,
        },
    )
