import os
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from html import escape
from typing import Any

import httpx
import streamlit as st

DEFAULT_API_URL = os.environ.get("VENTASTEC_API_URL", "http://127.0.0.1:8000")
UBIGEO_PAGE_SIZE = 500


def _round_money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class APIError(Exception):
    pass


def _api_request(
    method: str,
    path: str,
    *,
    api_url: str,
    token: str | None = None,
    params: dict[str, Any] | None = None,
    json: dict[str, Any] | None = None,
    data: dict[str, Any] | None = None,
) -> Any:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        response = httpx.request(
            method,
            f"{api_url.rstrip('/')}{path}",
            headers=headers,
            params=params,
            json=json,
            data=data,
            timeout=10,
        )
    except httpx.RequestError as error:
        raise APIError(f"No se pudo conectar con la API: {error}") from error

    try:
        payload = response.json() if response.content else None
    except ValueError as error:
        if response.is_error:
            payload = response.text
        else:
            raise APIError("La API devolvió una respuesta JSON inválida.") from error

    if response.is_error:
        detail = payload.get("detail", payload) if isinstance(payload, dict) else payload
        raise APIError(f"Error HTTP {response.status_code}: {detail}")
    return payload


@st.cache_data(ttl=1800, show_spinner=False)
def _load_ubigeos(api_url: str, token: str) -> list[dict[str, Any]]:
    locations = []
    offset = 0
    while True:
        page = _api_request(
            "GET",
            "/ubigeos",
            api_url=api_url,
            token=token,
            params={"limit": UBIGEO_PAGE_SIZE, "offset": offset},
        )
        locations.extend(page)
        if len(page) < UBIGEO_PAGE_SIZE:
            return locations
        offset += UBIGEO_PAGE_SIZE


def _ubigeo_selector(
    api_url: str,
    token: str,
    *,
    key_prefix: str,
    selected_code: str | None = None,
) -> str | None:
    try:
        locations = _load_ubigeos(api_url, token)
    except APIError as error:
        st.error(str(error))
        return None
    if not locations:
        st.warning("La API no devolvió ubicaciones.")
        return None

    departments = sorted({row["departamento"] for row in locations})
    department = st.selectbox(
        "Departamento",
        departments,
        key=f"{key_prefix}-department",
    )
    department_locations = [
        row for row in locations if row["departamento"] == department
    ]
    provinces = sorted(
        {row["provincia"] for row in department_locations if row["provincia"]}
    )
    if not provinces:
        st.warning("El departamento seleccionado no tiene provincias disponibles.")
        return None
    province = st.selectbox(
        "Provincia",
        provinces,
        key=f"{key_prefix}-province",
    )
    district_locations = [
        row
        for row in department_locations
        if row["provincia"] == province and row["distrito"]
    ]
    if not district_locations:
        st.warning("La provincia seleccionada no tiene distritos disponibles.")
        return None
    district_by_label = {
        f"{row['distrito']} ({row['cod_ubigeo']})": row["cod_ubigeo"]
        for row in district_locations
    }
    district_labels = list(district_by_label)
    selected_label = next(
        (
            label
            for label, code in district_by_label.items()
            if code == selected_code
        ),
        district_labels[0],
    )
    district_label = st.selectbox(
        "Distrito",
        district_labels,
        index=district_labels.index(selected_label),
        key=f"{key_prefix}-district",
    )
    return district_by_label[district_label]


def _optional_int(value: str, label: str) -> int | None:
    if not value.strip():
        return None
    try:
        parsed = int(value)
    except ValueError as error:
        raise ValueError(f"{label} debe ser un número entero.") from error
    if parsed < 0:
        raise ValueError(f"{label} no puede ser negativo.")
    return parsed


def _optional_float(value: str, label: str) -> float | None:
    if not value.strip():
        return None
    try:
        parsed = float(value)
    except ValueError as error:
        raise ValueError(f"{label} debe ser numérico.") from error
    if parsed < 0:
        raise ValueError(f"{label} no puede ser negativo.")
    return parsed


def _login(api_url: str) -> None:
    st.title("VentasTecDMC")
    st.subheader("Iniciar sesión")
    with st.form("login-form"):
        username = st.text_input("Usuario")
        password = st.text_input("Contraseña", type="password")
        submitted = st.form_submit_button("Ingresar")
    if submitted:
        try:
            result = _api_request(
                "POST",
                "/autenticacion/iniciar-sesion",
                api_url=api_url,
                data={"username": username, "password": password},
            )
        except APIError as error:
            st.error(str(error))
            return
        st.session_state["access_token"] = result["access_token"]
        st.session_state["roles"] = result["roles"]
        st.session_state["username"] = username
        st.session_state["authenticated_api_url"] = api_url
        st.rerun()


