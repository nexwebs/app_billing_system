"""
Router API para Kardex - Empresa de Servicios
Movimientos de servicios/proyectos (no inventario físico)
"""

from typing import Optional, List
from uuid import UUID
from datetime import date, datetime
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.api.dependencies.database import get_db
from app.api.dependencies.auth import get_current_user
from app.infrastructure.database.models import Kardex

router = APIRouter(prefix="/kardex", tags=["Kardex - Servicios"])


@router.get("", response_model=dict)
async def listar_movimientos_kardex(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
    tipo_movimiento: Optional[str] = Query(None),
    fecha_desde: Optional[date] = Query(None),
    fecha_hasta: Optional[date] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
):
    """Listar movimientos de kardex"""

    empresa_id = current_user.empresa_id

    query = select(Kardex).where(Kardex.empresa_id == empresa_id)

    if tipo_movimiento:
        query = query.where(Kardex.tipo_movimiento == tipo_movimiento.upper())
    if fecha_desde:
        query = query.where(func.date(Kardex.fecha) >= fecha_desde)
    if fecha_hasta:
        query = query.where(func.date(Kardex.fecha) <= fecha_hasta)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    query = query.order_by(Kardex.fecha.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    movimientos = result.scalars().all()

    return {
        "items": [
            {
                "id": m.id,
                "fecha": m.fecha.isoformat() if m.fecha else None,
                "tipo_movimiento": m.tipo_movimiento,
                "descripcion": m.descripcion,
                "cantidad": float(m.cantidad) if m.cantidad else 0,
                "total": float(m.total) if m.total else 0,
            }
            for m in movimientos
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/resumen-periodo")
async def resumen_kardex_periodo(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
    anio: int = Query(..., ge=2020, le=2100),
    mes: int = Query(..., ge=1, le=12),
):
    """Resumen de movimientos por período"""

    empresa_id = current_user.empresa_id

    query = (
        select(
            Kardex.tipo_movimiento,
            func.count(Kardex.id),
            func.sum(Kardex.cantidad),
            func.sum(Kardex.total),
        )
        .where(
            and_(
                Kardex.empresa_id == empresa_id,
                func.extract("year", Kardex.fecha) == anio,
                func.extract("month", Kardex.fecha) == mes,
            )
        )
        .group_by(Kardex.tipo_movimiento)
    )

    result = await db.execute(query)
    resumen = result.all()

    return {
        "periodo": f"{anio}-{mes:02d}",
        "resumen": [
            {"tipo": r[0], "movimientos": r[1], "monto": float(r[3] or 0)}
            for r in resumen
        ],
    }


@router.post("", status_code=201)
async def registrar_movimiento_kardex(
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Registrar movimiento de kardex"""

    empresa_id = current_user.empresa_id

    kardex = Kardex(
        empresa_id=empresa_id,
        tipo_movimiento=data["tipo_movimiento"],
        descripcion=data["descripcion"],
        cantidad=data.get("cantidad", 0),
        total=data.get("total", 0),
        referencia=data.get("referencia"),
        fecha_hora=datetime.now(),
    )

    db.add(kardex)
    await db.commit()
    await db.refresh(kardex)

    return {"message": "Movimiento registrado", "id": kardex.id}
