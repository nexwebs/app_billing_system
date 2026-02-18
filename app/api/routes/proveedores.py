"""
Endpoints para gestión de Proveedores.
Usa Clean Architecture: Routes -> Use Cases -> Entities
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db, get_current_user
from app.application.use_cases.crear_proveedor import crear_proveedor
from app.repositories import proveedor_repository
from app.schemas import (
    ProveedorCreate,
    ProveedorResponse,
    ProveedorUpdate,
    ProveedorListResponse,
    PaginationParams,
)
from app.infrastructure.database.models import Usuario


router = APIRouter(tags=["Proveedores"])


@router.get("", response_model=List[ProveedorListResponse])
async def list_proveedores(
    empresa_id: str,
    activo: Optional[bool] = None,
    q: Optional[str] = Query(None, description="Texto a buscar en razón social o RUC"),
    tipo_proveedor: Optional[str] = Query(
        None, description="Filtrar por tipo de proveedor"
    ),
    orden: Optional[str] = Query(
        "DESC", description="Orden por created_at: ASC o DESC"
    ),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista todos los proveedores de una empresa.

    Si se proporciona el parámetro `q`, realiza una búsqueda por razón social o RUC.
    Ordenado por created_at (más reciente primero por defecto).
    """
    # Si hay parámetro de búsqueda, usar el método search
    if q:
        proveedores = await proveedor_repository.search(
            db, empresa_id=empresa_id, query_text=q, limit=pagination.limit
        )
        return proveedores

    # Si hay tipo de proveedor, filtrar por ese campo
    if tipo_proveedor:
        proveedores = await proveedor_repository.get_by_empresa(
            db,
            empresa_id=empresa_id,
            skip=(pagination.page - 1) * pagination.limit,
            limit=pagination.limit * 10,
            activo=activo,
            orden=orden,
        )
        proveedores = [p for p in proveedores if p.tipo_proveedor == tipo_proveedor]
        return proveedores[: pagination.limit]

    # Comportamiento normal: listar todos con ordenamiento
    proveedores = await proveedor_repository.get_by_empresa(
        db,
        empresa_id=empresa_id,
        skip=(pagination.page - 1) * pagination.limit,
        limit=pagination.limit,
        activo=activo,
        orden=orden,
    )
    return proveedores


# Endpoint de compatibilidad temporal - usar /proveedores?q=... en su lugar
@router.get(
    "/search", response_model=List[ProveedorListResponse], include_in_schema=False
)
async def search_proveedores(
    empresa_id: str,
    q: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    [DEPRECATED] Busca proveedores por razón social o RUC.
    Usar GET /proveedores?q=texto en su lugar.
    """
    proveedores = await proveedor_repository.search(db, empresa_id, q, limit)
    return proveedores


@router.post("", response_model=ProveedorResponse, status_code=201)
async def create_proveedor_endpoint(
    proveedor_data: ProveedorCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Crea un nuevo proveedor.
    """
    try:
        proveedor = await crear_proveedor(
            db,
            empresa_id=proveedor_data.empresa_id,
            ruc=proveedor_data.numero_documento,  # Usar numero_documento (alias de ruc)
            razon_social=proveedor_data.razon_social,
            codigo=proveedor_data.codigo,
            nombre_comercial=proveedor_data.nombre_comercial,
            direccion=proveedor_data.direccion,
            ubigeo=proveedor_data.ubigeo,
            telefono=proveedor_data.telefono,
            email=proveedor_data.email,
            contacto_nombre=proveedor_data.contacto_nombre,
            contacto_cargo=proveedor_data.contacto_cargo,
            contacto_telefono=proveedor_data.contacto_telefono,
            contacto_email=proveedor_data.contacto_email,
            banco=proveedor_data.banco,
            cuenta_bancaria=proveedor_data.cuenta_bancaria,
            cuenta_interbancaria=proveedor_data.cuenta_interbancaria,
            moneda_preferida=proveedor_data.moneda_preferida,
            dias_credito=proveedor_data.dias_credito,
            limite_credito=float(proveedor_data.limite_credito),
            calificacion=proveedor_data.calificacion,
            tipo_proveedor=proveedor_data.tipo_proveedor,
            observaciones=proveedor_data.observaciones,
        )
        return proveedor
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{proveedor_id}", response_model=ProveedorResponse)
async def get_proveedor(
    proveedor_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene un proveedor por ID.
    """
    proveedor = await proveedor_repository.get(db, proveedor_id)
    if not proveedor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Proveedor no encontrado"
        )
    return proveedor


@router.put("/{proveedor_id}", response_model=ProveedorResponse)
async def update_proveedor(
    proveedor_id: int,
    proveedor_data: ProveedorUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Actualiza un proveedor.
    """
    proveedor = await proveedor_repository.get(db, proveedor_id)
    if not proveedor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Proveedor no encontrado"
        )

    update_data = proveedor_data.model_dump(exclude_unset=True)
    proveedor = await proveedor_repository.update(
        db, db_obj=proveedor, obj_in=update_data
    )
    await db.commit()

    return proveedor


@router.delete("/{proveedor_id}", status_code=204)
async def delete_proveedor(
    proveedor_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Elimina (desactiva) un proveedor.
    """
    proveedor = await proveedor_repository.get(db, proveedor_id)
    if not proveedor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Proveedor no encontrado"
        )

    # Desactivar en lugar de eliminar
    await proveedor_repository.update(db, db_obj=proveedor, obj_in={"activo": False})
    await db.commit()

    return None


@router.patch("/{proveedor_id}/activar", response_model=ProveedorResponse)
async def activar_proveedor(
    proveedor_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Activa un proveedor.
    """
    proveedor = await proveedor_repository.get(db, proveedor_id)
    if not proveedor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Proveedor no encontrado"
        )

    proveedor = await proveedor_repository.update(
        db, db_obj=proveedor, obj_in={"activo": True}
    )
    await db.commit()

    return proveedor


@router.patch("/{proveedor_id}/desactivar", response_model=ProveedorResponse)
async def desactivar_proveedor(
    proveedor_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Desactiva un proveedor.
    """
    proveedor = await proveedor_repository.get(db, proveedor_id)
    if not proveedor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Proveedor no encontrado"
        )

    proveedor = await proveedor_repository.update(
        db, db_obj=proveedor, obj_in={"activo": False}
    )
    await db.commit()

    return proveedor
