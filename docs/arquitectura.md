# Arquitectura de VentasTecDMC

## Contexto C4

```mermaid
flowchart LR
    Cliente["Cliente de la tienda"]
    Dev["Desarrollador"]
    Agente["Agente IA"]
    Sistema["VentasTecDMC<br/>Sistema de ventas"]

    Cliente -->|"consulta y compra"| Sistema
    Dev -->|"desarrolla y prueba"| Sistema
    Agente -->|"lee, prueba y modifica"| Sistema
```

## Contenedores C4

```mermaid
flowchart LR
    subgraph Sistema["VentasTecDMC"]
    
        Streamlit["Pantalla Streamlit"]
        subgraph API["API FastAPI"]
            Catalogo["Contexto catálogo"]
            Pedidos["Contexto pedidos"]
        end
        SQLite[("SQLite")]

        Streamlit -->|"HTTP"| API
        Catalogo --> SQLite
        Pedidos --> SQLite
    end

    Agente["Agente IA"]
    MCP["Servidores MCP"]

    Agente -->|"escrituras"| API
    Agente -->|"consultas"| MCP
    MCP -->|"solo lectura"| SQLite
```

## Componentes de la API (nivel 3)

Vista propuesta; estos componentes aún no están implementados en `app/`.

```mermaid
flowchart LR
    Clientes["Streamlit / agente IA"]

    subgraph API["API FastAPI"]
        RouterCatalogo["Router catálogo"]
        RouterPedidos["Router pedidos"]
        Modelos["Modelos Pydantic<br/>solicitud y respuesta"]
        Datos["Acceso a datos"]

        RouterCatalogo -->|"valida y serializa"| Modelos
        RouterPedidos -->|"valida y serializa"| Modelos
        RouterCatalogo -->|"consulta"| Datos
        RouterPedidos -->|"consulta"| Datos
    end

    SQLite[("SQLite")]

    Clientes -->|"HTTP"| RouterCatalogo
    Clientes -->|"HTTP"| RouterPedidos
    Datos -->|"SQL parametrizado"| SQLite
    SQLite -->|"resultados"| Datos
```