def _render_products(api_url: str, token: str) -> None:
    st.header("Consulta de productos")
    with st.form("product-search"):
        description = st.text_input("Descripción")
        product_id = st.text_input("Código")
        category_id = st.text_input("ID de categoría")
        subcategory_id = st.text_input("ID de subcategoría")
        brand_id = st.text_input("ID de marca")
        price_min = st.text_input("Precio mínimo")
        price_max = st.text_input("Precio máximo")
        stock_min = st.text_input("Stock mínimo")
        stock_max = st.text_input("Stock máximo")
        status_label = st.selectbox(
            "Estado", ["Activos", "Inactivos", "Todos"]
        )
        submitted = st.form_submit_button("Buscar")

    if submitted:
        try:
            params: dict[str, Any] = {}
            for key, value in (
                ("id_producto", product_id),
                ("id_categoria", category_id),
                ("id_subcategoria", subcategory_id),
                ("id_marca", brand_id),
                ("stock_min", stock_min),
                ("stock_max", stock_max),
            ):
                parsed = _optional_int(value, key)
                if parsed is not None:
                    params[key] = parsed
            for key, value in (
                ("precio_min", price_min),
                ("precio_max", price_max),
            ):
                parsed = _optional_float(value, key)
                if parsed is not None:
                    params[key] = parsed
            if description.strip():
                params["descripcion"] = description.strip()
            if status_label != "Todos":
                params["estado"] = "A" if status_label == "Activos" else "I"
            st.session_state["product_results"] = _api_request(
                "GET",
                "/productos",
                api_url=api_url,
                token=token,
                params=params,
            )
            st.session_state.pop("product_detail", None)
        except (APIError, ValueError) as error:
            st.error(str(error))

    products = st.session_state.get("product_results")
    if products is None:
        return
    if not products:
        st.info("No se encontraron productos.")
        return

    st.dataframe(products, hide_index=True, use_container_width=True)
    product_ids = [product["id_producto"] for product in products]
    with st.form("product-detail-form"):
        selected_id = st.selectbox(
            "Producto para ver ficha técnica",
            product_ids,
            format_func=lambda value: next(
                f"{item['descripcion']} (código {value})"
                for item in products
                if item["id_producto"] == value
            ),
        )
        details_submitted = st.form_submit_button("Ver ficha")
    if details_submitted:
        try:
            st.session_state["product_detail"] = _api_request(
                "GET",
                f"/productos/{selected_id}",
                api_url=api_url,
                token=token,
            )
        except APIError as error:
            st.error(str(error))

    detail = st.session_state.get("product_detail")
    if detail:
        st.subheader(detail["descripcion"])
        st.write(
            f"Precio final con IGV: {detail['moneda']} "
            f"{detail['precio_final']:.2f}"
        )
        st.write(f"Stock: {detail['stock']} · Estado: {detail['estado']}")
        st.dataframe(detail["caracteristicas"], hide_index=True)


def _render_client_lookup(api_url: str, token: str) -> None:
    with st.form("client-lookup"):
        document_type = st.selectbox(
            "Tipo de documento", ["DNI", "RUC", "CE", "PAS"]
        )
        document_number = st.text_input("Número de documento")
        submitted = st.form_submit_button("Buscar cliente")
    if submitted:
        try:
            result = _api_request(
                "GET",
                "/clientes/por-documento",
                api_url=api_url,
                token=token,
                params={
                    "tipo_documento": document_type,
                    "nro_documento": document_number,
                },
            )
            st.session_state["client_lookup_result"] = result
        except APIError as error:
            st.session_state.pop("client_lookup_result", None)
            st.error(str(error))

    result = st.session_state.get("client_lookup_result")
    if result:
        st.dataframe([result], hide_index=True, use_container_width=True)


def _render_client_registration(api_url: str, token: str) -> None:
    with st.form("client-create"):
        client_type = st.selectbox(
            "Tipo de cliente",
            ["N", "J"],
            format_func=lambda value: "Persona natural"
            if value == "N"
            else "Persona jurídica",
        )
        document_types = ["RUC"] if client_type == "J" else ["DNI", "RUC", "CE", "PAS"]
        document_type = st.selectbox("Tipo de documento", document_types)
        document_number = st.text_input("Número de documento")
        full_name = st.text_input("Nombres y apellidos / razón social")
        address = st.text_input("Dirección")
        ubigeo = _ubigeo_selector(api_url, token, key_prefix="create-client")
        phone = st.text_input("Teléfono (opcional)")
        mobile = st.text_input("Celular (opcional)")
        email = st.text_input("Correo (opcional)")
        submitted = st.form_submit_button("Registrar cliente")
    if submitted:
        if ubigeo is None:
            st.error("Seleccione un ubigeo válido.")
            return
        payload = {
            "tipo_documento": document_type,
            "nro_documento": document_number.strip(),
            "nombre_completo": full_name.strip(),
            "tipo_cliente": client_type,
            "direccion": address.strip(),
            "cod_ubigeo": ubigeo,
            "telefono": phone.strip() or None,
            "celular": mobile.strip() or None,
            "email": email.strip() or None,
        }
        try:
            result = _api_request(
                "POST",
                "/clientes",
                api_url=api_url,
                token=token,
                json=payload,
            )
        except APIError as error:
            st.error(str(error))
        else:
            st.success(f"Cliente registrado con código {result['id_cliente']}.")


def _render_client_update(api_url: str, token: str) -> None:
    with st.form("client-update-lookup"):
        document_type = st.selectbox(
            "Tipo de documento", ["DNI", "RUC", "CE", "PAS"]
        )
        document_number = st.text_input("Número de documento")
        submitted = st.form_submit_button("Cargar cliente")
    if submitted:
        try:
            st.session_state["client_to_update"] = _api_request(
                "GET",
                "/clientes/por-documento",
                api_url=api_url,
                token=token,
                params={
                    "tipo_documento": document_type,
                    "nro_documento": document_number,
                },
            )
        except APIError as error:
            st.session_state.pop("client_to_update", None)
            st.error(str(error))

    client = st.session_state.get("client_to_update")
    if not client:
        return

    st.caption(
        f"Cliente {client['id_cliente']} · {client['tipo_documento']} "
        f"{client['nro_documento']}"
    )
    with st.form("client-update"):
        full_name = st.text_input(
            "Nombre completo / razón social", value=client["nombre_completo"]
        )
        address = st.text_input("Dirección", value=client["direccion"] or "")
        ubigeo = _ubigeo_selector(
            api_url,
            token,
            key_prefix="update-client",
            selected_code=client["cod_ubigeo"],
        )
        phone = st.text_input("Teléfono", value=client["telefono"] or "")
        mobile = st.text_input("Celular", value=client["celular"] or "")
        email = st.text_input("Correo", value=client["email"] or "")
        state = st.selectbox(
            "Estado",
            ["A", "I"],
            index=0 if client["estado"] == "A" else 1,
        )
        submitted = st.form_submit_button("Guardar cambios")
    if submitted:
        if ubigeo is None:
            st.error("Seleccione un ubigeo válido.")
            return
        payload = {
            "nombre_completo": full_name.strip(),
            "direccion": address.strip(),
            "cod_ubigeo": ubigeo,
            "telefono": phone.strip() or None,
            "celular": mobile.strip() or None,
            "email": email.strip() or None,
            "estado": state,
        }
        try:
            updated_client = _api_request(
                "PATCH",
                f"/clientes/{client['id_cliente']}",
                api_url=api_url,
                token=token,
                json=payload,
            )
        except APIError as error:
            st.error(str(error))
        else:
            st.session_state["client_to_update"] = updated_client
            st.success("Datos del cliente actualizados.")


