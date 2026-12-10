import sqlite3
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from scripts.crear_db import create_database


def _write_workbook(path: Path) -> None:
    workbook = Workbook()
    workbook.remove(workbook.active)
    sheets = {
        "Ubigeos": [
            ["COD_UBIGEO", "DEPARTAMENTO", "PROVINCIA", "DISTRITO"],
            [150103, "LIMA", "LIMA", "ATE"],
        ],
        "Empleados": [
            [
                "ID_EMPLEADO",
                "TIPO_DOCUMENTO",
                "NRO_DOCUMENTO",
                "NOMBRES",
                "APELLIDOS",
                "FECHA_NACIMIENTO",
                "SEXO",
                "DIRECCION",
                "COD_UBIGEO",
                "TELEFONO",
                "CELULAR",
                "EMAIL",
                "USUARIO",
                "CONTRASEÑA",
                "ESTADO",
            ],
            [
                50001,
                "DNI",
                "12345678",
                "Ana",
                "Prueba",
                20000222,
                "F",
                "Calle 1",
                150103,
                None,
                "912345678",
                "ana@example.com",
                "ana",
                "clave temporal",
                "A",
            ],
        ],
        "Roles": [
            ["ID_ROL", "NOMBRE", "DESCRIPCION"],
            [400, "ADMINISTRADOR", "Acceso total"],
        ],
        "Empleados_por_roles": [
            ["ID_EMPLEADO", "ID_ROL", "FECHA_INICIO", "FECHA_FIN", "ESTADO"],
            [50001, 400, "2026-01-01", None, "A"],
        ],
        "Categorias": [["ID_CATEGORIA", "DESCRIPCION"], [100, "PARTES"]],
        "Subcategorias": [["ID_SUBCATEGORIA", "DESCRIPCION"], [200, "RED"]],
        "Marcas": [["ID_MARCA", "DESCRIPCION"], [300, "MARCA"]],
        "Productos": [
            [
                "ID_PRODUCTO",
                "DESCRIPCION",
                "DESCRIPCION_CORTA",
                "MODELO",
                "ID_CATEGORIA",
                "ID_SUBCATEGORIA",
                "ID_MARCA",
                "UNIDAD",
                "MONEDA",
                "PRECIO",
                "STOCK",
                "ESTADO",
            ],
            [1000, "Adaptador", "Adaptador", "A1", 100, 200, 300, "PZA", "PEN", 59.937, 5, "A"],
        ],
        "Caracteristicas": [
            ["ID_PRODUCTO", "ITEM", "NOMBRE", "VALOR"],
            [1000, 1, "Conexión", "USB"],
        ],
        "Clientes": [
            [
                "ID_CLIENTE",
                "TIPO_DOCUMENTO",
                "NRO_DOCUMENTO",
                "NOMBRE_COMPLETO",
                "NOMBRES",
                "APELLIDOS",
                "DIRECCION",
                "COD_UBIGEO",
                "TELEFONO",
                "CELULAR",
                "EMAIL",
                "ESTADO",
            ],
            [
                60001,
                "DNI",
                "87654321",
                "Cliente Prueba",
                "Cliente",
                "Prueba",
                "Calle 2",
                150103,
                None,
                "987654321",
                "cliente@example.com",
                "A",
            ],
        ],
        "Documentos": [
            ["COD_DOCUMENTO", "DESCRIPCION", "SERIE", "NUMERO"],
            ["FA", "FACTURA", "F001", 1000],
        ],
    }

    for sheet_name, rows in sheets.items():
        worksheet = workbook.create_sheet(sheet_name)
        for row in rows:
            worksheet.append(row)
    workbook.save(path)


