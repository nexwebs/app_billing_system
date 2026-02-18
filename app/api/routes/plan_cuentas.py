"""
Router API para Plan de Cuentas Contables (NIIF/PCGR)
Endpoints para gestión del plan de cuentas jerárquico
"""

from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.api.dependencies.database import get_db
from app.api.dependencies.auth import get_current_user
from app.schemas.contables import (
    PlanCuentaCreate,
    PlanCuentaUpdate,
    PlanCuentaResponse,
    PlanCuentaTreeItem,
    PlanCuentaListResponse,
)
from app.infrastructure.database.models import PlanCuenta, Empresa

router = APIRouter(prefix="/plan-cuentas", tags=["Contabilidad - Plan de Cuentas"])


@router.get("", response_model=PlanCuentaListResponse)
async def listar_cuentas(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
    nivel: Optional[int] = Query(None, ge=1, le=9),
    tipo_cuenta: Optional[str] = Query(None),
    es_transaccional: Optional[bool] = Query(None),
    buscar: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
):
    """Listar plan de cuentas con filtros y paginación"""

    empresa_id = current_user.empresa_id

    query = select(PlanCuenta).where(
        and_(PlanCuenta.empresa_id == empresa_id, PlanCuenta.activo == True)
    )

    if nivel:
        query = query.where(PlanCuenta.nivel == nivel)
    if tipo_cuenta:
        query = query.where(PlanCuenta.tipo_cuenta == tipo_cuenta)
    if es_transaccional is not None:
        query = query.where(PlanCuenta.es_transaccional == es_transaccional)
    if buscar:
        query = query.where(PlanCuenta.nombre.ilike(f"%{buscar}%"))

    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = query.order_by(PlanCuenta.codigo)
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    cuentas = result.scalars().all()

    return {
        "items": [PlanCuentaResponse.model_validate(c) for c in cuentas],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size,
    }


@router.get("/arbol")
async def obtener_arbol_cuentas(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
    tipo_cuenta: Optional[str] = Query(None),
    solo_transaccionales: bool = Query(False),
):
    """Obtener árbol jerárquico del plan de cuentas"""

    empresa_id = current_user.empresa_id

    query = select(PlanCuenta).where(
        and_(PlanCuenta.empresa_id == empresa_id, PlanCuenta.activo == True)
    )

    if tipo_cuenta:
        query = query.where(PlanCuenta.tipo_cuenta == tipo_cuenta)
    if solo_transaccionales:
        query = query.where(PlanCuenta.es_transaccional == True)

    query = query.order_by(PlanCuenta.codigo)
    result = await db.execute(query)
    cuentas = result.scalars().all()

    cuentas_dict = {c.codigo: PlanCuentaTreeItem.model_validate(c) for c in cuentas}
    raiz = []

    for cuenta in cuentas:
        if cuenta.codigo_padre:
            padre = cuentas_dict.get(cuenta.codigo_padre)
            if padre:
                padre.hijos.append(cuentas_dict[cuenta.codigo])
        else:
            raiz.append(cuentas_dict[cuenta.codigo])

    return raiz


