# ADR 0001: Stack tecnológico

## Estado
Propuesto

## Fecha
2026-12-06

## Contexto
El equipo conoce Python. Cada alumno debe ejecutar el sistema en su laptop sin Docker, y los agentes de IA deben poder leer, probar y modificar el código con facilidad.

## Decisión
Usar Python 3.11+, Poetry, FastAPI con Pydantic, SQLite, Streamlit, pytest y ruff.

## Consecuencias (+/−)
- (+) Stack Python conocido, instalación local sencilla y componentes accesibles para desarrollo asistido por IA.
- (+) SQLite evita requerir un servidor de base de datos en cada laptop.
- (−) SQLite tiene límites de concurrencia; API y pantalla separadas requieren integrar más componentes que una solución todo en uno.

## Alternativas consideradas
- **Django:** incluye ORM y administración integrados, pero añade convenciones y no cubre directamente la pantalla Streamlit propuesta.
- **PostgreSQL:** ofrece mejor concurrencia y escalabilidad, pero requiere instalar y administrar un servidor en cada laptop sin Docker.
