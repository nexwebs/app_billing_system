"""
Endpoints para gestión de sucursales
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from uuid import UUID

from app.api.dependencies import get_db, get_current_user
from app.infrastructure.database.models import Usuario, Sucursal
from app.repositories import sucursal_repository
from app.schemas.all_schemas import (
    SucursalCreate,
    SucursalUpdate,
    SucursalResponse,
)


router = APIRouter(tags=["Sucursales"])


@router.get("/", response_model=List[SucursalResponse])
async def listar_sucursales(
    empresa_id: Optional[UUID] = Query(None, description="ID de la empresa"),
    activo: Optional[bool] = Query(None, description="Filtrar por estado activo"),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista las sucursales de una empresa.
    """
    try:
        # Si no se especifica empresa_id, usar la del usuario actual
        if not empresa_id:
            empresa_id = current_user.empresa_id

        sucursales = await sucursal_repository.get_by_empresa(
            db, empresa_id=str(empresa_id), activo=activo
        )

        return [
            SucursalResponse(
                id=s.id,
                empresa_id=s.empresa_id,
                codigo=s.codigo,
                nombre=s.nombre,
                direccion=s.direccion,
                ubigeo=s.ubigeo,
                telefono=s.telefono,
                email=s.email,
                responsable_id=s.responsable_id,
                es_principal=s.es_principal,
                activo=s.activo,
                created_at=s.created_at,
                updated_at=s.updated_at,
            )
            for s in sucursales
        ]

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al listar sucursales: {str(e)}",
        )


@router.post("/", response_model=SucursalResponse, status_code=201)
async def crear_sucursal(
    sucursal_data: SucursalCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Crea una nueva sucursal.
    """
    try:
        # Verificar que la empresa pertenezca al usuario
        if str(sucursal_data.empresa_id) != str(current_user.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para crear sucursales en esta empresa",
            )

        # Verificar si ya existe una sucursal con el mismo código
        existente = await sucursal_repository.get_by_codigo(
            db, empresa_id=str(sucursal_data.empresa_id), codigo=sucursal_data.codigo
        )
        if existente:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Ya existe una sucursal con el código {sucursal_data.codigo}",
            )

        # Crear la sucursal
        sucursal = Sucursal(
            empresa_id=sucursal_data.empresa_id,
            codigo=sucursal_data.codigo,
            nombre=sucursal_data.nombre,
            direccion=sucursal_data.direccion,
            ubigeo=sucursal_data.ubigeo,
            telefono=sucursal_data.telefono,
            email=sucursal_data.email,
            responsable_id=sucursal_data.responsable_id,
            es_principal=sucursal_data.es_principal,
            activo=sucursal_data.activo,
        )

        db.add(sucursal)
        await db.commit()
        await db.refresh(sucursal)

        return SucursalResponse(
            id=sucursal.id,
            empresa_id=sucursal.empresa_id,
            codigo=sucursal.codigo,
            nombre=sucursal.nombre,
            direccion=sucursal.direccion,
            ubigeo=sucursal.ubigeo,
            telefono=sucursal.telefono,
            email=sucursal.email,
            responsable_id=sucursal.responsable_id,
            es_principal=sucursal.es_principal,
            activo=sucursal.activo,
            created_at=sucursal.created_at,
            updated_at=sucursal.updated_at,
        )

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al crear sucursal: {str(e)}",
        )


@router.get("/{sucursal_id}", response_model=SucursalResponse)
async def obtener_sucursal(
    sucursal_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene los detalles de una sucursal.
    """
    try:
        sucursal = await sucursal_repository.get(db, sucursal_id)
        if not sucursal:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sucursal no encontrada",
            )

        # Verificar que la sucursal pertenezca a la empresa del usuario
        if str(sucursal.empresa_id) != str(current_user.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para acceder a esta sucursal",
            )

        return SucursalResponse(
            id=sucursal.id,
            empresa_id=sucursal.empresa_id,
            codigo=sucursal.codigo,
            nombre=sucursal.nombre,
            direccion=sucursal.direccion,
            ubigeo=sucursal.ubigeo,
            telefono=sucursal.telefono,
            email=sucursal.email,
            responsable_id=sucursal.responsable_id,
            es_principal=sucursal.es_principal,
            activo=sucursal.activo,
            created_at=sucursal.created_at,
            updated_at=sucursal.updated_at,
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al obtener sucursal: {str(e)}",
        )


@router.put("/{sucursal_id}", response_model=SucursalResponse)
async def actualizar_sucursal(
    sucursal_id: int,
    sucursal_data: SucursalUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Actualiza una sucursal existente.
    """
    try:
        sucursal = await sucursal_repository.get(db, sucursal_id)
        if not sucursal:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sucursal no encontrada",
            )

        # Verificar que la sucursal pertenezca a la empresa del usuario
        if str(sucursal.empresa_id) != str(current_user.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para actualizar esta sucursal",
            )

        # Actualizar campos
        for field, value in sucursal_data.dict(exclude_unset=True).items():
            setattr(sucursal, field, value)

        await db.commit()
        await db.refresh(sucursal)

        return SucursalResponse(
            id=sucursal.id,
            empresa_id=sucursal.empresa_id,
            codigo=sucursal.codigo,
            nombre=sucursal.nombre,
            direccion=sucursal.direccion,
            ubigeo=sucursal.ubigeo,
            telefono=sucursal.telefono,
            email=sucursal.email,
            responsable_id=sucursal.responsable_id,
            es_principal=sucursal.es_principal,
            activo=sucursal.activo,
            created_at=sucursal.created_at,
            updated_at=sucursal.updated_at,
        )

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al actualizar sucursal: {str(e)}",
        )


@router.delete("/{sucursal_id}", status_code=204)
async def eliminar_sucursal(
    sucursal_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Elimina una sucursal (marcar como inactiva).
    """
    try:
        sucursal = await sucursal_repository.get(db, sucursal_id)
        if not sucursal:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sucursal no encontrada",
            )

        # Verificar que la sucursal pertenezca a la empresa del usuario
        if str(sucursal.empresa_id) != str(current_user.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para eliminar esta sucursal",
            )

        # Marcar como inactiva en lugar de eliminar físicamente
        sucursal.activo = False
        await db.commit()

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al eliminar sucursal: {str(e)}",
        )


