"""
Endpoints para gestión de Clientes.
Usa Clean Architecture: Routes -> Use Cases -> Entities
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db, get_current_user
from app.application.use_cases.crear_cliente import crear_cliente
from app.repositories import cliente_repository
from app.schemas import (
    ClienteCreate,
    ClienteResponse,
    ClienteUpdate,
    ClienteListResponse,
    PaginationParams,
)
from app.infrastructure.database.models import Usuario


router = APIRouter(tags=["Clientes"])


@router.get("", response_model=List[ClienteListResponse])
async def list_clientes(
    empresa_id: str,
    activo: Optional[bool] = None,
    q: Optional[str] = Query(
        None, description="Texto a buscar en razón social o número de documento"
    ),
    tipo_documento: Optional[str] = Query(
        None, description="Filtrar por tipo de documento (1=DNI, 6=RUC, etc.)"
    ),
    orden: Optional[str] = Query(
        "DESC", description="Orden por created_at: ASC o DESC"
    ),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista todos los clientes de una empresa.

    Si se proporciona el parámetro `q`, realiza una búsqueda por razón social o número de documento.
    Ordenado por created_at (más reciente primero por defecto).
    """
    # Si hay parámetro de búsqueda, usar el método search
    if q:
        clientes = await cliente_repository.search(
            db, empresa_id=empresa_id, query_text=q, limit=pagination.limit
        )
        return clientes

    # Si hay tipo de documento, filtrar por ese campo
    if tipo_documento:
        clientes = await cliente_repository.get_by_empresa(
            db,
            empresa_id=empresa_id,
            skip=(pagination.page - 1) * pagination.limit,
            limit=pagination.limit * 10,
            activo=activo,
            orden=orden,
        )
        clientes = [c for c in clientes if c.tipo_documento == tipo_documento]
        return clientes[: pagination.limit]

    # Comportamiento normal: listar todos con ordenamiento
    clientes = await cliente_repository.get_by_empresa(
        db,
        empresa_id=empresa_id,
        skip=(pagination.page - 1) * pagination.limit,
        limit=pagination.limit,
        activo=activo,
        orden=orden,
    )
    return clientes


# Endpoint de compatibilidad temporal - usar /clientes?q=... en su lugar
@router.get(
    "/search", response_model=List[ClienteListResponse], include_in_schema=False
)
async def search_clientes(
    empresa_id: str,
    q: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    [DEPRECATED] Busca clientes por razón social o número de documento.
    Usar GET /clientes?q=texto en su lugar.
    """
    clientes = await cliente_repository.search(db, empresa_id, q, limit)
    return clientes


@router.post("", response_model=ClienteResponse, status_code=201)
async def create_cliente_endpoint(
    cliente_data: ClienteCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Crea un nuevo cliente.
    """
    try:
        cliente = await crear_cliente(
            db,
            empresa_id=cliente_data.empresa_id,
            tipo_documento=cliente_data.tipo_documento,
            numero_documento=cliente_data.numero_documento,
            razon_social=cliente_data.razon_social,
            codigo=cliente_data.codigo,
            nombre_comercial=cliente_data.nombre_comercial,
            nombres=cliente_data.nombres,
            apellido_paterno=cliente_data.apellido_paterno,
            apellido_materno=cliente_data.apellido_materno,
            direccion=cliente_data.direccion,
            direccion_completa=cliente_data.direccion_completa,
            ubigeo=cliente_data.ubigeo,
            departamento=cliente_data.departamento,
            provincia=cliente_data.provincia,
            distrito=cliente_data.distrito,
            referencia=cliente_data.referencia,
            telefono=cliente_data.telefono,
            celular=cliente_data.celular,
            email=cliente_data.email,
            fecha_nacimiento=cliente_data.fecha_nacimiento,
            sexo=cliente_data.sexo,
            estado_civil=cliente_data.estado_civil,
            profesion=cliente_data.profesion,
            segmento=cliente_data.segmento,
            clasificacion=cliente_data.clasificacion,
            vendedor_asignado_id=cliente_data.vendedor_asignado_id,
            limite_credito=float(cliente_data.limite_credito),
            dias_credito=cliente_data.dias_credito,
            descuento_permitido=float(cliente_data.descuento_permitido),
            lista_precio=cliente_data.lista_precio,
            tipo_cliente=cliente_data.tipo_cliente,
            contactos=cliente_data.contactos,
            observaciones=cliente_data.observaciones,
            tags=cliente_data.tags,
        )
        return cliente
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{cliente_id}", response_model=ClienteResponse)
async def get_cliente(
    cliente_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene un cliente por ID.
    """
    cliente = await cliente_repository.get(db, cliente_id)
    if not cliente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado"
        )
    return cliente


@router.put("/{cliente_id}", response_model=ClienteResponse)
async def update_cliente(
    cliente_id: int,
    cliente_data: ClienteUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Actualiza un cliente.
    """
    cliente = await cliente_repository.get(db, cliente_id)
    if not cliente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado"
        )

    update_data = cliente_data.model_dump(exclude_unset=True)
    cliente = await cliente_repository.update(db, db_obj=cliente, obj_in=update_data)
    await db.commit()

    return cliente


@router.delete("/{cliente_id}", status_code=204)
async def delete_cliente(
    cliente_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Elimina (desactiva) un cliente.
    """
    cliente = await cliente_repository.get(db, cliente_id)
    if not cliente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado"
        )

    # Desactivar en lugar de eliminar
    await cliente_repository.update(db, db_obj=cliente, obj_in={"activo": False})
    await db.commit()

    return None
