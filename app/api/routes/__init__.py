from fastapi import APIRouter

from app.api.routes.auth import router as auth_router
from app.api.routes.usuarios import router as usuarios_router
from app.api.routes.empresas import router as empresas_router
from app.api.routes.clientes import router as clientes_router
from app.api.routes.proveedores import router as proveedores_router
from app.api.routes.compras import router as compras_router
from app.api.routes.productos import router as productos_router
from app.api.routes.admin import router as admin_router
from app.api.routes.comprobantes import router as comprobantes_router
from app.api.routes.roles import router as roles_router
from app.api.routes.sucursales import router as sucursales_router
from app.api.routes.series_comprobantes import router as series_comprobantes_router
from app.api.routes.gastos_operativos import router as gastos_operativos_router
from app.api.routes.plan_cuentas import router as plan_cuentas_router
from app.api.routes.cajas import router as cajas_router
from app.api.routes.kardex import router as kardex_router
from app.api.routes.reportes_contables import router as reportes_contables_router
from app.api.routes.reportes_ventas_compras import (
    router as reportes_ventas_compras_router,
)
from app.api.routes.dashboard import router as dashboard_router

api_router = APIRouter()

# Incluir todos los routers con prefijos RESTful
api_router.include_router(auth_router, prefix="/auth")
api_router.include_router(usuarios_router, prefix="/usuarios")
api_router.include_router(empresas_router, prefix="/empresas")
api_router.include_router(clientes_router, prefix="/clientes")
api_router.include_router(proveedores_router, prefix="/proveedores")
api_router.include_router(compras_router, prefix="/compras")
api_router.include_router(productos_router, prefix="/productos")
api_router.include_router(admin_router, prefix="/admin")
api_router.include_router(comprobantes_router, prefix="/comprobantes")
api_router.include_router(roles_router, prefix="/roles")
api_router.include_router(sucursales_router, prefix="/sucursales")
api_router.include_router(series_comprobantes_router, prefix="/series-comprobantes")
api_router.include_router(gastos_operativos_router, prefix="/items-gasto")
api_router.include_router(plan_cuentas_router)
api_router.include_router(cajas_router, prefix="/cajas")
api_router.include_router(kardex_router, prefix="/kardex")
api_router.include_router(reportes_contables_router)
api_router.include_router(reportes_ventas_compras_router, prefix="/reportes")
api_router.include_router(dashboard_router, prefix="/dashboard")

__all__ = ["api_router"]
