import hashlib
from datetime import date

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, _enable_foreign_keys, get_db
from app.main import app
from app.modelos import (
    Caracteristica,
    Categoria,
    Cliente,
    Empleado,
    EmpleadoRol,
    Marca,
    Producto,
    Rol,
    Subcategoria,
    TipoComprobante,
    Ubigeo,
)


def _test_password_hash(password: str) -> str:
    salt = b"api-test-salt"
    iterations = 2
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations
    )
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


@pytest.fixture
def api_client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VENTASTEC_SECRET_KEY", "local-test-secret-key-at-least-32-bytes")
    engine = create_engine(
        URL.create("sqlite", database=":memory:"),
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    event.listen(engine, "connect", _enable_foreign_keys)
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, expire_on_commit=False)

    with testing_session() as session:
        session.add_all(
            [
                Ubigeo(
                    cod_ubigeo="150103",
                    departamento="LIMA",
                    provincia="LIMA",
                    distrito="ATE",
                ),
                Rol(id_rol=1, nombre="ADMINISTRADOR"),
                Rol(id_rol=2, nombre="VENDEDOR"),
                Empleado(
                    id_empleado=1,
                    tipo_documento="DNI",
                    nro_documento="10000001",
                    nombres="Ana",
                    apellidos="Admin",
                    usuario="admin",
                    contrasena_hash=_test_password_hash("admin-pass"),
                    estado="A",
                ),
                Empleado(
                    id_empleado=2,
                    tipo_documento="DNI",
                    nro_documento="10000002",
                    nombres="Beto",
                    apellidos="Vendedor",
                    usuario="seller",
                    contrasena_hash=_test_password_hash("seller-pass"),
                    estado="A",
                ),
                Empleado(
                    id_empleado=3,
                    tipo_documento="DNI",
                    nro_documento="10000003",
                    nombres="Carla",
                    apellidos="Nueva",
                    usuario="new-employee",
                    contrasena_hash=_test_password_hash("new-pass"),
                    estado="A",
                ),
                Categoria(id_categoria=10, descripcion="CÓMPUTO"),
                Marca(id_marca=30, nombre="MARCA"),
            ]
        )
        session.flush()
        session.add_all(
            [
                Subcategoria(
                    id_subcategoria=20,
                    id_categoria=10,
                    descripcion="ACCESORIOS",
                ),
                Cliente(
                    id_cliente=40,
                    tipo_documento="DNI",
                    nro_documento="20000001",
                    nombre_completo="Cliente Inicial",
                    tipo_cliente="N",
                    direccion="Calle 1",
                    cod_ubigeo="150103",
                    estado="A",
                ),
                Cliente(
                    id_cliente=41,
                    tipo_documento="RUC",
                    nro_documento="20123456789",
                    nombre_completo="Empresa de Prueba S.A.C.",
                    tipo_cliente="J",
                    direccion="Calle 3",
                    cod_ubigeo="150103",
                    estado="A",
                ),
                TipoComprobante(
                    codigo="BO",
                    descripcion="Boleta",
                    serie="B001",
                    numero=100,
                ),
                TipoComprobante(
                    codigo="FA",
                    descripcion="Factura",
                    serie="F001",
                    numero=500,
                ),
            ]
        )
        session.flush()
        session.add_all(
            [
                Producto(
                    id_producto=50,
                    descripcion="Teclado de prueba",
                    descripcion_corta="Teclado",
                    modelo="K1",
                    id_subcategoria=20,
                    id_marca=30,
                    unidad="UND",
                    moneda="PEN",
                    precio=59.95,
                    stock=0,
                    estado="A",
                ),
                Producto(
                    id_producto=51,
                    descripcion="Mouse de prueba",
                    descripcion_corta="Mouse",
                    modelo="M1",
                    id_subcategoria=20,
                    id_marca=30,
                    unidad="UND",
                    moneda="PEN",
                    precio=10.125,
                    stock=10,
                    estado="A",
                ),
                Producto(
                    id_producto=52,
                    descripcion="Equipo de prueba",
                    descripcion_corta="Equipo",
                    modelo="E1",
                    id_subcategoria=20,
                    id_marca=30,
                    unidad="UND",
                    moneda="PEN",
                    precio=555,
                    stock=5,
                    estado="A",
                ),
                Producto(
                    id_producto=53,
                    descripcion="Equipo en dólares",
                    descripcion_corta="Equipo USD",
                    modelo="E2",
                    id_subcategoria=20,
                    id_marca=30,
                    unidad="UND",
                    moneda="USD",
                    precio=10,
                    stock=5,
                    estado="A",
                ),
                EmpleadoRol(
                    id_empleado=1,
                    id_rol=1,
                    fecha_inicio="2020-01-01",
                    estado="A",
                ),
                EmpleadoRol(
                    id_empleado=2,
                    id_rol=2,
                    fecha_inicio="2020-01-01",
                    estado="A",
                ),
            ]
        )
        session.flush()
        session.add(
            Caracteristica(
                id_producto=50,
                item=1,
                nombre="Conexión",
                valor="USB",
            )
        )
        session.commit()

    def override_get_db():
        with testing_session() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def _authorization(api_client: TestClient, username: str = "seller") -> dict[str, str]:
    credentials = {
        "admin": ("admin", "admin-pass"),
        "seller": ("seller", "seller-pass"),
    }
    user, password = credentials[username]
    response = api_client.post(
        "/autenticacion/iniciar-sesion",
        data={"username": user, "password": password},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_login_issues_bearer_token_for_employee_with_active_role(
    api_client: TestClient,
) -> None:
    response = api_client.post(
        "/autenticacion/iniciar-sesion",
        data={"username": "seller", "password": "seller-pass"},
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["roles"] == ["VENDEDOR"]
    assert (
        api_client.post(
            "/autenticacion/iniciar-sesion",
            data={"username": "seller", "password": "wrong"},
        ).status_code
        == 401
    )


def test_employee_search_is_admin_only(api_client: TestClient) -> None:
    admin_headers = _authorization(api_client, "admin")
    response = api_client.get("/empleados?nombre=Beto", headers=admin_headers)

    assert response.status_code == 200
    assert [employee["id_empleado"] for employee in response.json()] == [2]
    assert api_client.get(
        "/empleados", headers=_authorization(api_client)
    ).status_code == 403


def test_admin_can_assign_seller_role(api_client: TestClient) -> None:
    response = api_client.post(
        "/empleados/3/roles",
        json={"id_rol": 2, "fecha_inicio": date.today().isoformat()},
        headers=_authorization(api_client, "admin"),
    )

    assert response.status_code == 201
    assert response.json()["id_empleado"] == 3
    assert response.json()["estado"] == "A"


def test_admin_can_finish_seller_role_and_token_role_is_rechecked(
    api_client: TestClient,
) -> None:
    seller_headers = _authorization(api_client)
    response = api_client.patch(
        "/empleados/2/roles/2/2020-01-01",
        json={"fecha_fin": date.today().isoformat()},
        headers=_authorization(api_client, "admin"),
    )

    assert response.status_code == 200
    assert response.json()["estado"] == "I"
    assert api_client.get("/productos", headers=seller_headers).status_code == 401


def test_ubigeo_search_returns_matching_locations(api_client: TestClient) -> None:
    response = api_client.get(
        "/ubigeos?departamento=lima&provincia=lima",
        headers=_authorization(api_client),
    )

    assert response.status_code == 200
    assert response.json()[0]["cod_ubigeo"] == "150103"


def test_client_lookup_by_document(api_client: TestClient) -> None:
    response = api_client.get(
        "/clientes/por-documento?tipo_documento=DNI&nro_documento=20000001",
        headers=_authorization(api_client),
    )

    assert response.status_code == 200
    assert response.json()["nombre_completo"] == "Cliente Inicial"


def test_seller_can_register_natural_client(api_client: TestClient) -> None:
    response = api_client.post(
        "/clientes",
        json={
            "tipo_documento": "DNI",
            "nro_documento": "20000002",
            "nombre_completo": "Cliente Nuevo",
            "tipo_cliente": "N",
            "direccion": "Calle 2",
            "cod_ubigeo": "150103",
        },
        headers=_authorization(api_client),
    )

    assert response.status_code == 201
    assert response.json()["estado"] == "A"


def test_client_update_preserves_document_identity(api_client: TestClient) -> None:
    response = api_client.patch(
        "/clientes/40",
        json={"nombre_completo": "Nombre Actualizado", "telefono": "123456"},
        headers=_authorization(api_client),
    )

    assert response.status_code == 200
    assert response.json()["nombre_completo"] == "Nombre Actualizado"
    assert response.json()["nro_documento"] == "20000001"


def test_product_search_includes_zero_stock_products(api_client: TestClient) -> None:
    response = api_client.get(
        "/productos?descripcion=teclado&stock_min=0",
        headers=_authorization(api_client),
    )

    assert response.status_code == 200
    assert response.json()[0]["stock"] == 0


@pytest.mark.parametrize(
    ("producto_id", "cantidad", "disponible", "stock"),
    [
        (51, 10, True, 10),
        (51, 11, False, 10),
        (50, 1, False, 0),
    ],
)
def test_product_availability_reports_stock_and_requested_quantity(
    api_client: TestClient,
    producto_id: int,
    cantidad: int,
    disponible: bool,
    stock: int,
) -> None:
    response = api_client.get(
        f"/productos/{producto_id}/disponible",
        params={"cantidad": cantidad},
        headers=_authorization(api_client),
    )

    assert response.status_code == 200
    assert response.json() == {"disponible": disponible, "stock": stock}


def test_product_availability_rejects_missing_product_and_invalid_quantity(
    api_client: TestClient,
) -> None:
    headers = _authorization(api_client)
    missing_product = api_client.get(
        "/productos/999/disponible",
        params={"cantidad": 1},
        headers=headers,
    )
    invalid_quantity = api_client.get(
        "/productos/51/disponible",
        params={"cantidad": 0},
        headers=headers,
    )

    assert missing_product.status_code == 404
    assert invalid_quantity.status_code == 422


def test_product_detail_includes_characteristics_and_final_price(
    api_client: TestClient,
) -> None:
    response = api_client.get("/productos/50", headers=_authorization(api_client))

    assert response.status_code == 200
    assert response.json()["precio_final"] == pytest.approx(59.95)
    assert response.json()["precio_incluye_igv"] is True
    assert response.json()["caracteristicas"][0]["valor"] == "USB"


def test_protected_endpoint_rejects_missing_token(api_client: TestClient) -> None:
    assert api_client.get("/productos").status_code == 401


def test_openapi_exposes_spanish_routes_and_schema_names(api_client: TestClient) -> None:
    openapi = app.openapi()
    paths = openapi["paths"]
    expected_paths = {
        "/autenticacion/iniciar-sesion",
        "/empleados",
        "/clientes/por-documento",
        "/productos",
        "/ventas",
        "/ventas/{id_venta}/pagos",
        "/ventas/{id_venta}/anulacion",
        "/comprobantes/{id_comprobante}/impresion",
        "/reportes/asignaciones-vendedor",
        "/reportes/clientes/{id_cliente}/compras",
    }

    assert expected_paths <= paths.keys()
    assert not any(
        path.startswith(
            ("/auth", "/employees", "/clients", "/products", "/sales", "/receipts", "/reports")
        )
        for path in paths
    )
    schemas = openapi["components"]["schemas"]
    assert "CrearVenta" in schemas
    assert "RespuestaComprobante" in schemas


def _confirm_sale(
    api_client: TestClient,
    payload: dict[str, object],
) -> Response:
    return api_client.post(
        "/ventas",
        json=payload,
        headers=_authorization(api_client),
    )


def test_sale_creation_uses_catalog_price_rounding_and_records_pending_balance(
    api_client: TestClient,
) -> None:
    response = _confirm_sale(
        api_client,
        {
            "id_cliente": 40,
            "modalidad": "TE",
            "tipo_comprobante": "BO",
            "descuento": "0.25",
            "items": [{"id_producto": 51, "cantidad": 2}],
            "pago_inicial": "5.00",
            "medio_pago": "TR",
        },
    )

    assert response.status_code == 201
    sale = response.json()
    assert sale["importe_bruto"] == 20.25
    assert sale["descuento"] == 0.25
    assert sale["total"] == 20.0
    assert sale["importe_pagado"] == 5.0
    assert sale["saldo_pendiente"] == 15.0
    assert sale["estado"] == "PE"
    assert sale["items"][0]["precio_unitario"] == 10.125
    assert sale["items"][0]["importe"] == 20.25
    assert api_client.get(
        "/productos/51", headers=_authorization(api_client)
    ).json()["stock"] == 8

    headers = _authorization(api_client)
    assert api_client.get("/ventas", headers=headers).json()[0]["id_venta"] == sale[
        "id_venta"
    ]
    detail = api_client.get(f"/ventas/{sale['id_venta']}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["items"][0]["importe"] == 20.25


def test_invalid_sale_rolls_back_stock_and_rejects_mixed_currency(
    api_client: TestClient,
) -> None:
    headers = _authorization(api_client)
    out_of_stock = api_client.post(
        "/ventas",
        json={
            "id_cliente": 40,
            "items": [{"id_producto": 51, "cantidad": 11}],
        },
        headers=headers,
    )
    assert out_of_stock.status_code == 409
    assert api_client.get("/productos/51", headers=headers).json()["stock"] == 10
    assert api_client.get("/ventas", headers=headers).json() == []

    mixed_currency = api_client.post(
        "/ventas",
        json={
            "id_cliente": 40,
            "items": [
                {"id_producto": 51, "cantidad": 1},
                {"id_producto": 53, "cantidad": 1},
            ],
        },
        headers=headers,
    )
    assert mixed_currency.status_code == 422
    assert api_client.get("/productos/51", headers=headers).json()["stock"] == 10
    assert api_client.get("/productos/53", headers=headers).json()["stock"] == 5


def test_final_payment_issues_invoice_once_and_keeps_payment_history(
    api_client: TestClient,
) -> None:
    sale_response = _confirm_sale(
        api_client,
        {
            "id_cliente": 41,
            "modalidad": "PR",
            "tipo_comprobante": "FA",
            "descuento": "20.00",
            "items": [{"id_producto": 52, "cantidad": 2}],
        },
    )
    assert sale_response.status_code == 201
    sale = sale_response.json()
    assert sale["estado"] == "PE"
    assert sale["total"] == 1090.0

    headers = _authorization(api_client)
    payment = api_client.post(
        f"/ventas/{sale['id_venta']}/pagos",
        json={"importe": "1090.00", "medio_pago": "EF"},
        headers=headers,
    )
    assert payment.status_code == 201
    assert payment.json()["estado_venta"] == "PA"
    assert api_client.post(
        f"/ventas/{sale['id_venta']}/pagos",
        json={"importe": "1.00", "medio_pago": "EF"},
        headers=headers,
    ).status_code == 409

    payment_history = api_client.get(
        f"/ventas/{sale['id_venta']}/pagos",
        headers=headers,
    )
    assert payment_history.status_code == 200
    assert len(payment_history.json()) == 1

    receipts = api_client.get(
        "/comprobantes?tipo_comprobante=FA",
        headers=headers,
    )
    assert receipts.status_code == 200
    receipt = receipts.json()[0]
    assert receipt["serie"] == "F001"
    assert receipt["numero"] == 501
    assert receipt["subtotal"] == 923.73
    assert receipt["igv"] == 166.27
    assert receipt["total"] == 1090.0
    assert receipt["nombre_completo"] == "Empresa de Prueba S.A.C."
    assert receipt["nro_documento"] == "20123456789"
    assert api_client.get(
        f"/comprobantes/{receipt['id_comprobante']}",
        headers=headers,
    ).status_code == 200


def test_cancellation_restores_stock_once_and_preserves_audited_state(
    api_client: TestClient,
) -> None:
    sale = _confirm_sale(
        api_client,
        {
            "id_cliente": 40,
            "items": [{"id_producto": 51, "cantidad": 3}],
        },
    ).json()
    headers = _authorization(api_client)
    assert api_client.get("/productos/51", headers=headers).json()["stock"] == 7

    response = api_client.post(
        f"/ventas/{sale['id_venta']}/anulacion",
        json={"motivo": "Cliente desistió"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["estado"] == "AN"
    assert response.json()["saldo_pendiente"] == 0
    assert response.json()["id_empleado_estado"] == 2
    assert response.json()["motivo_anulacion"] == "Cliente desistió"
    assert api_client.get("/productos/51", headers=headers).json()["stock"] == 10
    assert api_client.post(
        f"/ventas/{sale['id_venta']}/anulacion",
        json={"motivo": "Segundo intento"},
        headers=headers,
    ).status_code == 409
    assert api_client.get("/productos/51", headers=headers).json()["stock"] == 10


def test_receipt_print_is_read_only_and_returns_html(api_client: TestClient) -> None:
    _confirm_sale(
        api_client,
        {
            "id_cliente": 40,
            "tipo_comprobante": "BO",
            "items": [{"id_producto": 51, "cantidad": 1}],
            "pago_inicial": "10.13",
            "medio_pago": "EF",
        },
    )
    headers = _authorization(api_client)
    receipt = api_client.get("/comprobantes", headers=headers).json()[0]
    printed = api_client.get(
        f"/comprobantes/{receipt['id_comprobante']}/impresion",
        headers=headers,
    )

    assert printed.status_code == 200
    assert printed.headers["content-type"].startswith("text/html")
    assert "Boleta B001-101" in printed.text
    assert receipt["subtotal"] is None
    assert receipt["igv"] is None


def test_administrator_can_query_remaining_reports(api_client: TestClient) -> None:
    sale = _confirm_sale(
        api_client,
        {
            "id_cliente": 40,
            "tipo_comprobante": "BO",
            "items": [{"id_producto": 51, "cantidad": 1}],
            "pago_inicial": "10.13",
            "medio_pago": "TR",
        },
    ).json()
    headers = _authorization(api_client, "admin")

    assignments = api_client.get(
        "/reportes/asignaciones-vendedor?vigencia=vigentes",
        headers=headers,
    )
    assert assignments.status_code == 200
    assert assignments.json()[0]["id_empleado"] == 2

    sales = api_client.get(
        "/reportes/ventas?modalidad=PR&estado=PA",
        headers=headers,
    )
    assert sales.status_code == 200
    assert sales.json()[0]["id_venta"] == sale["id_venta"]

    payment_history = api_client.get(
        f"/reportes/ventas/{sale['id_venta']}/pagos",
        headers=headers,
    )
    assert payment_history.status_code == 200
    assert payment_history.json()[0]["importe"] == 10.13

    payments = api_client.get(
        "/reportes/pagos?medio_pago=TR&estado_venta=vigente",
        headers=headers,
    )
    assert payments.status_code == 200
    assert payments.json()[0]["estado_venta"] == "PA"

    product_report = api_client.get(
        "/reportes/productos?reporte=mas_vendidos",
        headers=headers,
    )
    assert product_report.status_code == 200
    assert product_report.json()[0]["id"] == 51

    receipt_report = api_client.get("/reportes/comprobantes", headers=headers)
    assert receipt_report.status_code == 200
    assert receipt_report.json()[0]["id_venta"] == sale["id_venta"]

    purchases = api_client.get(
        "/reportes/clientes/40/compras",
        headers=headers,
    )
    assert purchases.status_code == 200
    assert purchases.json()[0]["id_venta"] == sale["id_venta"]