def _render_clients(api_url: str, token: str) -> None:
    st.header("Gestión de clientes")
    action = st.radio(
        "Acción",
        ["Identificar", "Registrar", "Actualizar"],
        horizontal=True,
    )
    if action == "Identificar":
        _render_client_lookup(api_url, token)
    elif action == "Registrar":
        _render_client_registration(api_url, token)
    else:
        _render_client_update(api_url, token)


def _render_ubigeos(api_url: str, token: str) -> None:
    st.header("Consulta de ubigeos")
    with st.form("ubigeo-search"):
        department = st.text_input("Departamento")
        province = st.text_input("Provincia")
        district = st.text_input("Distrito")
        offset = st.number_input(
            "Desplazamiento (paginación)",
            min_value=0,
            step=500,
        )
        submitted = st.form_submit_button("Buscar ubicaciones")
    if submitted:
        params = {"limit": 500, "offset": int(offset)}
        for key, value in (
            ("departamento", department),
            ("provincia", province),
            ("distrito", district),
        ):
            if value.strip():
                params[key] = value.strip()
        try:
            st.session_state["ubigeo_results"] = _api_request(
                "GET",
                "/ubigeos",
                api_url=api_url,
                token=token,
                params=params,
            )
        except APIError as error:
            st.error(str(error))
    if "ubigeo_results" in st.session_state:
        st.dataframe(
            st.session_state["ubigeo_results"],
            hide_index=True,
            use_container_width=True,
        )


def _render_employees(api_url: str, token: str) -> None:
    st.header("Administración de vendedores")
    with st.form("employee-search"):
        employee_id = st.text_input("Código de empleado")
        document = st.text_input("Documento")
        name = st.text_input("Nombre o apellido")
        state_label = st.selectbox("Estado laboral", ["Todos", "Activo", "Inactivo"])
        role_id_filter = st.text_input("ID de rol vigente")
        submitted = st.form_submit_button("Buscar empleados")
    if submitted:
        try:
            params: dict[str, Any] = {}
            for key, value in (
                ("id_empleado", employee_id),
                ("id_rol", role_id_filter),
            ):
                parsed = _optional_int(value, key)
                if parsed is not None:
                    params[key] = parsed
            if document.strip():
                params["nro_documento"] = document.strip()
            if name.strip():
                params["nombre"] = name.strip()
            if state_label != "Todos":
                params["estado"] = "A" if state_label == "Activo" else "I"
            st.session_state["employee_results"] = _api_request(
                "GET",
                "/empleados",
                api_url=api_url,
                token=token,
                params=params,
            )
        except (APIError, ValueError) as error:
            st.error(str(error))
    if "employee_results" in st.session_state:
        st.dataframe(
            st.session_state["employee_results"],
            hide_index=True,
            use_container_width=True,
        )

    with st.expander("Asignar rol de vendedor"):
        with st.form("seller-role-assign"):
            target_employee = st.number_input("Código de empleado", min_value=1, step=1)
            seller_role = st.number_input("ID del rol VENDEDOR", min_value=1, step=1)
            start_date = st.date_input("Fecha de inicio", value=date.today())
            submitted = st.form_submit_button("Asignar")
        if submitted:
            try:
                assignment = _api_request(
                    "POST",
                    f"/empleados/{target_employee}/roles",
                    api_url=api_url,
                    token=token,
                    json={
                        "id_rol": int(seller_role),
                        "fecha_inicio": start_date.isoformat(),
                    },
                )
            except APIError as error:
                st.error(str(error))
            else:
                st.success(
                    f"Rol asignado desde {assignment['fecha_inicio']}."
                )

    with st.expander("Finalizar rol de vendedor"):
        with st.form("seller-role-finish"):
            employee_to_finish = st.number_input(
                "Código del empleado", min_value=1, step=1, key="finish-employee"
            )
            role_to_finish = st.number_input(
                "ID del rol VENDEDOR", min_value=1, step=1, key="finish-role"
            )
            assignment_start = st.date_input(
                "Fecha de inicio de la asignación", key="finish-start"
            )
            finish_date = st.date_input(
                "Fecha de fin", value=date.today(), key="finish-date"
            )
            submitted = st.form_submit_button("Finalizar")
        if submitted:
            try:
                assignment = _api_request(
                    "PATCH",
                    f"/empleados/{employee_to_finish}/roles/"
                    f"{role_to_finish}/{assignment_start.isoformat()}",
                    api_url=api_url,
                    token=token,
                    json={"fecha_fin": finish_date.isoformat()},
                )
            except APIError as error:
                st.error(str(error))
            else:
                st.success(
                    f"Asignación finalizada el {assignment['fecha_fin']}."
                )


