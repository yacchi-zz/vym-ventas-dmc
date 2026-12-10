"""Crea la base SQLite e importa los catálogos disponibles en VentasTec.xlsx.

Uso:
    poetry run python scripts/crear_db.py ruta/al/VentasTec.xlsx
    poetry run python scripts/crear_db.py ruta/al/VentasTec.xlsx --database ruta/db.sqlite
    poetry run python scripts/crear_db.py ruta/al/VentasTec.xlsx --overwrite
"""

from __future__ import annotations

import argparse
import math
import os
import sqlite3
import sys
import tempfile
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from app.passwords import hash_password

ROOT_DIR = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT_DIR / "db" / "schema.sql"
DEFAULT_DATABASE_PATH = ROOT_DIR / "data" / "ventasTec.db"
REQUIRED_SHEETS = (
    "Ubigeos",
    "Empleados",
    "Roles",
    "Empleados_por_roles",
    "Categorias",
    "Subcategorias",
    "Marcas",
    "Productos",
    "Caracteristicas",
    "Clientes",
    "Documentos",
)
def _cell_text(value: Any, field: str, *, required: bool = False) -> str | None:
    if value is None:
        if required:
            raise ValueError(f"El campo {field} es obligatorio.")
        return None

    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = str(value).strip()
    if not text:
        if required:
            raise ValueError(f"El campo {field} es obligatorio.")
        return None
    return text


def _integer(value: Any, field: str, *, required: bool = True) -> int | None:
    text = _cell_text(value, field, required=required)
    if text is None:
        return None
    try:
        number = Decimal(text)
    except InvalidOperation as error:
        raise ValueError(f"{field} debe ser un número entero; se recibió {text!r}.") from error
    if number != number.to_integral_value():
        raise ValueError(f"{field} debe ser un número entero; se recibió {text!r}.")
    return int(number)


def _money(value: Any, field: str) -> float:
    text = _cell_text(value, field, required=True)
    try:
        amount = Decimal(text)
    except InvalidOperation as error:
        raise ValueError(f"{field} debe ser un importe válido; se recibió {text!r}.") from error
    result = float(amount)
    if not math.isfinite(result):
        raise ValueError(f"{field} debe ser un importe finito; se recibió {text!r}.")
    return result


def _date_iso(value: Any, field: str, *, required: bool = False) -> str | None:
    if value is None or value == "":
        if required:
            raise ValueError(f"El campo {field} es obligatorio.")
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()

    text = str(value).strip()
    try:
        if len(text) == 8 and text.isdigit():
            return datetime.strptime(text, "%Y%m%d").date().isoformat()
        return date.fromisoformat(text).isoformat()
    except ValueError as error:
        raise ValueError(f"{field} debe ser una fecha ISO o YYYYMMDD; se recibió {text!r}.") from error


def _ubigeo_code(value: Any) -> str | None:
    code = _cell_text(value, "COD_UBIGEO")
    if code is None:
        return None
    if code.isdigit():
        code = code.zfill(6)
    if len(code) != 6:
        raise ValueError(f"COD_UBIGEO debe tener seis caracteres; se recibió {code!r}.")
    return code


def _sheet_rows(workbook: Any, sheet_name: str) -> list[dict[str, Any]]:
    if sheet_name not in workbook.sheetnames:
        raise ValueError(f"Falta la hoja requerida {sheet_name!r} en el Excel.")

    worksheet = workbook[sheet_name]
    rows = worksheet.iter_rows(values_only=True)
    headers = next(rows, None)
    if headers is None:
        return []

    normalized_headers = [
        str(header).strip().upper() if header is not None else ""
        for header in headers
    ]
    if not any(normalized_headers):
        return []

    result = []
    for row in rows:
        if not any(value is not None and str(value).strip() for value in row):
            continue
        result.append(
            {
                header: value
                for header, value in zip(normalized_headers, row)
                if header
            }
        )
    return result


def _value(row: dict[str, Any], name: str, *, required: bool = False) -> Any:
    value = row.get(name.upper())
    if required and _cell_text(value, name) is None:
        raise ValueError(f"El campo {name} es obligatorio.")
    return value


def _records_by_sheet(excel_path: Path) -> dict[str, list[dict[str, Any]]]:
    if not excel_path.is_file():
        raise FileNotFoundError(f"No se encontró el archivo Excel: {excel_path}")

    workbook = load_workbook(excel_path, read_only=True, data_only=True)
    try:
        return {
            sheet_name: _sheet_rows(workbook, sheet_name)
            for sheet_name in REQUIRED_SHEETS
        }
    finally:
        workbook.close()


