"""
Endpoints para gestión de Productos.
Usa Clean Architecture: Routes -> Use Cases -> Entities
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db, get_current_user
from app.application.use_cases.crear_producto import crear_producto
from app.repositories import producto_repository
from app.schemas import (
    ProductoCreate,
    ProductoResponse,
    ProductoUpdate,
    ProductoListResponse,
    PaginationParams,
)
from app.infrastructure.database.models import Usuario


router = APIRouter(tags=["Productos"])


@router.get("", response_model=List[ProductoListResponse])
async def list_productos(
    empresa_id: str,
    activo: Optional[bool] = None,
    categoria_id: Optional[int] = None,
    q: Optional[str] = Query(
        None, description="Texto a buscar en código o descripción"
    ),
    codigo: Optional[str] = Query(None, description="Código exacto del producto"),
    stock_bajo: Optional[bool] = Query(
        None, description="Filtrar solo productos con stock bajo"
    ),
    tipo_producto: Optional[str] = Query(
        None, description="Filtrar por tipo: BIEN o SERVICIO"
    ),
    es_servicio: Optional[bool] = Query(
        None, description="Filtrar por servicio: true o false"
    ),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista todos los productos de una empresa.

    Filtros disponibles:
    - `q`: Búsqueda por texto en código o descripción
    - `codigo`: Búsqueda por código exacto
    - `stock_bajo=true`: Solo productos con stock bajo
    - `categoria_id`: Filtrar por categoría
    - `activo`: Filtrar por estado activo/inactivo
    - `tipo_producto`: Filtrar por tipo (BIEN o SERVICIO)
    - `es_servicio`: Filtrar por servicio (true/false)
    """
    # Búsqueda por código exacto (prioridad alta)
    if codigo:
        producto = await producto_repository.get_by_codigo(
            db, empresa_id=empresa_id, codigo=codigo
        )
        return [producto] if producto else []

    # Búsqueda por texto
    if q:
        productos = await producto_repository.search(
            db, empresa_id=empresa_id, query_text=q, limit=pagination.limit
        )
        return productos

    # Filtro de stock bajo
    if stock_bajo:
        productos = await producto_repository.get_by_stock_bajo(
            db, empresa_id=empresa_id, limit=pagination.limit
        )
        return productos

    # Listado normal con filtros
    productos = await producto_repository.get_by_empresa(
        db,
        empresa_id=empresa_id,
        skip=(pagination.page - 1) * pagination.limit,
        limit=pagination.limit,
        activo=activo,
        categoria_id=categoria_id,
        tipo_producto=tipo_producto,
        es_servicio=es_servicio,
    )
    return productos


