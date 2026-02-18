"""
Endpoints para gestión de Empresas.
Usa Clean Architecture: Routes -> Use Cases -> Entities
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.api.dependencies import get_db, get_current_user
from app.application.use_cases.crear_empresa import crear_empresa
from app.repositories import empresa_repository
from app.schemas import (
    EmpresaCreate,
    EmpresaResponse,
    EmpresaUpdate,
    EmpresaListResponse,
    PaginationParams,
)
from app.infrastructure.database.models import Usuario


router = APIRouter(tags=["Empresas"])


@router.get("", response_model=dict)
async def list_empresas(
    ruc: Optional[str] = Query(None, description="Buscar por RUC exacto"),
    id: Optional[str] = Query(None, description="Buscar por UUID de empresa"),
    q: Optional[str] = Query(None, description="Buscar por RUC o razón social"),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista todas las empresas activas con paginación.

    Filtros disponibles:
    - `ruc`: Buscar empresa por RUC exacto
    - `id`: Buscar empresa por UUID exacto
    - `q`: Buscar por RUC o razón social (búsqueda parcial)
    """
    empresas = []
    total = 0

    # Búsqueda por UUID exacto
    if id:
        try:
            empresa_uuid = UUID(id)
            empresa = await empresa_repository.get(db, empresa_uuid)
            if empresa:
                empresas = [empresa]
                total = 1
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El ID '{id}' no es un UUID válido",
            )

    # Búsqueda por RUC exacto
    elif ruc:
        empresa = await empresa_repository.get_by_ruc(db, ruc=ruc)
        if empresa:
            empresas = [empresa]
            total = 1

    # Búsqueda por texto
    elif q:
        empresas = await empresa_repository.search(
            db,
            query_text=q,
            skip=(pagination.page - 1) * pagination.limit,
            limit=pagination.limit,
        )
        # Para búsquedas por texto, estimamos el total
        total = len(empresas)

    # Listado normal
    else:
        empresas = await empresa_repository.get_active(
            db,
            skip=(pagination.page - 1) * pagination.limit,
            limit=pagination.limit,
        )
        # Contar total de empresas activas
        from sqlalchemy import func, select
        from app.infrastructure.database.models import Empresa

        count_result = await db.execute(
            select(func.count()).select_from(Empresa).where(Empresa.activo == True)
        )
        total = count_result.scalar() or 0

    # Convertir objetos SQLAlchemy a diccionarios para evitar errores de serialización
    # Mapear direccion_fiscal a direccion para compatibilidad con el frontend
    empresas_serializadas = [
        {
            "id": str(e.id),
            "ruc": e.ruc,
            "razon_social": e.razon_social,
            "nombre_comercial": e.nombre_comercial,
            "direccion": e.direccion_fiscal,
            "direccion_fiscal": e.direccion_fiscal,
            "ubigeo": e.ubigeo,
            "departamento": e.departamento,
            "provincia": e.provincia,
            "distrito": e.distrito,
            "urbanizacion": e.urbanizacion,
            "telefono": e.telefono,
            "email": e.email,
            "web": e.web,
            "logo_url": e.logo_url,
            "usuario_sol": e.usuario_sol,
            "regimen_sunat": e.regimen_sunat,
            "representante_legal": e.representante_legal,
            "tipo_contribuyente": e.tipo_contribuyente,
            "estado_contribuyente": e.estado_contribuyente,
            "condicion_contribuyente": e.condicion_contribuyente,
            "sistema_emision": e.sistema_emision,
            "agente_retencion": e.agente_retencion,
            "agente_percepcion": e.agente_percepcion,
            "buen_contribuyente": e.buen_contribuyente,
            "fecha_inicio_actividades": e.fecha_inicio_actividades.isoformat()
            if e.fecha_inicio_actividades
            else None,
            "activo": e.activo,
            "created_at": e.created_at.isoformat() if e.created_at else None,
            "updated_at": e.updated_at.isoformat() if e.updated_at else None,
        }
        for e in empresas
    ]

    return {
        "items": empresas_serializadas,
        "total": total,
        "page": pagination.page,
        "limit": pagination.limit,
        "pages": (total + pagination.limit - 1) // pagination.limit if total > 0 else 1,
    }


@router.post("", response_model=EmpresaResponse, status_code=201)
async def create_empresa_endpoint(
    empresa_data: EmpresaCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Crea una nueva empresa.
    """
    try:
        empresa = await crear_empresa(
            db,
            ruc=empresa_data.ruc,
            razon_social=empresa_data.razon_social,
            nombre_comercial=empresa_data.nombre_comercial,
            direccion_fiscal=empresa_data.direccion_fiscal,
            ubigeo=empresa_data.ubigeo,
            departamento=empresa_data.departamento,
            provincia=empresa_data.provincia,
            distrito=empresa_data.distrito,
            urbanizacion=empresa_data.urbanizacion,
            telefono=empresa_data.telefono,
            email=empresa_data.email,
            web=empresa_data.web,
            logo_url=empresa_data.logo_url,
            usuario_sol=empresa_data.usuario_sol,
            regimen_sunat=empresa_data.regimen_sunat,
            representante_legal=empresa_data.representante_legal,
            tipo_contribuyente=empresa_data.tipo_contribuyente,
            estado_contribuyente=empresa_data.estado_contribuyente,
            condicion_contribuyente=empresa_data.condicion_contribuyente,
            sistema_emision=empresa_data.sistema_emision,
            agente_retencion=empresa_data.agente_retencion,
            agente_percepcion=empresa_data.agente_percepcion,
            buen_contribuyente=empresa_data.buen_contribuyente,
            fecha_inicio_actividades=empresa_data.fecha_inicio_actividades,
        )
        return empresa
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{empresa_id}", response_model=EmpresaResponse)
async def get_empresa(
    empresa_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene una empresa por ID.
    """
    empresa_uuid = UUID(empresa_id)

    empresa = await empresa_repository.get(db, empresa_uuid)
    if not empresa:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Empresa no encontrada"
        )
    return empresa


# Endpoint de compatibilidad temporal - usar /empresas?ruc=20123456789
@router.get("/ruc/{ruc}", response_model=EmpresaResponse, include_in_schema=False)
async def get_empresa_by_ruc(
    ruc: str,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    [DEPRECATED] Obtiene una empresa por RUC.
    Usar GET /empresas?ruc=20123456789 en su lugar.
    """
    empresa = await empresa_repository.get_by_ruc(db, ruc)
    if not empresa:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No se encontró empresa con RUC {ruc}",
        )
    return empresa


@router.put("/{empresa_id}", response_model=EmpresaResponse)
async def update_empresa(
    empresa_id: str,
    empresa_data: EmpresaUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Actualiza una empresa.
    """
    empresa_uuid = UUID(empresa_id)
    empresa = await empresa_repository.get(db, empresa_uuid)
    if not empresa:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Empresa no encontrada"
        )

    update_data = empresa_data.model_dump(exclude_unset=True)
    empresa = await empresa_repository.update(db, db_obj=empresa, obj_in=update_data)
    await db.commit()

    return empresa


@router.delete("/{empresa_id}", status_code=204)
async def delete_empresa(
    empresa_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Elimina (desactiva) una empresa.
    """
    empresa_uuid = UUID(empresa_id)
    empresa = await empresa_repository.get(db, empresa_uuid)
    if not empresa:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Empresa no encontrada"
        )

    # Desactivar en lugar de eliminar
    await empresa_repository.update(db, db_obj=empresa, obj_in={"activo": False})
    await db.commit()

    return None
