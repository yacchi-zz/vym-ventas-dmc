import os
from datetime import date
from typing import Any

import httpx
import streamlit as st

DEFAULT_API_URL = os.environ.get("VENTASTEC_API_URL", "http://127.0.0.1:8000")
UBIGEO_PAGE_SIZE = 500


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
        pages.extend(["Productos", "Clientes", "Ubigeos"])
    if "ADMINISTRADOR" in roles:
        pages.append("Empleados")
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
    else:
        _render_employees(api_url, token)


main()
