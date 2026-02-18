"""
Endpoints para gestión de Series de Comprobantes según propuesta.
Incluye endpoints anidados: /sucursales/{sucursal_id}/series
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from uuid import UUID

from app.api.dependencies import get_db, get_current_user
from app.infrastructure.database.models import Usuario, SerieComprobante, Sucursal
from app.repositories import serie_comprobante_repository, sucursal_repository
from app.schemas.all_schemas import (
    SerieComprobanteCreate,
    SerieComprobanteUpdate,
    SerieComprobanteResponse,
)

router = APIRouter(tags=["Series de Comprobantes"])


# ============================================================================
# Endpoints anidados bajo sucursales: /sucursales/{sucursal_id}/series
# ============================================================================


@router.get(
    "/sucursales/{sucursal_id}/series", response_model=List[SerieComprobanteResponse]
)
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

        # Obtener series de la sucursal
        series = await serie_comprobante_repository.get_by_sucursal(
            db,
            sucursal_id=sucursal_id,
            tipo_comprobante=tipo_comprobante,
            activo=activo,
        )

        return [
            SerieComprobanteResponse(
                id=s.id,
                empresa_id=s.empresa_id,
                sucursal_id=s.sucursal_id,
                tipo_comprobante=s.tipo_comprobante,
                serie=s.serie,
                numero_actual=s.numero_actual,
                numero_inicio=s.numero_inicio,
                numero_fin=s.numero_fin,
                descripcion=s.descripcion,
                por_defecto=s.por_defecto,
                contingencia=s.es_contingencia,
                activo=s.activo,
                created_at=s.created_at,
                updated_at=s.updated_at,
            )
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
    "/sucursales/{sucursal_id}/series",
    response_model=SerieComprobanteResponse,
    status_code=201,
)
async def crear_serie_sucursal(
    sucursal_id: int,
    serie_data: SerieComprobanteCreate,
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

        # Verificar que la empresa en los datos coincide
        if str(serie_data.empresa_id) != str(sucursal.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La empresa de la serie no coincide con la empresa de la sucursal",
            )

        # Verificar que la sucursal en los datos coincide
        if serie_data.sucursal_id != sucursal_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La sucursal de la serie no coincide con la sucursal especificada",
            )

        # Verificar si ya existe una serie con el mismo código
        existente = await serie_comprobante_repository.get_by_serie(
            db,
            empresa_id=str(serie_data.empresa_id),
            tipo_comprobante=serie_data.tipo_comprobante,
            serie=serie_data.serie,
            sucursal_id=serie_data.sucursal_id,
        )
        if existente:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Ya existe una serie {serie_data.serie} para el tipo {serie_data.tipo_comprobante}",
            )

        # Crear la serie
        serie = SerieComprobante(
            empresa_id=serie_data.empresa_id,
            sucursal_id=serie_data.sucursal_id,
            tipo_comprobante=serie_data.tipo_comprobante,
            serie=serie_data.serie,
            numero_actual=serie_data.numero_actual,
            numero_inicio=serie_data.numero_inicio,
            numero_fin=serie_data.numero_fin,
            descripcion=serie_data.descripcion,
            por_defecto=serie_data.por_defecto,
            contingencia=serie_data.es_contingencia,
            activo=serie_data.activo,
        )

        db.add(serie)
        await db.commit()
        await db.refresh(serie)

        return SerieComprobanteResponse(
            id=serie.id,
            empresa_id=serie.empresa_id,
            sucursal_id=serie.sucursal_id,
            tipo_comprobante=serie.tipo_comprobante,
            serie=serie.serie,
            numero_actual=serie.numero_actual,
            numero_inicio=serie.numero_inicio,
            numero_fin=serie.numero_fin,
            descripcion=serie.descripcion,
            por_defecto=serie.por_defecto,
            contingencia=serie.es_contingencia,
            activo=serie.activo,
            created_at=serie.created_at,
            updated_at=serie.updated_at,
        )

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al crear serie: {str(e)}",
        )


# ============================================================================
# Endpoints independientes para series: /series/{id}
# ============================================================================


@router.get("/series/{serie_id}", response_model=SerieComprobanteResponse)
async def obtener_serie(
    serie_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene los detalles de una serie de comprobante.
    """
    try:
        serie = await serie_comprobante_repository.get(db, serie_id)
        if not serie:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Serie no encontrada",
            )

        # Verificar que la serie pertenezca a la empresa del usuario
        if str(serie.empresa_id) != str(current_user.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para acceder a esta serie",
            )

        return SerieComprobanteResponse(
            id=serie.id,
            empresa_id=serie.empresa_id,
            sucursal_id=serie.sucursal_id,
            tipo_comprobante=serie.tipo_comprobante,
            serie=serie.serie,
            numero_actual=serie.numero_actual,
            numero_inicio=serie.numero_inicio,
            numero_fin=serie.numero_fin,
            descripcion=serie.descripcion,
            por_defecto=serie.por_defecto,
            contingencia=serie.es_contingencia,
            activo=serie.activo,
            created_at=serie.created_at,
            updated_at=serie.updated_at,
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al obtener serie: {str(e)}",
        )


@router.put("/series/{serie_id}", response_model=SerieComprobanteResponse)
async def actualizar_serie(
    serie_id: int,
    serie_data: SerieComprobanteUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Actualiza una serie de comprobante existente.
    """
    try:
        serie = await serie_comprobante_repository.get(db, serie_id)
        if not serie:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Serie no encontrada",
            )

        # Verificar que la serie pertenezca a la empresa del usuario
        if str(serie.empresa_id) != str(current_user.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para actualizar esta serie",
            )

        # Actualizar campos
        for field, value in serie_data.dict(exclude_unset=True).items():
            setattr(serie, field, value)

        await db.commit()
        await db.refresh(serie)

        return SerieComprobanteResponse(
            id=serie.id,
            empresa_id=serie.empresa_id,
            sucursal_id=serie.sucursal_id,
            tipo_comprobante=serie.tipo_comprobante,
            serie=serie.serie,
            numero_actual=serie.numero_actual,
            numero_inicio=serie.numero_inicio,
            numero_fin=serie.numero_fin,
            descripcion=serie.descripcion,
            por_defecto=serie.por_defecto,
            contingencia=serie.es_contingencia,
            activo=serie.activo,
            created_at=serie.created_at,
            updated_at=serie.updated_at,
        )

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al actualizar serie: {str(e)}",
        )


@router.delete("/series/{serie_id}", status_code=204)
async def eliminar_serie(
    serie_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Elimina una serie de comprobante (marcar como inactiva).
    """
    try:
        serie = await serie_comprobante_repository.get(db, serie_id)
        if not serie:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Serie no encontrada",
            )

        # Verificar que la serie pertenezca a la empresa del usuario
        if str(serie.empresa_id) != str(current_user.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para eliminar esta serie",
            )

        # Marcar como inactiva en lugar de eliminar físicamente
        serie.activo = False
        await db.commit()

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al eliminar serie: {str(e)}",
        )