def _insert_ubigeos(
    connection: sqlite3.Connection, rows: list[dict[str, Any]]
) -> None:
    seen: dict[str, tuple[str | None, str | None, str | None]] = {}
    conflicts = []
    for row in rows:
        code = _ubigeo_code(_value(row, "COD_UBIGEO", required=True))
        record = (
            _cell_text(_value(row, "DEPARTAMENTO"), "DEPARTAMENTO"),
            _cell_text(_value(row, "PROVINCIA"), "PROVINCIA"),
            _cell_text(_value(row, "DISTRITO"), "DISTRITO"),
        )
        if code in seen:
            if seen[code] != record:
                conflicts.append(code)
            continue
        seen[code] = record
        connection.execute(
            """
            INSERT INTO ubigeos (cod_ubigeo, departamento, provincia, distrito)
            VALUES (?, ?, ?, ?)
            """,
            (code, *record),
        )
    if conflicts:
        unique_codes = ", ".join(sorted(set(conflicts)))
        print(
            "Aviso: códigos UBIGEO repetidos con datos distintos; "
            f"se conservaron sus primeros registros: {unique_codes}.",
            file=sys.stderr,
        )


def _insert_empleados(
    connection: sqlite3.Connection, rows: list[dict[str, Any]]
) -> None:
    for row in rows:
        password = _cell_text(_value(row, "CONTRASEÑA", required=True), "CONTRASEÑA")
        connection.execute(
            """
            INSERT INTO empleados (
                id_empleado, tipo_documento, nro_documento, nombres, apellidos,
                fecha_nacimiento, sexo, direccion, cod_ubigeo, telefono, celular,
                email, usuario, contrasena_hash, estado
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                _integer(_value(row, "ID_EMPLEADO", required=True), "ID_EMPLEADO"),
                _cell_text(_value(row, "TIPO_DOCUMENTO", required=True), "TIPO_DOCUMENTO"),
                _cell_text(_value(row, "NRO_DOCUMENTO", required=True), "NRO_DOCUMENTO"),
                _cell_text(_value(row, "NOMBRES", required=True), "NOMBRES"),
                _cell_text(_value(row, "APELLIDOS", required=True), "APELLIDOS"),
                _date_iso(_value(row, "FECHA_NACIMIENTO"), "FECHA_NACIMIENTO"),
                _cell_text(_value(row, "SEXO"), "SEXO"),
                _cell_text(_value(row, "DIRECCION"), "DIRECCION"),
                _ubigeo_code(_value(row, "COD_UBIGEO")),
                _cell_text(_value(row, "TELEFONO"), "TELEFONO"),
                _cell_text(_value(row, "CELULAR"), "CELULAR"),
                _cell_text(_value(row, "EMAIL"), "EMAIL"),
                _cell_text(_value(row, "USUARIO", required=True), "USUARIO"),
                hash_password(password),
                _cell_text(_value(row, "ESTADO", required=True), "ESTADO"),
            ),
        )


def _insert_clientes(
    connection: sqlite3.Connection, rows: list[dict[str, Any]]
) -> None:
    for row in rows:
        document_type = _cell_text(
            _value(row, "TIPO_DOCUMENTO", required=True), "TIPO_DOCUMENTO"
        )
        client_type = "J" if document_type == "RUC" else "N"
        connection.execute(
            """
            INSERT INTO clientes (
                id_cliente, tipo_documento, nro_documento, nombre_completo,
                tipo_cliente, direccion, cod_ubigeo, telefono, celular, email, estado
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                _integer(_value(row, "ID_CLIENTE", required=True), "ID_CLIENTE"),
                document_type,
                _cell_text(_value(row, "NRO_DOCUMENTO", required=True), "NRO_DOCUMENTO"),
                _cell_text(
                    _value(row, "NOMBRE_COMPLETO", required=True), "NOMBRE_COMPLETO"
                ),
                client_type,
                _cell_text(_value(row, "DIRECCION"), "DIRECCION"),
                _ubigeo_code(_value(row, "COD_UBIGEO")),
                _cell_text(_value(row, "TELEFONO"), "TELEFONO"),
                _cell_text(_value(row, "CELULAR"), "CELULAR"),
                _cell_text(_value(row, "EMAIL"), "EMAIL"),
                _cell_text(_value(row, "ESTADO", required=True), "ESTADO"),
            ),
        )