# ============================================================================
# Endpoints anidados para series de comprobantes
# ============================================================================


@router.get("/{sucursal_id}/series", response_model=List[dict])
async def listar_series_sucursal(
    sucursal_id: int,
    tipo_comprobante: Optional[str] = Query(
        None, description="Tipo de comprobante (01, 03, etc.)"
    ),
    activo: Optional[bool] = Query(None, description="Filtrar por estado activo"),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista las series de comprobantes de una sucursal específica.
    """
    try:
        # Verificar que la sucursal existe y pertenece a la empresa del usuario
        sucursal = await sucursal_repository.get(db, sucursal_id)
        if not sucursal:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sucursal no encontrada",
            )

        if str(sucursal.empresa_id) != str(current_user.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para acceder a esta sucursal",
            )

        from app.repositories import serie_comprobante_repository

        # Obtener series de la sucursal
        series = await serie_comprobante_repository.get_by_empresa(
            db,
            empresa_id=str(sucursal.empresa_id),
            sucursal_id=sucursal_id,
            tipo_comprobante=tipo_comprobante,
            activo=activo,
        )

        return [
            {
                "id": s.id,
                "empresa_id": s.empresa_id,
                "sucursal_id": s.sucursal_id,
                "tipo_comprobante": s.tipo_comprobante,
                "serie": s.serie,
                "numero_actual": s.numero_actual,
                "numero_inicio": s.numero_inicio,
                "numero_fin": s.numero_fin,
                "descripcion": s.descripcion,
                "por_defecto": s.por_defecto,
                "contingencia": s.es_contingencia,
                "activo": s.activo,
                "created_at": s.created_at.isoformat() if s.created_at else None,
                "updated_at": s.updated_at.isoformat() if s.updated_at else None,
            }
            for s in series
        ]

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al listar series: {str(e)}",
        )


@router.post(
    "/{sucursal_id}/series",
    response_model=dict,
    status_code=201,
)
async def crear_serie_sucursal(
    sucursal_id: int,
    serie_data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Crea una nueva serie de comprobante en una sucursal específica.
    """
    try:
        # Verificar que la sucursal existe y pertenece a la empresa del usuario
        sucursal = await sucursal_repository.get(db, sucursal_id)
        if not sucursal:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sucursal no encontrada",
            )

        if str(sucursal.empresa_id) != str(current_user.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para crear series en esta sucursal",
            )

        from app.infrastructure.database.models import SerieComprobante
        from app.repositories import serie_comprobante_repository

        # Verificar si ya existe una serie con el mismo código
        from app.infrastructure.database.models import SerieComprobante

        query = (
            select(SerieComprobante)
            .where(SerieComprobante.empresa_id == sucursal.empresa_id)
            .where(
                SerieComprobante.tipo_comprobante == serie_data.get("tipo_comprobante")
            )
            .where(SerieComprobante.serie == serie_data.get("serie"))
            .where(SerieComprobante.sucursal_id == sucursal_id)
        )
        result = await db.execute(query)
        existente = result.scalar_one_or_none()
        if existente:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Ya existe una serie {serie_data.get('serie')} para el tipo {serie_data.get('tipo_comprobante')}",
            )

        # Crear la serie
        serie = SerieComprobante(
            empresa_id=sucursal.empresa_id,
            sucursal_id=sucursal_id,
            tipo_comprobante=serie_data.get("tipo_comprobante"),
            serie=serie_data.get("serie"),
            numero_actual=serie_data.get("numero_actual", 1),
            numero_inicio=serie_data.get("numero_inicio", 1),
            numero_fin=serie_data.get("numero_fin", 99999999),
            descripcion=serie_data.get("descripcion"),
            por_defecto=serie_data.get("por_defecto", False),
            contingencia=serie_data.get("contingencia", False),
            activo=serie_data.get("activo", True),
        )

        db.add(serie)
        await db.commit()
        await db.refresh(serie)

        return {
            "id": serie.id,
            "empresa_id": serie.empresa_id,
            "sucursal_id": serie.sucursal_id,
            "tipo_comprobante": serie.tipo_comprobante,
            "serie": serie.serie,
            "numero_actual": serie.numero_actual,
            "numero_inicio": serie.numero_inicio,
            "numero_fin": serie.numero_fin,
            "descripcion": serie.descripcion,
            "por_defecto": serie.por_defecto,
            "contingencia": serie.es_contingencia,
            "activo": serie.activo,
            "created_at": serie.created_at.isoformat() if serie.created_at else None,
            "updated_at": serie.updated_at.isoformat() if serie.updated_at else None,
        }

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al crear serie: {str(e)}",
        )