def test_imports_excel_records_and_hashes_employee_password(tmp_path: Path) -> None:
    excel_path = tmp_path / "VentasTec.xlsx"
    database_path = tmp_path / "ventas.db"
    _write_workbook(excel_path)

    counts = create_database(excel_path, database_path)

    assert counts["ubigeos"] == 1
    assert counts["productos"] == 1
    with sqlite3.connect(database_path) as connection:
        employee = connection.execute(
            "SELECT fecha_nacimiento, contrasena_hash FROM empleados WHERE id_empleado = ?",
            (50001,),
        ).fetchone()
        assert employee[0] == "2000-02-22"
        assert employee[1] != "clave temporal"
        assert employee[1].startswith("pbkdf2_sha256$")
        assert connection.execute(
            "SELECT tipo_cliente FROM clientes WHERE id_cliente = ?", (60001,)
        ).fetchone()[0] == "N"
        assert connection.execute(
            "SELECT id_categoria FROM subcategorias WHERE id_subcategoria = ?", (200,)
        ).fetchone()[0] == 100
        price, storage_type = connection.execute(
            "SELECT precio, typeof(precio) FROM productos WHERE id_producto = ?",
            (1000,),
        ).fetchone()
        assert price == pytest.approx(59.937)
        assert storage_type == "real"
        monetary_columns = {
            "productos": ("precio",),
            "ventas": (
                "importe_bruto",
                "descuento",
                "total",
                "importe_pagado",
                "saldo_pendiente",
            ),
            "detalle_venta": ("precio_unitario",),
            "pagos_venta": ("importe",),
            "comprobantes": ("descuento", "subtotal", "igv", "total"),
            "detalle_comprobante": ("precio_unitario", "subtotal"),
        }
        for table, expected_columns in monetary_columns.items():
            columns = {
                row[1]: row[2] for row in connection.execute(f"PRAGMA table_info({table})")
            }
            assert all(columns[name] == "REAL" for name in expected_columns)
            assert not any(name.endswith("_centimos") for name in columns)
        assert connection.execute(
            "SELECT serie, numero FROM tipos_comprobante WHERE codigo = ?", ("FA",)
        ).fetchone() == ("F001", 1000)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_refuses_to_overwrite_existing_database(tmp_path: Path) -> None:
    excel_path = tmp_path / "VentasTec.xlsx"
    database_path = tmp_path / "ventas.db"
    _write_workbook(excel_path)
    database_path.write_bytes(b"existing database")

    with pytest.raises(FileExistsError, match="ya existe"):
        create_database(excel_path, database_path)

    assert database_path.read_bytes() == b"existing database"


def test_overwrites_existing_database_when_requested(tmp_path: Path) -> None:
    excel_path = tmp_path / "VentasTec.xlsx"
    database_path = tmp_path / "ventas.db"
    _write_workbook(excel_path)
    database_path.write_bytes(b"old database")

    counts = create_database(excel_path, database_path, overwrite=True)

    assert counts["productos"] == 1
    with sqlite3.connect(database_path) as connection:
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_failed_overwrite_preserves_existing_database(tmp_path: Path) -> None:
    excel_path = tmp_path / "VentasTec.xlsx"
    database_path = tmp_path / "ventas.db"
    _write_workbook(excel_path)
    workbook = load_workbook(excel_path)
    workbook["Productos"]["K2"] = -1
    workbook.save(excel_path)
    workbook.close()
    database_path.write_bytes(b"existing database")

    with pytest.raises(sqlite3.IntegrityError):
        create_database(excel_path, database_path, overwrite=True)

    assert database_path.read_bytes() == b"existing database"


def test_rejects_characteristics_for_missing_products(tmp_path: Path) -> None:
    excel_path = tmp_path / "VentasTec.xlsx"
    database_path = tmp_path / "ventas.db"
    _write_workbook(excel_path)
    workbook = load_workbook(excel_path)
    workbook["Caracteristicas"].append([9999, 1, "Conexión", "USB"])
    workbook.save(excel_path)
    workbook.close()

    with pytest.raises(ValueError, match="productos inexistentes: 9999"):
        create_database(excel_path, database_path)

    assert not database_path.exists()


def test_keeps_first_duplicate_characteristic_and_warns(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    excel_path = tmp_path / "VentasTec.xlsx"
    database_path = tmp_path / "ventas.db"
    _write_workbook(excel_path)
    workbook = load_workbook(excel_path)
    workbook["Caracteristicas"].append([1000, 1, "Conexión", "Ethernet"])
    workbook.save(excel_path)
    workbook.close()

    counts = create_database(excel_path, database_path)

    assert counts["caracteristicas"] == 1
    with sqlite3.connect(database_path) as connection:
        assert connection.execute(
            "SELECT valor FROM caracteristicas WHERE id_producto = ? AND item = ?",
            (1000, 1),
        ).fetchone()[0] == "USB"
    assert "se omitieron 1 filas" in capsys.readouterr().err
