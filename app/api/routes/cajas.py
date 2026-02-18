"""
Router API para Caja y Bancos
Gestión de flujo de efectivo - Empresa de Servicios
"""

from typing import Optional, List
from uuid import UUID
from datetime import datetime, date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload

from app.api.dependencies.database import get_db
from app.api.dependencies.auth import get_current_user
from app.infrastructure.database.models import (
    Caja,
    MovimientoCaja,
    ArqueoCaja,
    CuentaBancaria,
    MovimientoBancario,
    PlanCuenta,
)

router = APIRouter(tags=["Caja y Bancos"])


@router.get("", response_model=dict)
async def listar_cajas(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
    sucursal_id: Optional[int] = Query(None),
    estado: Optional[str] = Query(None),
    incluir_archivadas: bool = Query(False, description="Incluir cajas archivadas"),
):
    """Listar cajas de la empresa"""

    empresa_id = current_user.empresa_id

    from sqlalchemy.orm import selectinload

    # Por defecto solo mostrar cajas activas, a menos que se solicite incluir archivadas
    if incluir_archivadas:
        query = select(Caja).where(Caja.empresa_id == empresa_id)
    else:
        query = select(Caja).where(
            and_(Caja.empresa_id == empresa_id, Caja.activo == True)
        )

    if sucursal_id:
        query = query.where(Caja.sucursal_id == sucursal_id)
    if estado:
        query = query.where(Caja.estado == estado)

    query = query.order_by(Caja.activo.desc(), Caja.nombre).options(
        selectinload(Caja.plan_cuenta)
    )
    result = await db.execute(query)
    cajas = result.scalars().all()

    return {
        "items": [
            {
                "id": c.id,
                "codigo": c.codigo,
                "nombre": c.nombre,
                "estado": c.estado,
                "saldo_actual": float(c.saldo_actual or 0),
                "saldo_inicial": float(c.saldo_inicial or 0),
                "total_ingresos": float(c.total_ingresos or 0),
                "total_egresos": float(c.total_egresos or 0),
                "moneda": c.moneda,
                "cuenta_contable": c.cuenta_contable,
                "cuenta_contable_nombre": c.plan_cuenta.nombre
                if c.plan_cuenta
                else None,
                "activo": c.activo,
                "archivada": not c.activo,  # Campo adicional para facilitar el frontend
            }
            for c in cajas
        ],
        "total": len(cajas),
    }


@router.get("/estado-diario")
async def estado_diario_cajas(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
    fecha: Optional[date] = Query(None),
):
    """Obtener estado de todas las cajas para una fecha"""

    empresa_id = current_user.empresa_id
    if not fecha:
        fecha = date.today()

    query = select(Caja).where(and_(Caja.empresa_id == empresa_id, Caja.activo == True))
    result = await db.execute(query)
    cajas = result.scalars().all()

    estado = []
    for caja in cajas:
        estado.append(
            {
                "caja_id": caja.id,
                "codigo": caja.codigo,
                "nombre": caja.nombre,
                "saldo_actual": float(caja.saldo_actual or 0),
            }
        )

    return {"fecha": str(fecha), "cajas": estado}