@router.get("/niveles")
async def obtener_niveles(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Obtener estructura de niveles del plan de cuentas"""

    empresa_id = current_user.empresa_id

    query = (
        select(PlanCuenta.nivel, func.count(PlanCuenta.id))
        .where(and_(PlanCuenta.empresa_id == empresa_id, PlanCuenta.activo == True))
        .group_by(PlanCuenta.nivel)
        .order_by(PlanCuenta.nivel)
    )

    result = await db.execute(query)
    niveles = result.all()

    return {"niveles": [{"nivel": n, "cantidad": c} for n, c in niveles]}


@router.get("/codigo/{codigo}", response_model=PlanCuentaResponse)
async def obtener_por_codigo(
    codigo: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Obtener cuenta por código"""

    empresa_id = current_user.empresa_id

    query = select(PlanCuenta).where(
        and_(PlanCuenta.empresa_id == empresa_id, PlanCuenta.codigo == codigo)
    )
    result = await db.execute(query)
    cuenta = result.scalar_one_or_none()

    if not cuenta:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")

    return PlanCuentaResponse.model_validate(cuenta)


@router.get("/{cuenta_id}", response_model=PlanCuentaResponse)
async def obtener_cuenta(
    cuenta_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Obtener cuenta por ID"""

    empresa_id = current_user.empresa_id

    query = select(PlanCuenta).where(
        and_(PlanCuenta.id == cuenta_id, PlanCuenta.empresa_id == empresa_id)
    )
    result = await db.execute(query)
    cuenta = result.scalar_one_or_none()

    if not cuenta:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")

    return PlanCuentaResponse.model_validate(cuenta)


@router.post("", response_model=PlanCuentaResponse, status_code=201)
async def crear_cuenta(
    data: PlanCuentaCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Crear nueva cuenta contable"""

    empresa_id = current_user.empresa_id
    data.empresa_id = empresa_id

    codigo_query = select(PlanCuenta).where(
        and_(PlanCuenta.empresa_id == empresa_id, PlanCuenta.codigo == data.codigo)
    )
    result = await db.execute(codigo_query)
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Código de cuenta ya existe")

    if data.codigo_padre:
        padre_query = select(PlanCuenta).where(
            and_(
                PlanCuenta.empresa_id == empresa_id,
                PlanCuenta.codigo == data.codigo_padre,
            )
        )
        padre_result = await db.execute(padre_query)
        if not padre_result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Cuenta padre no encontrada")

    cuenta = PlanCuenta(**data.model_dump())
    db.add(cuenta)
    await db.commit()
    await db.refresh(cuenta)

    return PlanCuentaResponse.model_validate(cuenta)


@router.put("/{cuenta_id}", response_model=PlanCuentaResponse)
async def actualizar_cuenta(
    cuenta_id: int,
    data: PlanCuentaUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Actualizar cuenta contable"""

    empresa_id = current_user.empresa_id

    query = select(PlanCuenta).where(
        and_(PlanCuenta.id == cuenta_id, PlanCuenta.empresa_id == empresa_id)
    )
    result = await db.execute(query)
    cuenta = result.scalar_one_or_none()

    if not cuenta:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(cuenta, field, value)

    await db.commit()
    await db.refresh(cuenta)

    return PlanCuentaResponse.model_validate(cuenta)


@router.delete("/{cuenta_id}", status_code=204)
async def eliminar_cuenta(
    cuenta_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Eliminar cuenta (desactivar)"""

    empresa_id = current_user.empresa_id

    query = select(PlanCuenta).where(
        and_(PlanCuenta.id == cuenta_id, PlanCuenta.empresa_id == empresa_id)
    )
    result = await db.execute(query)
    cuenta = result.scalar_one_or_none()

    if not cuenta:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")

    hijos_query = select(PlanCuenta).where(
        and_(
            PlanCuenta.empresa_id == empresa_id,
            PlanCuenta.codigo_padre == cuenta.codigo,
            PlanCuenta.activo == True,
        )
    )
    hijos_result = await db.execute(hijos_query)
    if hijos_result.scalars().first():
        raise HTTPException(
            status_code=400, detail="No se puede eliminar, tiene cuentas hijas activas"
        )

    cuenta.activo = False
    await db.commit()


@router.get("/buscar/tipo/{tipo_cuenta}")
async def buscar_por_tipo(
    tipo_cuenta: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Buscar cuentas por tipo"""

    empresa_id = current_user.empresa_id

    query = (
        select(PlanCuenta)
        .where(
            and_(
                PlanCuenta.empresa_id == empresa_id,
                PlanCuenta.tipo_cuenta == tipo_cuenta.upper(),
                PlanCuenta.activo == True,
            )
        )
        .order_by(PlanCuenta.codigo)
    )

    result = await db.execute(query)
    cuentas = result.scalars().all()

    return {
        "tipo_cuenta": tipo_cuenta.upper(),
        "cuentas": [PlanCuentaResponse.model_validate(c) for c in cuentas],
    }


@router.get("/transaccionales")
async def obtener_cuentas_transaccionales(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
    tipo_cuenta: Optional[str] = Query(None),
):
    """Obtener cuentas transaccionales para asientos"""

    empresa_id = current_user.empresa_id

    query = select(PlanCuenta).where(
        and_(
            PlanCuenta.empresa_id == empresa_id,
            PlanCuenta.es_transaccional == True,
            PlanCuenta.activo == True,
        )
    )

    if tipo_cuenta:
        query = query.where(PlanCuenta.tipo_cuenta == tipo_cuenta.upper())

    query = query.order_by(PlanCuenta.codigo)
    result = await db.execute(query)
    cuentas = result.scalars().all()

    return {
        "cuentas": [
            {
                "codigo": c.codigo,
                "nombre": c.nombre,
                "tipo_cuenta": c.tipo_cuenta,
                "naturaleza": c.naturaleza,
                "requiere_auxiliar": c.requiere_auxiliar,
            }
            for c in cuentas
        ]
    }