def _insert_subcategorias(
    connection: sqlite3.Connection,
    rows: list[dict[str, Any]],
    product_rows: list[dict[str, Any]],
) -> None:
    category_by_subcategory: dict[int, int] = {}
    for row in product_rows:
        category_id = _integer(
            _value(row, "ID_CATEGORIA", required=True), "ID_CATEGORIA"
        )
        subcategory_id = _integer(
            _value(row, "ID_SUBCATEGORIA", required=True), "ID_SUBCATEGORIA"
        )
        existing_category = category_by_subcategory.setdefault(
            subcategory_id, category_id
        )
        if existing_category != category_id:
            raise ValueError(
                f"La subcategoría {subcategory_id} aparece en más de una categoría."
            )

    for row in rows:
        subcategory_id = _integer(
            _value(row, "ID_SUBCATEGORIA", required=True), "ID_SUBCATEGORIA"
        )
        if subcategory_id not in category_by_subcategory:
            raise ValueError(
                f"No se puede inferir la categoría de la subcategoría "
                f"{subcategory_id}: no está asociada a ningún producto."
            )
        connection.execute(
            """
            INSERT INTO subcategorias (id_subcategoria, id_categoria, descripcion)
            VALUES (?, ?, ?)
            """,
            (
                subcategory_id,
                category_by_subcategory[subcategory_id],
                _cell_text(
                    _value(row, "DESCRIPCION", required=True), "DESCRIPCION"
                ),
            ),
        )


def _insert_productos(
    connection: sqlite3.Connection, rows: list[dict[str, Any]]
) -> None:
    for row in rows:
        connection.execute(
            """
            INSERT INTO productos (
                id_producto, descripcion, descripcion_corta, modelo,
                id_subcategoria, id_marca, unidad, moneda, precio,
                stock, estado
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                _integer(_value(row, "ID_PRODUCTO", required=True), "ID_PRODUCTO"),
                _cell_text(_value(row, "DESCRIPCION", required=True), "DESCRIPCION"),
                _cell_text(_value(row, "DESCRIPCION_CORTA"), "DESCRIPCION_CORTA"),
                _cell_text(_value(row, "MODELO"), "MODELO"),
                _integer(
                    _value(row, "ID_SUBCATEGORIA", required=True), "ID_SUBCATEGORIA"
                ),
                _integer(_value(row, "ID_MARCA", required=True), "ID_MARCA"),
                _cell_text(_value(row, "UNIDAD", required=True), "UNIDAD"),
                _cell_text(_value(row, "MONEDA", required=True), "MONEDA"),
                _money(_value(row, "PRECIO", required=True), "PRECIO"),
                _integer(_value(row, "STOCK", required=True), "STOCK"),
                _cell_text(_value(row, "ESTADO", required=True), "ESTADO"),
            ),
        )


def _validate_characteristics(
    connection: sqlite3.Connection, rows: list[dict[str, Any]]
) -> None:
    product_ids = {
        _integer(_value(row, "ID_PRODUCTO", required=True), "ID_PRODUCTO")
        for row in rows
    }
    if not product_ids:
        return

    existing_ids = {
        row[0]
        for row in connection.execute("SELECT id_producto FROM productos")
    }
    missing_ids = sorted(product_ids - existing_ids)
    if missing_ids:
        raise ValueError(
            "Hay características asociadas a productos inexistentes: "
            f"{', '.join(map(str, missing_ids))}. Corrija la hoja Productos "
            "o Caracteristicas antes de importar."
        )


def _insert_characteristics(
    connection: sqlite3.Connection, rows: list[dict[str, Any]]
) -> None:
    seen: set[tuple[int, int]] = set()
    skipped_products: set[int] = set()
    skipped_count = 0
    for row in rows:
        product_id = _integer(_value(row, "ID_PRODUCTO", required=True), "ID_PRODUCTO")
        item = _integer(_value(row, "ITEM", required=True), "ITEM")
        key = (product_id, item)
        if key in seen:
            skipped_count += 1
            skipped_products.add(product_id)
            continue
        seen.add(key)
        connection.execute(
            """
            INSERT INTO caracteristicas (id_producto, item, nombre, valor)
            VALUES (?, ?, ?, ?)
            """,
            (
                product_id,
                item,
                _cell_text(_value(row, "NOMBRE", required=True), "NOMBRE"),
                _cell_text(_value(row, "VALOR", required=True), "VALOR"),
            ),
        )

    if skipped_count:
        product_list = ", ".join(map(str, sorted(skipped_products)))
        print(
            f"Aviso: se omitieron {skipped_count} filas de características "
            "repetidas; se conservaron las primeras por producto e ítem. "
            f"Productos afectados: {product_list}.",
            file=sys.stderr,
        )


def _insert_simple_catalog(
    connection: sqlite3.Connection,
    rows: list[dict[str, Any]],
    *,
    table: str,
    id_column: str,
    name_column: str,
    source_name_column: str | None = None,
    extra_column: str | None = None,
) -> None:
    source_name_column = source_name_column or name_column
    for row in rows:
        if extra_column:
            connection.execute(
                f"""
                INSERT INTO {table} ({id_column}, {name_column}, {extra_column})
                VALUES (?, ?, ?)
                """,
                (
                    _integer(_value(row, id_column, required=True), id_column),
                    _cell_text(
                        _value(row, source_name_column, required=True),
                        source_name_column,
                    ),
                    _cell_text(_value(row, extra_column), extra_column),
                ),
            )
        else:
            connection.execute(
                f"INSERT INTO {table} ({id_column}, {name_column}) VALUES (?, ?)",
                (
                    _integer(_value(row, id_column, required=True), id_column),
                    _cell_text(
                        _value(row, source_name_column, required=True),
                        source_name_column,
                    ),
                ),
            )


def _import_records(
    connection: sqlite3.Connection, records: dict[str, list[dict[str, Any]]]
) -> None:
    _insert_ubigeos(connection, records["Ubigeos"])
    _insert_simple_catalog(
        connection,
        records["Roles"],
        table="roles",
        id_column="ID_ROL",
        name_column="NOMBRE",
        extra_column="DESCRIPCION",
    )
    _insert_simple_catalog(
        connection,
        records["Categorias"],
        table="categorias",
        id_column="ID_CATEGORIA",
        name_column="DESCRIPCION",
    )
    _insert_simple_catalog(
        connection,
        records["Marcas"],
        table="marcas",
        id_column="ID_MARCA",
        name_column="NOMBRE",
        source_name_column="DESCRIPCION",
    )
    _insert_empleados(connection, records["Empleados"])
    _insert_clientes(connection, records["Clientes"])
    _insert_subcategorias(
        connection, records["Subcategorias"], records["Productos"]
    )
    _insert_productos(connection, records["Productos"])
    _validate_characteristics(connection, records["Caracteristicas"])
    _insert_characteristics(connection, records["Caracteristicas"])

    for row in records["Empleados_por_roles"]:
        connection.execute(
            """
            INSERT INTO empleados_roles (
                id_empleado, id_rol, fecha_inicio, fecha_fin, estado
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                _integer(_value(row, "ID_EMPLEADO", required=True), "ID_EMPLEADO"),
                _integer(_value(row, "ID_ROL", required=True), "ID_ROL"),
                _date_iso(_value(row, "FECHA_INICIO"), "FECHA_INICIO", required=True),
                _date_iso(_value(row, "FECHA_FIN"), "FECHA_FIN"),
                _cell_text(_value(row, "ESTADO", required=True), "ESTADO"),
            ),
        )

    for row in records["Documentos"]:
        connection.execute(
            """
            INSERT INTO tipos_comprobante (codigo, descripcion, serie, numero)
            VALUES (?, ?, ?, ?)
            """,
            (
                _cell_text(
                    _value(row, "COD_DOCUMENTO", required=True), "COD_DOCUMENTO"
                ),
                _cell_text(_value(row, "DESCRIPCION", required=True), "DESCRIPCION"),
                _cell_text(_value(row, "SERIE", required=True), "SERIE"),
                _integer(_value(row, "NUMERO", required=True), "NUMERO"),
            ),
        )


