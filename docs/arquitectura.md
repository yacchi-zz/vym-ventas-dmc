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
