"""
Router para reportes contables
Balance General, Libro Mayor, Estado de Resultados
"""

from datetime import date, datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db, get_current_user
from app.infrastructure.database.models import Usuario
from app.services.reportes_contables_service import ReportesContablesService

router = APIRouter(prefix="/reportes-contables", tags=["reportes-contables"])


@router.get("/balance-general")
async def obtener_balance_general(
    fecha_corte: Optional[date] = Query(
        None, description="Fecha de corte para el balance"
    ),
    db=Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Genera el Balance General (Estado de Situación Financiera)

    Muestra:
    - ACTIVO: Efectivo, cuentas por cobrar, inventarios, bienes
    - PASIVO: Cuentas por pagar, obligaciones tributarias
    - PATRIMONIO: Capital, resultados acumulados

    La suma de ACTIVO debe ser igual a PASIVO + PATRIMONIO
    """
    try:
        resultado = await ReportesContablesService.generar_balance_general(
            db=db, empresa_id=current_user.empresa_id, fecha_corte=fecha_corte
        )

        if not resultado.get("success"):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=resultado.get("error", "Error generando balance general"),
            )

        return resultado

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generando balance general: {str(e)}",
        )


@router.get("/libro-mayor/{cuenta_codigo}")
async def obtener_libro_mayor(
    cuenta_codigo: str,
    fecha_desde: Optional[date] = Query(None, description="Fecha inicial"),
    fecha_hasta: Optional[date] = Query(None, description="Fecha final"),
    db=Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Genera el Libro Mayor (Mayor de una cuenta específica)

    Muestra todos los movimientos de una cuenta contable específica
    en un rango de fechas, con saldo inicial y final.
    """
    try:
        resultado = await ReportesContablesService.generar_libro_mayor(
            db=db,
            empresa_id=current_user.empresa_id,
            cuenta_codigo=cuenta_codigo,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
        )

        if not resultado.get("success"):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=resultado.get("error", "Error generando libro mayor"),
            )

        return resultado

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generando libro mayor: {str(e)}",
        )


@router.get("/resumen")
async def obtener_resumen_contable(
    db=Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene un resumen contable rápido

    - Total de asientos del período
    - Total de movimientos por tipo
    - Saldos principales
    """
    from sqlalchemy import select, func
    from app.infrastructure.database.models import (
        AsientoContable,
        AsientoLinea,
        PeriodoContable,
    )

    try:
        # Obtener período activo
        periodo_result = await db.execute(
            select(PeriodoContable).where(
                PeriodoContable.empresa_id == current_user.empresa_id,
                PeriodoContable.estado == "ABIERTO",
            )
        )
        periodo = periodo_result.scalar_one_or_none()

        if not periodo:
            return {"success": False, "error": "No hay período contable abierto"}

        # Contar asientos
        asientos_count = await db.execute(
            select(func.count(AsientoContable.id)).where(
                AsientoContable.empresa_id == current_user.empresa_id,
                AsientoContable.periodo_id == periodo.id,
            )
        )
        total_asientos = asientos_count.scalar()

        # Sumar movimientos
        movimientos = await db.execute(
            select(func.sum(AsientoLinea.debe), func.sum(AsientoLinea.haber))
            .join(AsientoContable, AsientoLinea.asiento_id == AsientoContable.id)
            .where(
                AsientoContable.empresa_id == current_user.empresa_id,
                AsientoContable.periodo_id == periodo.id,
                AsientoContable.estado == "APROBADO",
            )
        )
        total_debe, total_haber = movimientos.fetchone()

        return {
            "success": True,
            "periodo": {
                "id": periodo.id,
                "anio": periodo.anio,
                "mes": periodo.mes,
                "fecha_inicio": periodo.fecha_inicio.isoformat(),
                "fecha_fin": periodo.fecha_fin.isoformat(),
            },
            "resumen": {
                "total_asientos": total_asientos,
                "total_debe": float(total_debe) if total_debe else 0,
                "total_haber": float(total_haber) if total_haber else 0,
                "diferencia": float(total_debe - total_haber)
                if total_debe and total_haber
                else 0,
            },
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error obteniendo resumen: {str(e)}",
        )
