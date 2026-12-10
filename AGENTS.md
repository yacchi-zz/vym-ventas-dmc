# AGENTS.md

## Qué es el sistema
VentasTecDMC es un sistema de ventas de equipo de cómputo.
Incluye una API FastAPI, una interfaz Streamlit y una base de datos SQLite.

## Comandos
- Instalar dependencias: `poetry install`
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

## Reglas
- Añade dependencias solo con `poetry add`.
- Ejecuta los scripts Python del proyecto con `poetry run`.
- Usa consultas SQL parametrizadas.
- Cada endpoint debe tener una prueba.
- Antes de confirmar cambios, no eludas el hook de Ruff y corrige sus errores.
- No leas `.env` ni archivos bajo `data/`.
- Mantener `package-mode = false`.
- No documentar comandos de ejecución que todavía no existan.
- Mantener instalado el hook de pre-commit y corregir los errores del Ruff antes de crear un commit; no omitir el hook.