def _render_new_sale(api_url: str, token: str) -> None:
    st.subheader("Nueva venta")
    with st.form("sale-client-lookup"):
        document_type = st.selectbox(
            "Documento del cliente", ["DNI", "RUC", "CE", "PAS"]
        )
        document_number = st.text_input("Número de documento del cliente")
        lookup_submitted = st.form_submit_button("Identificar cliente")
    if lookup_submitted:
        try:
            st.session_state["sale_client"] = _api_request(
                "GET",
                "/clientes/por-documento",
                api_url=api_url,
                token=token,
                params={
                    "tipo_documento": document_type,
                    "nro_documento": document_number.strip(),
                },
            )
            st.session_state["sale_cart"] = []
        except APIError as error:
            st.session_state.pop("sale_client", None)
            st.error(str(error))

    client = st.session_state.get("sale_client")
    if not client:
        st.info("Identifique primero al cliente para preparar la venta.")
        return
    st.write(
        f"Cliente **{client['nombre_completo']}** · "
        f"{client['tipo_documento']} {client['nro_documento']} · "
        f"Estado: {'Activo' if client['estado'] == 'A' else 'Inactivo'}"
    )
    if client["estado"] != "A":
        st.warning("Solo se pueden registrar ventas para clientes activos.")
        return

    with st.form("sale-product-search"):
        description = st.text_input("Descripción del producto")
        product_code = st.text_input("Código de producto (opcional)")
        search_submitted = st.form_submit_button("Buscar productos")
    if search_submitted:
        try:
            params: dict[str, Any] = {"estado": "A", "limit": 100}
            if description.strip():
                params["descripcion"] = description.strip()
            parsed_code = _optional_int(product_code, "Código de producto")
            if parsed_code is not None:
                params["id_producto"] = parsed_code
            st.session_state["sale_product_results"] = _api_request(
                "GET",
                "/productos",
                api_url=api_url,
                token=token,
                params=params,
            )
        except (APIError, ValueError) as error:
            st.error(str(error))

    products = st.session_state.get("sale_product_results", [])
    available_products = [product for product in products if product["stock"] > 0]
    if products and not available_products:
        st.info("Los productos encontrados no tienen stock disponible.")
    if available_products:
        product_by_id = {
            product["id_producto"]: product for product in available_products
        }
        with st.form("sale-cart-add"):
            product_id = st.selectbox(
                "Producto",
                list(product_by_id),
                format_func=lambda value: (
                    f"{product_by_id[value]['descripcion']} · "
                    f"{product_by_id[value]['moneda']} "
                    f"{product_by_id[value]['precio']:.2f} · "
                    f"stock {product_by_id[value]['stock']}"
                ),
            )
            quantity = st.number_input(
                "Cantidad", min_value=1, max_value=999, step=1
            )
            add_submitted = st.form_submit_button("Agregar al detalle")
        if add_submitted:
            cart = st.session_state.setdefault("sale_cart", [])
            existing_item = next(
                (
                    item
                    for item in cart
                    if item["id_producto"] == product_id
                ),
                None,
            )
            new_quantity = quantity + (
                existing_item["cantidad"] if existing_item else 0
            )
            product = product_by_id[product_id]
            if new_quantity > product["stock"]:
                st.error("La cantidad supera el stock disponible.")
            elif existing_item:
                existing_item["cantidad"] = new_quantity
            else:
                cart.append(
                    {
                        "id_producto": product_id,
                        "descripcion": product["descripcion"],
                        "moneda": product["moneda"],
                        "precio": product["precio"],
                        "stock": product["stock"],
                        "cantidad": quantity,
                    }
                )

    cart = st.session_state.setdefault("sale_cart", [])
    if not cart:
        st.info("Agregue al menos un producto para continuar.")
        return
    with st.form("sale-cart-remove"):
        remove_id = st.selectbox(
            "Producto a retirar",
            [item["id_producto"] for item in cart],
            format_func=lambda value: next(
                item["descripcion"] for item in cart
                if item["id_producto"] == value
            ),
        )
        remove_submitted = st.form_submit_button("Retirar del detalle")
    if remove_submitted:
        cart = [
            item for item in cart if item["id_producto"] != remove_id
        ]
        st.session_state["sale_cart"] = cart
    if not cart:
        st.info("Agregue al menos un producto para continuar.")
        return
    line_amounts = {
        item["id_producto"]: _round_money(
            Decimal(str(item["precio"])) * item["cantidad"]
        )
        for item in cart
    }
    st.dataframe(
        [
            {
                "Código": item["id_producto"],
                "Producto": item["descripcion"],
                "Cantidad": item["cantidad"],
                "Precio": item["precio"],
                "Importe": float(line_amounts[item["id_producto"]]),
                "Moneda": item["moneda"],
            }
            for item in cart
        ],
        hide_index=True,
        use_container_width=True,
    )
    currency = cart[0]["moneda"]
    gross = _round_money(sum(line_amounts.values(), start=Decimal("0.00")))
    if any(item["moneda"] != currency for item in cart):
        st.warning("No se pueden mezclar productos de monedas distintas.")
        return
    st.caption(f"Importe bruto estimado: {currency} {gross:.2f}")
    discount_ceiling = max(0.0, float(gross - Decimal("0.01")))
    if (
        "sale-discount" in st.session_state
        and st.session_state["sale-discount"] > discount_ceiling
    ):
        st.session_state["sale-discount"] = discount_ceiling
    discount = st.number_input(
        "Descuento monetario",
        min_value=0.0,
        max_value=discount_ceiling,
        value=0.0,
        step=0.01,
        format="%.2f",
        key="sale-discount",
    )
    initial_payment_ceiling = max(
        gross - Decimal(str(discount)),
        Decimal("0.00"),
    )

    with st.form("sale-confirm"):
        modality = st.selectbox(
            "Modalidad", ["PR", "TE"], format_func=lambda value: (
                "Presencial" if value == "PR" else "Telefónica"
            )
        )
        receipt_type = st.selectbox(
            "Comprobante solicitado", ["BO", "FA"], format_func=lambda value: (
                "Boleta" if value == "BO" else "Factura"
            )
        )
        initial_payment = st.number_input(
            "Pago inicial (0 para dejar pendiente)",
            min_value=0.0,
            max_value=float(initial_payment_ceiling),
            value=0.0,
            step=0.01,
            format="%.2f",
        )
        payment_method = st.selectbox(
            "Medio de pago inicial", ["EF", "TR"], format_func=lambda value: (
                "Efectivo" if value == "EF" else "Transferencia"
            )
        )
        payment_comment = st.text_input("Comentario del pago (opcional)")
        confirm_submitted = st.form_submit_button("Confirmar venta")
    total = _round_money(gross - Decimal(str(discount)))
    st.write(
        f"Total: **{currency} {total:.2f}** · "
        f"Saldo después del pago inicial: "
        f"**{currency} {_round_money(total - Decimal(str(initial_payment))):.2f}**"
    )
    if confirm_submitted:
        try:
            sale = _api_request(
                "POST",
                "/ventas",
                api_url=api_url,
                token=token,
                json={
                    "id_cliente": client["id_cliente"],
                    "modalidad": modality,
                    "tipo_comprobante": receipt_type,
                    "descuento": discount,
                    "pago_inicial": initial_payment,
                    "medio_pago": payment_method if initial_payment > 0 else None,
                    "comentario_pago": payment_comment.strip() or None,
                    "items": [
                        {
                            "id_producto": item["id_producto"],
                            "cantidad": item["cantidad"],
                        }
                        for item in cart
                    ],
                },
            )
        except APIError as error:
            st.error(str(error))
        else:
            st.session_state["last_sale"] = sale
            st.session_state["sale_cart"] = []
            st.success(f"Venta {sale['id_venta']} registrada.")
            st.json(sale)