def create_database(
    excel_path: Path, database_path: Path, *, overwrite: bool = False
) -> dict[str, int]:
    excel_path = excel_path.expanduser().resolve()
    database_path = database_path.expanduser().resolve()
    if excel_path == database_path:
        raise ValueError("El archivo Excel y la base de datos no pueden ser el mismo archivo.")
    if database_path.exists() and not overwrite:
        raise FileExistsError(
            f"El destino ya existe y no se modificará: {database_path}"
        )

    records = _records_by_sheet(excel_path)
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    database_path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{database_path.stem}.",
        suffix=".tmp",
        dir=database_path.parent,
    )
    os.close(descriptor)
    temporary_path = Path(temporary_name)
    try:
        connection = sqlite3.connect(temporary_path)
        try:
            connection.executescript(schema)
            with connection:
                _import_records(connection, records)
            counts = {
                table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                for table in (
                    "ubigeos",
                    "empleados",
                    "roles",
                    "empleados_roles",
                    "clientes",
                    "categorias",
                    "subcategorias",
                    "marcas",
                    "productos",
                    "caracteristicas",
                    "tipos_comprobante",
                )
            }
        finally:
            connection.close()

        os.replace(temporary_path, database_path)
        return counts
    finally:
        temporary_path.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Crea e inicializa la base de datos VentasTec.")
    parser.add_argument("excel", type=Path, help="Ruta al archivo VentasTec.xlsx")
    parser.add_argument(
        "--database",
        type=Path,
        default=DEFAULT_DATABASE_PATH,
        help=f"Ruta de salida SQLite (predeterminada: {DEFAULT_DATABASE_PATH})",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Reemplaza la base existente solo después de importar correctamente.",
    )
    args = parser.parse_args()

    counts = create_database(args.excel, args.database, overwrite=args.overwrite)
    print(f"Base de datos creada: {args.database.expanduser().resolve()}")
    for table, count in counts.items():
        print(f"{table}: {count}")


if __name__ == "__main__":
    main()
