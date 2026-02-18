"""
API Routes para Items de Gasto
Gestion de gastos operativos separados de productos (NIIF)
"""

from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.api.dependencies import get_db, get_current_user
from app.infrastructure.database.models import ItemGasto, Usuario
from app.schemas.all_schemas import ItemGastoCreate, ItemGastoResponse, ItemGastoUpdate

router = APIRouter(tags=["Gastos Operativos"])


@router.get("")
async def listar_items_gasto(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
    categoria: Optional[str] = Query(None),
    activo: Optional[bool] = Query(True),
    q: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    """Lista los items de gasto de la empresa del usuario."""

    empresa_id = current_user.empresa_id
    offset = (page - 1) * limit

    query = select(ItemGasto).where(ItemGasto.empresa_id == empresa_id)

    if activo is not None:
        query = query.where(ItemGasto.activo == activo)

    if categoria:
        query = query.where(ItemGasto.categoria_gasto == categoria)

    if q:
        query = query.where(ItemGasto.descripcion.ilike(f"%{q}%"))

    query = query.order_by(ItemGasto.created_at.desc())

    result = await db.execute(query.offset(offset).limit(limit))
    items = result.scalars().all()

    count_query = (
        select(func.count())
        .select_from(ItemGasto)
        .where(ItemGasto.empresa_id == empresa_id)
    )
    if activo is not None:
        count_query = count_query.where(ItemGasto.activo == activo)
    if categoria:
        count_query = count_query.where(ItemGasto.categoria_gasto == categoria)
    if q:
        count_query = count_query.where(ItemGasto.descripcion.ilike(f"%{q}%"))

    total = (await db.execute(count_query)).scalar() or 0

    return {
        "data": [
            {
                "id": item.id,
                "codigo": item.codigo,
                "descripcion": item.descripcion,
                "categoria_gasto": item.categoria_gasto,
                "cuenta_contable": item.cuenta_contable,
                "centro_costo": item.centro_costo,
                "precio_estimado": float(item.precio_estimado)
                if item.precio_estimado
                else 0,
                "activo": item.activo,
            }
            for item in items
        ],
        "total": total,
        "page": page,
        "page_size": limit,
    }


@router.post("")
async def crear_item_gasto(
    item_data: ItemGastoCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Crea un nuevo item de gasto."""

    empresa_id = current_user.empresa_id

    existing = await db.execute(
        select(ItemGasto).where(
            ItemGasto.empresa_id == empresa_id,
            ItemGasto.codigo == item_data.codigo,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=400, detail=f"Ya existe item con código {item_data.codigo}"
        )

    nuevo_item = ItemGasto(
        empresa_id=empresa_id,
        codigo=item_data.codigo,
        descripcion=item_data.descripcion,
        descripcion_corta=item_data.descripcion_corta,
        categoria_gasto=item_data.categoria_gasto,
        cuenta_contable=item_data.cuenta_contable,
        centro_costo=item_data.centro_costo,
        precio_estimado=item_data.precio_estimado,
        codigo_afectacion_igv=item_data.codigo_afectacion_igv or "10",
        unidad_medida=item_data.unidad_medida or "NIU",
        observaciones=item_data.observaciones,
        activo=True,
    )

    db.add(nuevo_item)
    await db.commit()
    await db.refresh(nuevo_item)

    return {
        "id": nuevo_item.id,
        "codigo": nuevo_item.codigo,
        "descripcion": nuevo_item.descripcion,
        "categoria_gasto": nuevo_item.categoria_gasto,
        "cuenta_contable": nuevo_item.cuenta_contable,
    }


@router.get("/{item_id}")
async def obtener_item_gasto(
    item_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Obtiene un item de gasto por ID."""

    empresa_id = current_user.empresa_id

    result = await db.execute(
        select(ItemGasto).where(
            ItemGasto.id == item_id, ItemGasto.empresa_id == empresa_id
        )
    )
    item = result.scalar_one_or_none()

    if not item:
        raise HTTPException(status_code=404, detail="Item de gasto no encontrado")

    return {
        "id": item.id,
        "codigo": item.codigo,
        "descripcion": item.descripcion,
        "categoria_gasto": item.categoria_gasto,
        "cuenta_contable": item.cuenta_contable,
        "centro_costo": item.centro_costo,
        "precio_estimado": float(item.precio_estimado) if item.precio_estimado else 0,
        "activo": item.activo,
    }


@router.put("/{item_id}")
async def actualizar_item_gasto(
    item_id: int,
    item_data: ItemGastoUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Actualiza un item de gasto."""

    empresa_id = current_user.empresa_id

    result = await db.execute(
        select(ItemGasto).where(
            ItemGasto.id == item_id, ItemGasto.empresa_id == empresa_id
        )
    )
    item = result.scalar_one_or_none()

    if not item:
        raise HTTPException(status_code=404, detail="Item de gasto no encontrado")

    update_data = item_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(item, field, value)

    await db.commit()
    await db.refresh(item)

    return {
        "id": item.id,
        "codigo": item.codigo,
        "descripcion": item.descripcion,
        "categoria_gasto": item.categoria_gasto,
    }


@router.delete("/{item_id}")
async def eliminar_item_gasto(
    item_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Elimina (desactiva) un item de gasto."""

    empresa_id = current_user.empresa_id

    result = await db.execute(
        select(ItemGasto).where(
            ItemGasto.id == item_id, ItemGasto.empresa_id == empresa_id
        )
    )
    item = result.scalar_one_or_none()

    if not item:
        raise HTTPException(status_code=404, detail="Item de gasto no encontrado")

    item.activo = False
    await db.commit()

    return {"message": "Item de gasto desactivado"}


@router.get("/categorias/listado")
async def listar_categorias_gasto():
    """Lista las categorías de gasto disponibles."""
    return {
        "categorias": [
            {"codigo": "GASTOS_ADMINISTRATIVOS", "nombre": "Gastos Administrativos"},
            {"codigo": "GASTOS_VENTAS", "nombre": "Gastos de Ventas"},
            {"codigo": "GASTOS_OPERACION", "nombre": "Gastos de Operación"},
            {"codigo": "OTROS_GASTOS", "nombre": "Otros Gastos"},
        ]
    }