def _render_sale_search(api_url: str, token: str) -> None:
    with st.form("sale-search"):
        client_id = st.text_input("Código de cliente (opcional)")
        start_enabled = st.checkbox("Filtrar desde una fecha")
        start_date = st.date_input("Fecha desde", value=date.today())
        end_enabled = st.checkbox("Filtrar hasta una fecha")
        end_date = st.date_input("Fecha hasta", value=date.today())
        state = st.selectbox(
            "Estado", ["Todas", "Pendiente", "Pagada", "Anulada"]
        )
        modality = st.selectbox(
            "Modalidad", ["Todas", "Presencial", "Telefónica"]
        )
        submitted = st.form_submit_button("Buscar mis ventas")
    if submitted:
        try:
            params: dict[str, Any] = {"limit": 100}
            parsed_client_id = _optional_int(client_id, "Código de cliente")
            if parsed_client_id is not None:
                params["id_cliente"] = parsed_client_id
            if start_enabled:
                params["fecha_desde"] = start_date.isoformat()
            if end_enabled:
                params["fecha_hasta"] = end_date.isoformat()
            state_code = {"Pendiente": "PE", "Pagada": "PA", "Anulada": "AN"}
            if state != "Todas":
                params["estado"] = state_code[state]
            if modality != "Todas":
                params["modalidad"] = "PR" if modality == "Presencial" else "TE"
            st.session_state["sale_results"] = _api_request(
                "GET",
                "/ventas",
                api_url=api_url,
                token=token,
                params=params,
            )
        except (APIError, ValueError) as error:
            st.error(str(error))

    sales = st.session_state.get("sale_results")
    if sales is None:
        return
    if not sales:
        st.info("No se encontraron ventas.")
        return
    st.dataframe(
        [
            {
                **sale,
                "antiguedad_dias": (
                    (date.today() - date.fromisoformat(sale["fecha_venta"][:10])).days
                    if sale["estado"] == "PE"
                    else None
                ),
            }
            for sale in sales
        ],
        hide_index=True,
        use_container_width=True,
    )
    sale_ids = [sale["id_venta"] for sale in sales]
    selected_id = st.selectbox("Venta para gestionar", sale_ids, key="sale-selected")
    try:
        sale = _api_request(
            "GET",
            f"/ventas/{selected_id}",
            api_url=api_url,
            token=token,
        )
        payments = _api_request(
            "GET",
            f"/ventas/{selected_id}/pagos",
            api_url=api_url,
            token=token,
        )
    except APIError as error:
        st.error(str(error))
        return
    st.subheader(f"Detalle de venta {sale['id_venta']}")
    st.json(sale)
    st.subheader("Pagos registrados")
    if payments:
        st.dataframe(payments, hide_index=True, use_container_width=True)
    else:
        st.info("La venta todavía no tiene pagos.")

    if sale["estado"] == "PE":
        with st.form("sale-payment"):
            amount = st.number_input(
                f"Abono ({sale['moneda']})",
                min_value=0.01,
                max_value=float(sale["saldo_pendiente"]),
                value=min(0.01, float(sale["saldo_pendiente"])),
                step=0.01,
                format="%.2f",
            )
            method = st.selectbox(
                "Medio de pago", ["EF", "TR"], format_func=lambda value: (
                    "Efectivo" if value == "EF" else "Transferencia"
                )
            )
            comment = st.text_input("Comentario (opcional)")
            payment_submitted = st.form_submit_button("Registrar abono")
        if payment_submitted:
            try:
                payment = _api_request(
                    "POST",
                    f"/ventas/{selected_id}/pagos",
                    api_url=api_url,
                    token=token,
                    json={
                        "importe": amount,
                        "medio_pago": method,
                        "comentario": comment.strip() or None,
                    },
                )
            except APIError as error:
                st.error(str(error))
            else:
                st.success(
                    "Pago registrado. "
                    f"Estado de venta: {payment['estado_venta']}."
                )

    if sale["estado"] in {"PE", "PA"}:
        with st.form("sale-cancel"):
            reason = st.text_input("Motivo obligatorio de anulación")
            cancel_submitted = st.form_submit_button("Anular venta")
        if cancel_submitted:
            try:
                cancelled = _api_request(
                    "POST",
                    f"/ventas/{selected_id}/anulacion",
                    api_url=api_url,
                    token=token,
                    json={"motivo": reason.strip()},
                )
            except APIError as error:
                st.error(str(error))
            else:
                st.success(f"Venta anulada. Estado: {cancelled['estado']}.")


