from fastapi import FastAPI

from app.api import (
    auth_router,
    client_router,
    employee_router,
    product_router,
    ubigeo_router,
)
from app.reportes_api import router as reports_router
from app.ventas_api import router as sales_router

app = FastAPI(title="VentasTecDMC API")
app.include_router(auth_router)
app.include_router(employee_router)
app.include_router(client_router)
app.include_router(ubigeo_router)
app.include_router(product_router)
app.include_router(sales_router)
app.include_router(reports_router)
