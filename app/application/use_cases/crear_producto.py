"""
Caso de uso: Crear Producto
Sigue Clean Architecture - solo orquesta, no contiene lógica de negocio
"""

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.producto import Producto
from app.repositories import producto_repository
from app.core import ValidationError


async def crear_producto(
    db: AsyncSession,
    *,
    empresa_id: UUID,
    codigo: str,
    descripcion: str,
    precio_venta: float,
    codigo_barras: Optional[str] = None,
    codigo_sunat: Optional[str] = None,
    descripcion_corta: Optional[str] = None,
    tipo_producto: str = "BIEN",
    es_servicio: bool = False,
    precio_compra: float = 0,
    precio_venta_minimo: Optional[float] = None,
    precio_venta_mayorista: Optional[float] = None,
    precio_venta_especial: Optional[float] = None,
    margen_ganancia: Optional[float] = None,
    incluye_igv: bool = True,
    categoria_id: Optional[int] = None,
    marca_id: Optional[int] = None,
    codigo_afectacion_igv: str = "10",
    afecto_isc: bool = False,
    tasa_isc: float = 0,
    sistema_isc: Optional[str] = None,
    afecto_icbper: bool = False,
    unidad_medida: str = "NIU",
    peso_kg: Optional[float] = None,
    volumen_m3: Optional[float] = None,
    stock_minimo: float = 0,
    stock_maximo: float = 0,
    control_lotes: bool = False,
    control_series: bool = False,
    producto_vencible: bool = False,
    dias_vencimiento_alerta: int = 30,
    permite_descuento: bool = True,
    descuento_maximo: float = 0,
    modelo: Optional[str] = None,
    color: Optional[str] = None,
    talla: Optional[str] = None,
    material: Optional[str] = None,
    imagen_principal: Optional[str] = None,
    imagenes: Optional[List[str]] = None,
    especificaciones: Optional[Dict[str, Any]] = None,
    favorito: bool = False,
) -> Producto:
    """
    Caso de uso: Crear un nuevo producto.

    Args:
        db: Sesión de base de datos
        empresa_id: ID de la empresa
        codigo: Código único del producto
        descripcion: Descripción del producto
        precio_venta: Precio de venta
        (otros campos opcionales...)

    Returns:
        Producto creado

    Raises:
        ValidationError: Si ya existe un producto con ese código
    """
    # 1. Verificar si ya existe (regla de negocio/integridad)
    if await producto_repository.codigo_exists(db, str(empresa_id), codigo):
        raise ValidationError(f"Ya existe un producto con código {codigo}")

    # 2. Crear entidad de dominio (lógica de negocio está en la entidad)
    producto = Producto(
        codigo=codigo,
        descripcion=descripcion,
        precio_venta=Decimal(str(precio_venta)),
        empresa_id=str(empresa_id),
        codigo_barras=codigo_barras,
        codigo_sunat=codigo_sunat,
        descripcion_corta=descripcion_corta,
        tipo_producto=tipo_producto,
        es_servicio=es_servicio,
        precio_compra=Decimal(str(precio_compra)),
        precio_venta_minimo=Decimal(str(precio_venta_minimo))
        if precio_venta_minimo
        else None,
        precio_venta_mayorista=Decimal(str(precio_venta_mayorista))
        if precio_venta_mayorista
        else None,
        precio_venta_especial=Decimal(str(precio_venta_especial))
        if precio_venta_especial
        else None,
        margen_ganancia=Decimal(str(margen_ganancia)) if margen_ganancia else None,
        incluye_igv=incluye_igv,
        categoria_id=categoria_id,
        marca_id=marca_id,
        codigo_afectacion_igv=codigo_afectacion_igv,
        afecto_isc=afecto_isc,
        tasa_isc=Decimal(str(tasa_isc)),
        sistema_isc=sistema_isc,
        afecto_icbper=afecto_icbper,
        unidad_medida=unidad_medida,
        peso_kg=Decimal(str(peso_kg)) if peso_kg else None,
        volumen_m3=Decimal(str(volumen_m3)) if volumen_m3 else None,
        stock_minimo=Decimal(str(stock_minimo)),
        stock_maximo=Decimal(str(stock_maximo)),
        control_lotes=control_lotes,
        control_series=control_series,
        producto_vencible=producto_vencible,
        dias_vencimiento_alerta=dias_vencimiento_alerta,
        permite_descuento=permite_descuento,
        descuento_maximo=Decimal(str(descuento_maximo)),
        modelo=modelo,
        color=color,
        talla=talla,
        material=material,
        imagen_principal=imagen_principal,
        imagenes=imagenes or [],
        especificaciones=especificaciones or {},
        favorito=favorito,
        stock_actual=Decimal("0"),
        stock_disponible=Decimal("0"),
        stock_reservado=Decimal("0"),
        costo_promedio=Decimal("0"),
        costo_ultima_compra=Decimal("0"),
        activo=True,
    )

    # 3. Persistir (el repositorio traduce Entity -> ORM)
    db_producto = await producto_repository.create_from_entity(db, producto)
    await db.commit()

    # 4. Retornar entidad con ID asignado
    return Producto(
        id=db_producto.id,
        codigo=producto.codigo,
        descripcion=producto.descripcion,
        precio_venta=producto.precio_venta,
        empresa_id=producto.empresa_id,
        codigo_barras=producto.codigo_barras,
        codigo_sunat=producto.codigo_sunat,
        descripcion_corta=producto.descripcion_corta,
        tipo_producto=producto.tipo_producto,
        es_servicio=producto.es_servicio,
        precio_compra=producto.precio_compra,
        precio_venta_minimo=producto.precio_venta_minimo,
        precio_venta_mayorista=producto.precio_venta_mayorista,
        precio_venta_especial=producto.precio_venta_especial,
        margen_ganancia=producto.margen_ganancia,
        incluye_igv=producto.incluye_igv,
        categoria_id=producto.categoria_id,
        marca_id=producto.marca_id,
        codigo_afectacion_igv=producto.codigo_afectacion_igv,
        afecto_isc=producto.afecto_isc,
        tasa_isc=producto.tasa_isc,
        sistema_isc=producto.sistema_isc,
        afecto_icbper=producto.afecto_icbper,
        unidad_medida=producto.unidad_medida,
        peso_kg=producto.peso_kg,
        volumen_m3=producto.volumen_m3,
        stock_minimo=producto.stock_minimo,
        stock_maximo=producto.stock_maximo,
        control_lotes=producto.control_lotes,
        control_series=producto.control_series,
        producto_vencible=producto.producto_vencible,
        dias_vencimiento_alerta=producto.dias_vencimiento_alerta,
        permite_descuento=producto.permite_descuento,
        descuento_maximo=producto.descuento_maximo,
        modelo=producto.modelo,
        color=producto.color,
        talla=producto.talla,
        material=producto.material,
        imagen_principal=producto.imagen_principal,
        imagenes=producto.imagenes,
        especificaciones=producto.especificaciones,
        favorito=producto.favorito,
        stock_actual=producto.stock_actual,
        stock_disponible=producto.stock_disponible,
        stock_reservado=producto.stock_reservado,
        costo_promedio=producto.costo_promedio,
        costo_ultima_compra=producto.costo_ultima_compra,
        activo=producto.activo,
        created_at=db_producto.created_at,
    )