def _render_sales(api_url: str, token: str) -> None:
    st.header("Gestión de ventas y pagos")
    action = st.radio(
        "Acción de ventas",
        ["Nueva venta", "Consultar y gestionar"],
        horizontal=True,
        key="sales-action",
    )
    if action == "Nueva venta":
        _render_new_sale(api_url, token)
    else:
        _render_sale_search(api_url, token)


def _receipt_download(receipt: dict[str, Any]) -> str:
    title = "Boleta" if receipt["tipo_comprobante"] == "BO" else "Factura"
    item_rows = "".join(
        "<tr>"
        f"<td>{escape(item['descripcion'])}</td>"
        f"<td>{item['cantidad']}</td>"
        f"<td>{item['precio_unitario']:.2f}</td>"
        f"<td>{item['importe']:.2f}</td>"
        "</tr>"
        for item in receipt["items"]
    )
    return (
        "<!doctype html><html lang=\"es\"><meta charset=\"utf-8\">"
        f"<title>{title} {escape(receipt['serie'])}-{receipt['numero']}</title>"
        "<body><main>"
        f"<h1>{title} {escape(receipt['serie'])}-{receipt['numero']}</h1>"
        f"<p>{escape(receipt['nombre_completo'])} · "
        f"{escape(receipt['tipo_documento'])} "
        f"{escape(receipt['nro_documento'])}</p>"
        f"<p>{escape(receipt['fecha_emision'])} · {escape(receipt['moneda'])}</p>"
        "<table><thead><tr><th>Producto</th><th>Cantidad</th>"
        "<th>Precio</th><th>Importe</th></tr></thead>"
        f"<tbody>{item_rows}</tbody></table>"
        f"<p>Bruto: {receipt['importe_bruto']:.2f}</p>"
        f"<p>Descuento: {receipt['descuento']:.2f}</p>"
        f"<p>Subtotal: {receipt['subtotal'] if receipt['subtotal'] is not None else '—'}</p>"
        f"<p>IGV: {receipt['igv'] if receipt['igv'] is not None else '—'}</p>"
        f"<strong>Total: {receipt['total']:.2f}</strong>"
        f"<p>Estado de venta: {escape(receipt['estado_venta'])}</p>"
        "</main></body></html>"
    )


def _render_receipts(api_url: str, token: str) -> None:
    st.header("Comprobantes")
    with st.form("receipt-search"):
        receipt_type = st.selectbox(
            "Tipo", ["Todos", "Boleta", "Factura"], key="receipt-type"
        )
        annulment = st.selectbox(
            "Venta asociada", ["Todas", "Vigentes", "Anuladas"]
        )
        start_enabled = st.checkbox("Filtrar desde una fecha")
        start_date = st.date_input("Fecha desde", value=date.today())
        end_enabled = st.checkbox("Filtrar hasta una fecha")
        end_date = st.date_input("Fecha hasta", value=date.today())
        submitted = st.form_submit_button("Buscar comprobantes")
    if submitted:
        params: dict[str, Any] = {"limit": 100}
        if receipt_type != "Todos":
            params["tipo_comprobante"] = "BO" if receipt_type == "Boleta" else "FA"
        if annulment != "Todas":
            params["venta_anulada"] = annulment == "Anuladas"
        if start_enabled:
            params["fecha_desde"] = start_date.isoformat()
        if end_enabled:
            params["fecha_hasta"] = end_date.isoformat()
        try:
            st.session_state["receipt_results"] = _api_request(
                "GET",
                "/comprobantes",
                api_url=api_url,
                token=token,
                params=params,
            )
        except APIError as error:
            st.error(str(error))

    receipts = st.session_state.get("receipt_results")
    if receipts is None:
        return
    if not receipts:
        st.info("No se encontraron comprobantes.")
        return
    st.dataframe(
        [
            {
                "Código": item["id_comprobante"],
                "Comprobante": (
                    f"{item['tipo_comprobante']} {item['serie']}-{item['numero']}"
                ),
                "Venta": item["id_venta"],
                "Cliente": item["nombre_completo"],
                "Emisión": item["fecha_emision"],
                "Total": item["total"],
                "Estado de venta": item["estado_venta"],
            }
            for item in receipts
        ],
        hide_index=True,
        use_container_width=True,
    )
    receipt_by_id = {item["id_comprobante"]: item for item in receipts}
    selected_id = st.selectbox(
        "Comprobante para consultar o reimprimir",
        list(receipt_by_id),
        format_func=lambda value: (
            f"{receipt_by_id[value]['tipo_comprobante']} "
            f"{receipt_by_id[value]['serie']}-{receipt_by_id[value]['numero']}"
        ),
    )
    receipt = receipt_by_id[selected_id]
    st.json(receipt)
    st.download_button(
        "Descargar comprobante para imprimir",
        data=_receipt_download(receipt),
        file_name=(
            f"{receipt['tipo_comprobante']}-{receipt['serie']}-"
            f"{receipt['numero']}.html"
        ),
        mime="text/html",
    )


