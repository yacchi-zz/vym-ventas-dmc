# Bitácora de evidencias · Vans Yacchi Mendez   

## Sesión 1 · 06/12/2026
- Captura: `poetry run python --version` y `poetry env info --path`
- Captura: el agente responde el comando de pruebas
- Captura: diagrama de contenedores renderizado
- Error que tuve y cómo lo resolví:
- Qué corregí de lo que propuso el agente:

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