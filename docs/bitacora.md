# Bitácora de evidencias · Vans Yacchi Mendez   

## Sesión 1 · 06/12/2026
- Captura: `poetry run python --version` y `poetry env info --path`
- Captura: el agente responde el comando de pruebas
- Captura: diagrama de contenedores renderizado
- Error que tuve y cómo lo resolví:
- Qué corregí de lo que propuso el agente:

## Sesión 2 · 06/12/2026
- Creación de la base de datos ventasTec.db en base a la documentación de docs/req.
- En base a las historias de usuarios de docs/req se crearon las pantallas de la aplicación ventasTec.
- Se elabo el Diagrama entidad-relación de VentasTec
- Se resolvieron error de la aplicación con el agente.

## Sesión 3 · 12/12/2026
- Se agregó el SDK oficial MCP para Python 2.x con Poetry y se verificó el import de `MCPServer`.
- Se implementó `ventasTec-archivos` con listado, lectura segura de archivos y conteo de líneas; se verificó por stdio y HTTP.
- Se creó `scripts/configurar_mcp.py` para generar las configuraciones de los clientes MCP disponibles, además de `scripts/probar_mcp.py` para probar el servidor HTTP.
- `probar_mcp.py` inicializa la sesión HTTP, llama la herramienta elegida con `ruta` e imprime su resultado: el texto del archivo para `leer_archivo` o la respuesta estructurada, por ejemplo `{'result': 38}`, para `contar_lineas`.
- Se documentaron las herramientas MCP en `AGENTS.md`; Ruff y las pruebas específicas pasaron.
- Se registró y retiró la configuración HTTP temporal de VS Code; el servidor temporal quedó detenido.
- El resource `adr://lista` expone el catálogo de ADR para que el agente lo lea como contexto; conviene usar `listar_archivos` cuando necesite explorar bajo demanda una carpeta variable del proyecto.
- Las herramientas de lectura llevan `ToolAnnotations(read_only_hint=True)`; `guardar_nota` lleva `destructive_hint=False`, valida el nombre con `^[a-z0-9-]{1,40}$`, limita el texto a 5 000 caracteres y solo crea archivos nuevos en `docs/notas/`.
- Se solicitó confirmación antes de probar `guardar_nota`; tras aprobar el slug `ejemplo` y el texto `vans`, la llamada MCP guardó la nota de prueba.
- Se verificaron las anotaciones mediante MCP HTTP; las pruebas del servidor pasaron (27 aprobadas, 1 omitida) y Ruff pasó.

## Sesión 4 · 13/12/2026
- Se implementó `ventasTec-db` por stdio con SQLite de solo lectura, authorizer, límite de 50 filas, auditoría y timeout de 2 segundos para consultas.
- Se añadieron `productos_por_subcategoria`, `buscar_cliente` vía GET a la API y soporte de enmascaramiento de emails en `consulta_sql`; se mantuvieron `crear_cliente`, el recurso `esquema://ventasTec` y el prompt de análisis.
- Se amplió `scripts/probar_mcp.py` para llamar el servidor db por stdio y se añadieron pruebas unitarias, del cliente MCP en memoria y del producto cartesiano que verifica el timeout.
- Se documentaron las herramientas MCP en `AGENTS.md`; Ruff, pytest y pre-commit pasaron. Resultado final de pruebas: 73 aprobadas y 1 omitida.
- Se confirmó el bloqueo de los intentos `DROP TABLE`, multi-sentencia y `WITH ... DELETE`; se probó el alta de un cliente de demostración y luego se eliminó ese registro.
- Commit: `bc7f83e` — `S4: servidor MCP de base de datos con seguridad en capas y auditoría`.

## Sesión 5 · 13/12/2026
- Instalaciones del entorno: Python 3.14.11, `onnxruntime` 1.32.0, ChromaDB 1.5.9 y el cliente Python `ollama` 0.6.5 en el grupo opcional `rag`.
- Se implementó RAG con ChromaDB: indexación de Python, Markdown y SQL en la colección `codigo`, búsqueda semántica e híbrida con filtro por tipo, evaluación y herramienta MCP `ventasTec-contexto`. Se añadió reindexado incremental mediante el hook `post-commit`; el uso de embeddings Ollama en vivo queda pendiente de instalar y ejecutar su servicio.
- Se corrigieron las búsquedas de cliente en Streamlit para validar y recortar el número de documento antes de llamar a la API; los campos vacíos ya no generan el error HTTP 422.
- Se corrigió el import del helper de búsqueda para que Streamlit cargue la aplicación sin `ModuleNotFoundError`; la pantalla de inicio de sesión volvió a mostrarse.
- Se investigó el error HTTP 500 al confirmar una venta: la base activa no tenía el esquema actual (`ventas.modalidad`). Se aplicó `poetry run alembic upgrade head` y quedó en `0002_sales_workflows`.
- Verificación: 2 pruebas de búsqueda de cliente y 22 pruebas API aprobadas; Ruff pasó y la API respondió HTTP 200.