def _render_seller_assignments_report(api_url: str, token: str) -> None:
    with st.form("seller-assignment-report"):
        validity = st.selectbox(
            "Vigencia", ["Todas", "Vigentes", "Finalizadas"]
        )
        submitted = st.form_submit_button("Consultar asignaciones")
    if submitted:
        try:
            st.session_state["seller_assignment_report"] = _api_request(
                "GET",
                "/reportes/asignaciones-vendedor",
                api_url=api_url,
                token=token,
                params={
                    "vigencia": {
                        "Todas": "todas",
                        "Vigentes": "vigentes",
                        "Finalizadas": "finalizadas",
                    }[validity],
                    "limit": 500,
                },
            )
        except APIError as error:
            st.error(str(error))
    if "seller_assignment_report" in st.session_state:
        results = st.session_state["seller_assignment_report"]
        if results:
            st.dataframe(results, hide_index=True, use_container_width=True)
        else:
            st.info("No hay asignaciones para mostrar.")


def _render_sales_report(api_url: str, token: str) -> None:
    with st.form("sales-report"):
        start_enabled = st.checkbox("Filtrar ventas desde una fecha")
        start_date = st.date_input("Fecha desde", value=date.today())
        end_enabled = st.checkbox("Filtrar ventas hasta una fecha")
        end_date = st.date_input("Fecha hasta", value=date.today())
        employee_id = st.text_input("Código de vendedor")
        client_id = st.text_input("Código de cliente")
        modality = st.selectbox(
            "Modalidad", ["Todas", "Presencial", "Telefónica"]
        )
        state = st.selectbox(
            "Estado", ["Todos", "Pagada", "Pendiente", "Anulada"]
        )
        discount = st.selectbox(
            "Descuento", ["Todos", "Con descuento", "Sin descuento"]
        )
        age = st.text_input("Antigüedad mínima en días (ventas pendientes)")
        submitted = st.form_submit_button("Generar reporte de ventas")
    if submitted:
        try:
            params: dict[str, Any] = {"limit": 500}
            if start_enabled:
                params["fecha_desde"] = start_date.isoformat()
            if end_enabled:
                params["fecha_hasta"] = end_date.isoformat()
            for key, value in (
                ("id_empleado", employee_id),
                ("id_cliente", client_id),
                ("antiguedad_min_dias", age),
            ):
                parsed = _optional_int(value, key)
                if parsed is not None:
                    params[key] = parsed
            if modality != "Todas":
                params["modalidad"] = "PR" if modality == "Presencial" else "TE"
            if state != "Todos":
                params["estado"] = {
                    "Pagada": "PA",
                    "Pendiente": "PE",
                    "Anulada": "AN",
                }[state]
            if discount != "Todos":
                params["con_descuento"] = discount == "Con descuento"
            st.session_state["sales_report"] = _api_request(
                "GET",
                "/reportes/ventas",
                api_url=api_url,
                token=token,
                params=params,
            )
        except (APIError, ValueError) as error:
            st.error(str(error))
    if "sales_report" in st.session_state:
        results = st.session_state["sales_report"]
        if results:
            st.dataframe(results, hide_index=True, use_container_width=True)
        else:
            st.info("No hay ventas para los filtros seleccionados.")

    st.markdown("#### Historial de compras por cliente")
    with st.form("customer-purchase-report"):
        client_id = st.number_input(
            "Código del cliente", min_value=1, step=1, key="purchase-client-id"
        )
        submitted = st.form_submit_button("Consultar compras")
    if submitted:
        try:
            st.session_state["customer_purchase_report"] = _api_request(
                "GET",
                f"/reportes/clientes/{int(client_id)}/compras",
                api_url=api_url,
                token=token,
                params={"limit": 500},
            )
        except APIError as error:
            st.error(str(error))
    if "customer_purchase_report" in st.session_state:
        results = st.session_state["customer_purchase_report"]
        if results:
            st.dataframe(results, hide_index=True, use_container_width=True)
        else:
            st.info("El cliente no tiene compras registradas.")


def _render_payments_report(api_url: str, token: str) -> None:
    with st.form("payments-report"):
        start_enabled = st.checkbox("Filtrar pagos desde una fecha")
        start_date = st.date_input("Fecha desde", value=date.today())
        end_enabled = st.checkbox("Filtrar pagos hasta una fecha")
        end_date = st.date_input("Fecha hasta", value=date.today())
        method = st.selectbox(
            "Medio de pago", ["Todos", "Efectivo", "Transferencia"]
        )
        sale_state = st.selectbox(
            "Estado de venta", ["Todas", "Vigentes", "Anuladas"]
        )
        submitted = st.form_submit_button("Generar reporte de pagos")
    if submitted:
        params: dict[str, Any] = {
            "limit": 500,
            "estado_venta": {
                "Todas": "todas",
                "Vigentes": "vigente",
                "Anuladas": "anulada",
            }[sale_state],
        }
        if start_enabled:
            params["fecha_desde"] = start_date.isoformat()
        if end_enabled:
            params["fecha_hasta"] = end_date.isoformat()
        if method != "Todos":
            params["medio_pago"] = "EF" if method == "Efectivo" else "TR"
        try:
            st.session_state["payments_report"] = _api_request(
                "GET",
                "/reportes/pagos",
                api_url=api_url,
                token=token,
                params=params,
            )
        except APIError as error:
            st.error(str(error))
    if "payments_report" in st.session_state:
        results = st.session_state["payments_report"]
        if results:
            st.dataframe(results, hide_index=True, use_container_width=True)
        else:
            st.info("No hay pagos para los filtros seleccionados.")