# Endpoint de compatibilidad temporal - usar /productos?stock_bajo=true
@router.get(
    "/stock-bajo", response_model=List[ProductoListResponse], include_in_schema=False
)
async def get_stock_bajo(
    empresa_id: str,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    [DEPRECATED] Obtiene productos con stock bajo.
    Usar GET /productos?stock_bajo=true en su lugar.
    """
    productos = await producto_repository.get_by_stock_bajo(
        db, empresa_id=empresa_id, limit=limit
    )
    return productos


# Endpoint de compatibilidad temporal - usar /productos?q=texto
@router.get(
    "/search", response_model=List[ProductoListResponse], include_in_schema=False
)
async def search_productos(
    empresa_id: str,
    q: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    [DEPRECATED] Busca productos por código o descripción.
    Usar GET /productos?q=texto en su lugar.
    """
    productos = await producto_repository.search(
        db, empresa_id=empresa_id, query_text=q, limit=limit
    )
    return productos


@router.get("/barcode/{codigo_barras}", response_model=ProductoListResponse)
async def buscar_por_codigo_barras(
    codigo_barras: str,
    empresa_id: str = Query(..., description="ID de la empresa"),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Busca un producto por código de barras (para escáner).

    Args:
        codigo_barras: Código de barras escaneado
        empresa_id: ID de la empresa

    Returns:
        Producto encontrado o error si no existe
    """
    producto = await producto_repository.get_by_codigo_barras(
        db, empresa_id=empresa_id, codigo_barras=codigo_barras
    )

    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Producto con código de barras '{codigo_barras}' no encontrado",
        )

    return producto


@router.post("", response_model=ProductoResponse, status_code=201)
async def create_producto_endpoint(
    producto_data: ProductoCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Crea un nuevo producto.
    """
    try:
        producto = await crear_producto(
            db,
            empresa_id=producto_data.empresa_id,
            codigo=producto_data.codigo,
            descripcion=producto_data.descripcion,
            precio_venta=float(producto_data.precio_venta),
            codigo_barras=producto_data.codigo_barras,
            codigo_sunat=producto_data.codigo_sunat,
            descripcion_corta=producto_data.descripcion_corta,
            tipo_producto=producto_data.tipo_producto,
            es_servicio=producto_data.es_servicio,
            precio_compra=float(producto_data.precio_compra)
            if producto_data.precio_compra
            else 0,
            precio_venta_minimo=float(producto_data.precio_venta_minimo)
            if producto_data.precio_venta_minimo
            else None,
            precio_venta_mayorista=float(producto_data.precio_venta_mayorista)
            if producto_data.precio_venta_mayorista
            else None,
            precio_venta_especial=float(producto_data.precio_venta_especial)
            if producto_data.precio_venta_especial
            else None,
            margen_ganancia=float(producto_data.margen_ganancia)
            if producto_data.margen_ganancia
            else None,
            incluye_igv=producto_data.incluye_igv,
            categoria_id=producto_data.categoria_id,
            marca_id=producto_data.marca_id,
            codigo_afectacion_igv=producto_data.codigo_afectacion_igv,
            afecto_isc=producto_data.afecto_isc,
            tasa_isc=float(producto_data.tasa_isc),
            sistema_isc=producto_data.sistema_isc,
            afecto_icbper=producto_data.afecto_icbper,
            unidad_medida=producto_data.unidad_medida,
            peso_kg=float(producto_data.peso_kg) if producto_data.peso_kg else None,
            volumen_m3=float(producto_data.volumen_m3)
            if producto_data.volumen_m3
            else None,
            stock_minimo=float(producto_data.stock_minimo),
            stock_maximo=float(producto_data.stock_maximo),
            control_lotes=producto_data.control_lotes,
            control_series=producto_data.control_series,
            producto_vencible=producto_data.producto_vencible,
            dias_vencimiento_alerta=producto_data.dias_vencimiento_alerta,
            permite_descuento=producto_data.permite_descuento,
            descuento_maximo=float(producto_data.descuento_maximo),
            modelo=producto_data.modelo,
            color=producto_data.color,
            talla=producto_data.talla,
            material=producto_data.material,
            imagen_principal=producto_data.imagen_principal,
            imagenes=producto_data.imagenes,
            especificaciones=producto_data.especificaciones,
            favorito=producto_data.favorito,
        )
        return producto
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{producto_id}", response_model=ProductoResponse)
async def get_producto(
    producto_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene un producto por ID.
    """
    producto = await producto_repository.get(db, producto_id)
    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Producto no encontrado"
        )
    return producto


# Endpoint de compatibilidad temporal - usar /productos?codigo=COD001
@router.get(
    "/codigo/{codigo}", response_model=ProductoResponse, include_in_schema=False
)
async def get_producto_by_codigo(
    empresa_id: str,
    codigo: str,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    [DEPRECATED] Obtiene un producto por código.
    Usar GET /productos?codigo=COD001 en su lugar.
    """
    producto = await producto_repository.get_by_codigo(db, empresa_id, codigo)
    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Producto no encontrado"
        )
    return producto


@router.put("/{producto_id}", response_model=ProductoResponse)
async def update_producto(
    producto_id: int,
    producto_data: ProductoUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Actualiza un producto.
    """
    producto = await producto_repository.get(db, producto_id)
    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Producto no encontrado"
        )

    update_data = producto_data.model_dump(exclude_unset=True)
    producto = await producto_repository.update(db, db_obj=producto, obj_in=update_data)
    await db.commit()

    return producto


@router.delete("/{producto_id}", status_code=204)
async def delete_producto(
    producto_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Elimina (desactiva) un producto.
    """
    producto = await producto_repository.get(db, producto_id)
    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Producto no encontrado"
        )

    # Desactivar en lugar de eliminar
    await producto_repository.update(db, db_obj=producto, obj_in={"activo": False})
    await db.commit()

    return None
