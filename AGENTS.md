# AGENTS.md

## Qué es el sistema
VentasTecDMC es un sistema de ventas de equipo de cómputo.
Incluye una API FastAPI, una interfaz Streamlit y una base de datos SQLite.

## Comandos
- Instalar dependencias: `poetry install`
- Instalar dependencias de RAG: `poetry install --with rag`
- Pruebas: `poetry run pytest -q`
- Estilo: `poetry run ruff check .`
- Ejecutar scripts Python: `poetry run python ruta/al/script.py`
- Instalar hook Git: `poetry run pre-commit install`
- Validar hook: `poetry run pre-commit run --all-files`

## Arquitectura
- `app/`: aplicación (API FastAPI e interfaz Streamlit).
- `tests/`: pruebas automatizadas.
- `scripts/`: scripts auxiliares.
- `db/`: archivos y recursos de base de datos SQLite.
- `docs/adr/`: registros de decisiones de arquitectura (ADR).

## Herramientas MCP
- `ventasTec-archivos` permite listar archivos y leer texto del proyecto; es de solo lectura y bloquea `.env`, `.git` y `data`.
- Para probarlo sin agente, ejecuta `poetry run python scripts/probar_mcp.py` (usa `http://127.0.0.1:8765/mcp` y lee `AGENTS.md` por defecto).
- `ventasTec-db` admite consultas SQL de solo lectura (`SELECT`/`WITH`) con un máximo de 50 filas y un límite de 2 segundos, y ofrece `productos_por_subcategoria`; publica el esquema en `esquema://ventasTec`; `buscar_cliente` consulta y `crear_cliente` registra mediante la API (requiere `uvicorn` en ejecución); todas las llamadas quedan auditadas en `logs/auditoria.json`.
- `ventasTec-contexto` ofrece `buscar_codigo`, que busca por significado en el código y la documentación; úsalo antes de modificar algo cuando no sepas dónde está.
- Para reindexar el código y la documentación después de cambios, ejecuta `poetry run python rag/indexar.py`.
- Para instalar el hook post-commit que actualiza incrementalmente `.chroma/` al cambiar archivos `.py` o `.md`, ejecuta `poetry run python scripts/instalar_hook.py`. El hook requiere que Ollama esté disponible.
- Para regenerar la configuración MCP del proyecto, ejecuta `poetry run python scripts/configurar_mcp.py`.

## Reglas
- Añade dependencias solo con `poetry add`.
- Para MCP en Python, usa el SDK oficial `mcp[cli]>=2.3,<3` (serie 2.x) e importa `MCPServer` desde `mcp.server`. No uses `mcp.server.fastmcp` ni `FastMCP`, que corresponden a la serie 1.x.
- Ejecuta los scripts Python del proyecto con `poetry run`.
- Usa consultas SQL parametrizadas.
- Cada endpoint debe tener una prueba.
- Antes de confirmar cambios, no eludas el hook de Ruff y corrige sus errores.
- No leas `.env` ni archivos bajo `data/`.
- Mantener `package-mode = false`.
- No documentar comandos de ejecución que todavía no existan.
- Mantener instalado el hook de pre-commit y corregir los errores del Ruff antes de crear un commit; no omitir el hook.