def _render_products_report(api_url: str, token: str) -> None:
    report_labels = {
        "Más vendidos": "mas_vendidos",
        "Por categoría": "por_categoria",
        "Por subcategoría": "por_subcategoria",
        "Por marca": "por_marca",
        "Con stock": "con_stock",
        "Sin stock": "sin_stock",
    }
    with st.form("products-report"):
        report_label = st.selectbox("Reporte", list(report_labels))
        submitted = st.form_submit_button("Generar reporte de productos")
    if submitted:
        try:
            st.session_state["products_report"] = _api_request(
                "GET",
                "/reportes/productos",
                api_url=api_url,
                token=token,
                params={"reporte": report_labels[report_label], "limit": 500},
            )
        except APIError as error:
            st.error(str(error))
    if "products_report" in st.session_state:
        results = st.session_state["products_report"]
        if results:
            st.dataframe(results, hide_index=True, use_container_width=True)
        else:
            st.info("No hay productos para el reporte seleccionado.")


def _render_receipts_report(api_url: str, token: str) -> None:
    with st.form("receipts-report"):
        receipt_type = st.selectbox(
            "Tipo de comprobante", ["Todos", "Boleta", "Factura"]
        )
        annulment = st.selectbox(
            "Venta asociada", ["Todas", "Vigentes", "Anuladas"]
        )
        submitted = st.form_submit_button("Generar reporte de comprobantes")
    if submitted:
        params: dict[str, Any] = {"limit": 500}
        if receipt_type != "Todos":
            params["tipo_comprobante"] = "BO" if receipt_type == "Boleta" else "FA"
        if annulment != "Todas":
            params["venta_anulada"] = annulment == "Anuladas"
        try:
            st.session_state["receipts_report"] = _api_request(
                "GET",
                "/reportes/comprobantes",
                api_url=api_url,
                token=token,
                params=params,
            )
        except APIError as error:
            st.error(str(error))
    if "receipts_report" in st.session_state:
        results = st.session_state["receipts_report"]
        if results:
            st.dataframe(results, hide_index=True, use_container_width=True)
        else:
            st.info("No hay comprobantes para los filtros seleccionados.")


def _render_reports(api_url: str, token: str) -> None:
    st.header("Consultas y reportes")
    report = st.selectbox(
        "Tipo de reporte",
        [
            "Asignaciones de vendedores",
            "Ventas e historial por cliente",
            "Pagos y cobranza",
            "Productos y existencias",
            "Comprobantes",
        ],
    )
    if report == "Asignaciones de vendedores":
        _render_seller_assignments_report(api_url, token)
    elif report == "Ventas e historial por cliente":
        _render_sales_report(api_url, token)
    elif report == "Pagos y cobranza":
        _render_payments_report(api_url, token)
    elif report == "Productos y existencias":
        _render_products_report(api_url, token)
    else:
        _render_receipts_report(api_url, token)


def _clear_authenticated_state() -> None:
    for key in (
        "access_token",
        "roles",
        "username",
        "authenticated_api_url",
        "product_results",
        "product_detail",
        "client_lookup_result",
        "client_to_update",
        "employee_results",
        "ubigeo_results",
        "sale_client",
        "sale_cart",
        "sale_product_results",
        "sale_results",
        "last_sale",
        "receipt_results",
        "seller_assignment_report",
        "sales_report",
        "customer_purchase_report",
        "payments_report",
        "products_report",
        "receipts_report",
    ):
        st.session_state.pop(key, None)


def main() -> None:
    st.set_page_config(page_title="VentasTecDMC", page_icon="🖥️", layout="wide")
    st.sidebar.title("VentasTecDMC")
    api_url = st.sidebar.text_input(
        "URL de la API",
        value=DEFAULT_API_URL,
    ).strip().rstrip("/")
    if not api_url:
        st.error("Indique la URL de la API.")
        return

    token = st.session_state.get("access_token")
    if token and st.session_state.get("authenticated_api_url") != api_url:
        _clear_authenticated_state()
        st.info("La URL de la API cambió. Inicie sesión nuevamente.")
        _login(api_url)
        return
    if not token:
        _login(api_url)
        return

    roles = set(st.session_state.get("roles", []))
    st.sidebar.write(f"Usuario: {st.session_state.get('username', '')}")
    st.sidebar.write(f"Roles: {', '.join(sorted(roles))}")
    if st.sidebar.button("Cerrar sesión"):
        _clear_authenticated_state()
        st.rerun()

    pages = []
    if "VENDEDOR" in roles:
        pages.extend(["Productos", "Clientes", "Ubigeos", "Ventas", "Comprobantes"])
    if "ADMINISTRADOR" in roles:
        pages.extend(["Empleados", "Reportes"])
    if not pages:
        st.error("La cuenta autenticada no tiene un módulo disponible.")
        return

    page = st.sidebar.radio("Módulo", pages)
    if page == "Productos":
        _render_products(api_url, token)
    elif page == "Clientes":
        _render_clients(api_url, token)
    elif page == "Ubigeos":
        _render_ubigeos(api_url, token)
    elif page == "Empleados":
        _render_employees(api_url, token)
    elif page == "Ventas":
        _render_sales(api_url, token)
    elif page == "Comprobantes":
        _render_receipts(api_url, token)
    else:
        _render_reports(api_url, token)


main()
