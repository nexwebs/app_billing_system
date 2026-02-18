"""
Router para reportes de ventas y compras
"""

from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from uuid import UUID

from app.api.dependencies import get_db, get_current_user
from app.infrastructure.database.models import Usuario
from app.services.reportes_ventas_compras_service import ReportesVentasComprasService

router = APIRouter(tags=["Reportes"])


@router.get("/ventas")
async def reporte_ventas(
    fecha_desde: Optional[date] = Query(None, description="Fecha inicial (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(None, description="Fecha final (YYYY-MM-DD)"),
    sucursal_id: Optional[int] = Query(None, description="ID de sucursal"),
    caja_id: Optional[int] = Query(None, description="ID de caja"),
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(100, ge=1, le=1000, description="Registros por página"),
    db=Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Reporte detallado de ventas con información de:
    - Cliente (documento, nombre, contacto)
    - Caja utilizada
    - Productos vendidos
    - Montos (subtotal, IGV, total)
    - Forma de pago

    Filtros disponibles:
    - Rango de fechas
    - Sucursal
    - Caja
    """
    try:
        resultado = await ReportesVentasComprasService.reporte_ventas(
            db=db,
            empresa_id=current_user.empresa_id,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            sucursal_id=sucursal_id,
            caja_id=caja_id,
            page=page,
            limit=limit,
        )

        if not resultado.get("success"):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=resultado.get("error", "Error generando reporte"),
            )

        return resultado

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generando reporte de ventas: {str(e)}",
        )


@router.get("/compras")
async def reporte_compras(
    fecha_desde: Optional[date] = Query(None, description="Fecha inicial (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(None, description="Fecha final (YYYY-MM-DD)"),
    sucursal_id: Optional[int] = Query(None, description="ID de sucursal"),
    caja_id: Optional[int] = Query(None, description="ID de caja"),
    page: int = Query(1, ge=1, description="Número de página"),
    limit: int = Query(100, ge=1, le=1000, description="Registros por página"),
    db=Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Reporte detallado de compras con información de:
    - Proveedor (documento, razón social, contacto)
    - Caja utilizada
    - Productos comprados
    - Montos (gravado, IGV, total)
    - Forma de pago

    Filtros disponibles:
    - Rango de fechas
    - Sucursal
    - Caja
    """
    try:
        resultado = await ReportesVentasComprasService.reporte_compras(
            db=db,
            empresa_id=current_user.empresa_id,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            sucursal_id=sucursal_id,
            caja_id=caja_id,
            page=page,
            limit=limit,
        )

        if not resultado.get("success"):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=resultado.get("error", "Error generando reporte"),
            )

        return resultado

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generando reporte de compras: {str(e)}",
        )


@router.get("/ventas/exportar")
async def exportar_reporte_ventas(
    fecha_desde: Optional[date] = Query(None, description="Fecha inicial"),
    fecha_hasta: Optional[date] = Query(None, description="Fecha final"),
    formato: str = Query("excel", description="Formato: excel, csv, pdf"),
    db=Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Exporta reporte de ventas a Excel/CSV/PDF
    """
    # TODO: Implementar exportación
    return {"message": "Funcionalidad en desarrollo", "formato": formato}


@router.get("/compras/exportar")
async def exportar_reporte_compras(
    fecha_desde: Optional[date] = Query(None, description="Fecha inicial"),
    fecha_hasta: Optional[date] = Query(None, description="Fecha final"),
    formato: str = Query("excel", description="Formato: excel, csv, pdf"),
    db=Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Exporta reporte de compras a Excel/CSV/PDF
    """
    # TODO: Implementar exportación
    return {"message": "Funcionalidad en desarrollo", "formato": formato}