@router.get("/{caja_id}", response_model=dict)
async def obtener_caja(
    caja_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Obtener caja por ID"""

    empresa_id = current_user.empresa_id

    query = select(Caja).where(and_(Caja.id == caja_id, Caja.empresa_id == empresa_id))
    result = await db.execute(query)
    caja = result.scalar_one_or_none()

    if not caja:
        raise HTTPException(status_code=404, detail="Caja no encontrada")

    return {
        "id": caja.id,
        "codigo": caja.codigo,
        "nombre": caja.nombre,
        "estado": caja.estado,
        "saldo_inicial": float(caja.saldo_inicial or 0),
        "saldo_actual": float(caja.saldo_actual or 0),
        "moneda": caja.moneda,
    }


@router.post("", status_code=201)
async def crear_caja(
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Crear nueva caja"""

    empresa_id = current_user.empresa_id
    cuenta_contable = data.get("cuenta_contable")

    # Validar que la cuenta contable exista y sea transaccional
    if cuenta_contable:
        cuenta_query = select(PlanCuenta).where(
            and_(
                PlanCuenta.empresa_id == empresa_id,
                PlanCuenta.codigo == cuenta_contable,
                PlanCuenta.activo == True,
            )
        )
        cuenta_result = await db.execute(cuenta_query)
        cuenta = cuenta_result.scalar_one_or_none()

        if not cuenta:
            raise HTTPException(
                status_code=400,
                detail=f"La cuenta contable '{cuenta_contable}' no existe en el plan de cuentas",
            )

        if not cuenta.es_transaccional:
            raise HTTPException(
                status_code=400,
                detail=f"La cuenta '{cuenta_contable}' no es una cuenta transaccional. Solo se permiten cuentas de nivel 3+",
            )

    caja = Caja(
        empresa_id=empresa_id,
        sucursal_id=data["sucursal_id"],
        codigo=data["codigo"],
        nombre=data["nombre"],
        moneda=data.get("moneda", "PEN"),
        saldo_inicial=data.get("saldo_inicial", 0),
        saldo_actual=data.get("saldo_inicial", 0),
        estado="CERRADA",
        cuenta_contable=cuenta_contable,
    )

    db.add(caja)
    await db.commit()
    await db.refresh(caja)

    return {"message": "Caja creada", "id": caja.id}


@router.post("/{caja_id}/aperturar")
async def aperturar_caja(
    caja_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Aperturar caja"""

    empresa_id = current_user.empresa_id

    query = select(Caja).where(and_(Caja.id == caja_id, Caja.empresa_id == empresa_id))
    result = await db.execute(query)
    caja = result.scalar_one_or_none()

    if not caja:
        raise HTTPException(status_code=404, detail="Caja no encontrada")

    if caja.estado == "ABIERTA":
        raise HTTPException(status_code=400, detail="La caja ya está aperturada")

    caja.estado = "ABIERTA"
    caja.fecha_apertura = datetime.now()
    caja.saldo_actual = caja.saldo_inicial

    await db.commit()

    return {"message": "Caja aperturada", "saldo_inicial": float(caja.saldo_inicial)}


@router.post("/{caja_id}/cerrar")
async def cerrar_caja(
    caja_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Cerrar caja"""

    empresa_id = current_user.empresa_id

    query = select(Caja).where(and_(Caja.id == caja_id, Caja.empresa_id == empresa_id))
    result = await db.execute(query)
    caja = result.scalar_one_or_none()

    if not caja:
        raise HTTPException(status_code=404, detail="Caja no encontrada")

    if caja.estado == "CERRADA":
        raise HTTPException(status_code=400, detail="La caja ya está cerrada")

    caja.estado = "CERRADA"
    caja.fecha_cierre = datetime.now()
    caja.saldo_inicial = caja.saldo_actual

    await db.commit()

    return {"message": "Caja cerrada", "saldo_final": float(caja.saldo_actual)}


@router.get("/{caja_id}/movimientos", response_model=dict)
async def listar_movimientos_caja(
    caja_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
    fecha_desde: Optional[date] = Query(None),
    fecha_hasta: Optional[date] = Query(None),
    tipo: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
):
    """Listar movimientos de una caja"""

    empresa_id = current_user.empresa_id

    query = select(MovimientoCaja).where(MovimientoCaja.caja_id == caja_id)

    if fecha_desde:
        query = query.where(func.date(MovimientoCaja.fecha_hora) >= fecha_desde)
    if fecha_hasta:
        query = query.where(func.date(MovimientoCaja.fecha_hora) <= fecha_hasta)
    if tipo:
        query = query.where(MovimientoCaja.tipo_movimiento == tipo.upper())

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    query = query.order_by(MovimientoCaja.fecha_hora.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    movimientos = result.scalars().all()

    return {
        "items": [
            {
                "id": m.id,
                "fecha": m.fecha_hora.isoformat() if m.fecha_hora else None,
                "tipo_movimiento": m.tipo_movimiento,
                "concepto": m.concepto,
                "monto": float(m.monto),
                "saldo_actual": float(m.saldo_actual),
                "categoria_movimiento": m.categoria_movimiento,
                "venta_id": m.venta_id,
                "compra_id": m.compra_id,
            }
            for m in movimientos
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/{caja_id}/movimientos", response_model=dict)
async def registrar_movimiento_caja(
    caja_id: int,
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Registrar movimiento de caja (INGRESO/EGRESO)"""

    empresa_id = current_user.empresa_id

    query = select(Caja).where(and_(Caja.id == caja_id, Caja.empresa_id == empresa_id))
    result = await db.execute(query)
    caja = result.scalar_one_or_none()

    if not caja:
        raise HTTPException(status_code=404, detail="Caja no encontrada")

    if caja.estado == "CERRADA":
        raise HTTPException(status_code=400, detail="Caja cerrada")

    saldo_anterior = float(caja.saldo_actual or 0)
    monto = float(data["monto"])

    if data["tipo_movimiento"] == "EGRESO" and monto > saldo_anterior:
        raise HTTPException(status_code=400, detail="Saldo insuficiente")

    saldo_nuevo = (
        saldo_anterior + monto
        if data["tipo_movimiento"] == "INGRESO"
        else saldo_anterior - monto
    )

    movimiento = MovimientoCaja(
        caja_id=caja_id,
        tipo_movimiento=data["tipo_movimiento"],
        concepto=data["concepto"],
        monto=monto,
        saldo_anterior=saldo_anterior,
        saldo_actual=saldo_nuevo,
        fecha_hora=datetime.now(),
    )

    caja.saldo_actual = saldo_nuevo

    db.add(movimiento)
    await db.commit()
    await db.refresh(movimiento)

    return {
        "message": "Movimiento registrado",
        "saldo_anterior": saldo_anterior,
        "saldo_actual": saldo_nuevo,
    }


@router.get("/bancos/lista", response_model=dict)
async def listar_cuentas_bancarias(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Listar cuentas bancarias"""

    empresa_id = current_user.empresa_id

    query = (
        select(CuentaBancaria)
        .where(
            and_(CuentaBancaria.empresa_id == empresa_id, CuentaBancaria.activo == True)
        )
        .order_by(CuentaBancaria.banco)
    )

    result = await db.execute(query)
    cuentas = result.scalars().all()

    return {
        "items": [
            {
                "id": c.id,
                "banco": c.banco,
                "numero_cuenta": c.numero_cuenta,
                "cci": c.cci,
                "tipo_cuenta": c.tipo_cuenta,
                "moneda": c.moneda,
                "saldo": float(c.saldo or 0),
            }
            for c in cuentas
        ]
    }


@router.post("/{caja_id}/archivar")
async def archivar_caja(
    caja_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Archivar (soft delete) una caja.
    La caja ya no aparecerá en la lista principal pero sus transacciones históricas se mantienen.
    """
    empresa_id = current_user.empresa_id

    query = select(Caja).where(and_(Caja.id == caja_id, Caja.empresa_id == empresa_id))
    result = await db.execute(query)
    caja = result.scalar_one_or_none()

    if not caja:
        raise HTTPException(status_code=404, detail="Caja no encontrada")

    if not caja.activo:
        raise HTTPException(status_code=400, detail="La caja ya está archivada")

    # Verificar que la caja esté cerrada antes de archivar
    if caja.estado == "ABIERTA":
        raise HTTPException(
            status_code=400,
            detail="No se puede archivar una caja abierta. Cierre la caja primero.",
        )

    # Soft delete - marcar como inactiva
    caja.activo = False
    caja.updated_at = datetime.now()

    await db.commit()

    return {
        "message": "Caja archivada exitosamente",
        "caja_id": caja.id,
        "nombre": caja.nombre,
        "archivada": True,
    }


@router.post("/{caja_id}/desarchivar")
async def desarchivar_caja(
    caja_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Restaurar una caja archivada.
    La caja volverá a aparecer en la lista principal.
    """
    empresa_id = current_user.empresa_id

    query = select(Caja).where(and_(Caja.id == caja_id, Caja.empresa_id == empresa_id))
    result = await db.execute(query)
    caja = result.scalar_one_or_none()

    if not caja:
        raise HTTPException(status_code=404, detail="Caja no encontrada")

    if caja.activo:
        raise HTTPException(status_code=400, detail="La caja no está archivada")

    # Restaurar - marcar como activa
    caja.activo = True
    caja.updated_at = datetime.now()

    await db.commit()

    return {
        "message": "Caja restaurada exitosamente",
        "caja_id": caja.id,
        "nombre": caja.nombre,
        "archivada": False,
    }
