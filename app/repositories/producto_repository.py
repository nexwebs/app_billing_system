"""
Repositorio específico para Producto.
"""

from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Producto
from app.repositories.base import BaseRepository


class ProductoRepository(BaseRepository[Producto]):
    """
    Repositorio para operaciones específicas de Producto.
    """

    def __init__(self):
        super().__init__(Producto)

    async def get_by_codigo(
        self, db: AsyncSession, empresa_id: str, codigo: str
    ) -> Optional[Producto]:
        """
        Busca un producto por código en una empresa.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            codigo: Código del producto

        Returns:
            Producto si existe, None si no
        """
        result = await db.execute(
            select(Producto).where(
                (Producto.empresa_id == empresa_id) & (Producto.codigo == codigo)
            )
        )
        return result.scalar_one_or_none()

    async def get_by_codigo_barras(
        self, db: AsyncSession, empresa_id: str, codigo_barras: str
    ) -> Optional[Producto]:
        """
        Busca un producto por código de barras.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            codigo_barras: Código de barras

        Returns:
            Producto si existe, None si no
        """
        result = await db.execute(
            select(Producto).where(
                (Producto.empresa_id == empresa_id)
                & (Producto.codigo_barras == codigo_barras)
            )
        )
        return result.scalar_one_or_none()

    async def get_by_empresa(
        self,
        db: AsyncSession,
        empresa_id: str,
        skip: int = 0,
        limit: int = 100,
        activo: Optional[bool] = None,
        categoria_id: Optional[int] = None,
        tipo_producto: Optional[str] = None,
        es_servicio: Optional[bool] = None,
    ) -> List[Producto]:
        """
        Obtiene productos de una empresa.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            skip: Registros a omitir
            limit: Máximo de registros
            activo: Filtrar por estado activo
            categoria_id: Filtrar por categoría
            tipo_producto: Filtrar por tipo (BIEN o SERVICIO)
            es_servicio: Filtrar por servicio (True/False)

        Returns:
            Lista de productos
        """
        query = select(Producto).where(Producto.empresa_id == empresa_id)

        if activo is not None:
            query = query.where(Producto.activo == activo)

        if categoria_id is not None:
            query = query.where(Producto.categoria_id == categoria_id)

        if tipo_producto is not None:
            query = query.where(Producto.tipo_producto == tipo_producto)

        if es_servicio is not None:
            query = query.where(Producto.es_servicio == es_servicio)

        # Ordenar por fecha de creación descendente (últimos primero)
        query = query.order_by(Producto.created_at.desc())

        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

    async def get_by_stock_bajo(
        self, db: AsyncSession, empresa_id: str, limit: int = 100
    ) -> List[Producto]:
        """
        Obtiene productos con stock bajo (stock_actual <= stock_minimo).

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            limit: Máximo de resultados

        Returns:
            Lista de productos con stock bajo
        """
        result = await db.execute(
            select(Producto)
            .where(
                (Producto.empresa_id == empresa_id)
                & (Producto.activo == True)
                & (Producto.stock_actual <= Producto.stock_minimo)
                & (Producto.stock_minimo > 0)
            )
            .limit(limit)
        )
        return result.scalars().all()

    async def search(
        self, db: AsyncSession, empresa_id: str, query_text: str, limit: int = 20
    ) -> List[Producto]:
        """
        Busca productos por código o descripción.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            query_text: Texto a buscar
            limit: Máximo de resultados

        Returns:
            Lista de productos que coinciden
        """
        search_pattern = f"%{query_text}%"
        result = await db.execute(
            select(Producto)
            .where(
                (Producto.empresa_id == empresa_id)
                & (Producto.activo == True)
                & (
                    Producto.codigo.ilike(search_pattern)
                    | Producto.descripcion.ilike(search_pattern)
                    | Producto.codigo_barras.ilike(search_pattern)
                )
            )
            .limit(limit)
        )
        return result.scalars().all()

    async def get_servicios(
        self, db: AsyncSession, empresa_id: str, limit: int = 100
    ) -> List[Producto]:
        """
        Obtiene solo servicios de una empresa.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            limit: Máximo de resultados

        Returns:
            Lista de servicios
        """
        result = await db.execute(
            select(Producto)
            .where(
                (Producto.empresa_id == empresa_id)
                & (Producto.es_servicio == True)
                & (Producto.activo == True)
            )
            .limit(limit)
        )
        return result.scalars().all()

    async def get_productos_fisicos(
        self, db: AsyncSession, empresa_id: str, limit: int = 100
    ) -> List[Producto]:
        """
        Obtiene solo productos físicos (no servicios) de una empresa.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            limit: Máximo de resultados

        Returns:
            Lista de productos físicos
        """
        result = await db.execute(
            select(Producto)
            .where(
                (Producto.empresa_id == empresa_id)
                & (Producto.es_servicio == False)
                & (Producto.activo == True)
            )
            .limit(limit)
        )
        return result.scalars().all()

    async def codigo_exists(
        self, db: AsyncSession, empresa_id: str, codigo: str
    ) -> bool:
        """
        Verifica si ya existe un producto con ese código en la empresa.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            codigo: Código a verificar

        Returns:
            True si existe, False si no
        """
        result = await db.execute(
            select(Producto).where(
                (Producto.empresa_id == empresa_id) & (Producto.codigo == codigo)
            )
        )
        return result.scalar_one_or_none() is not None

    async def create_from_entity(self, db: AsyncSession, producto_entity) -> Producto:
        """
        Crea un producto a partir de una entidad de dominio.

        Args:
            db: Sesión de base de datos
            producto_entity: Entidad de dominio Producto

        Returns:
            Modelo Producto creado
        """
        # Convertir Entity a diccionario para el modelo ORM
        producto_dict = {
            "empresa_id": producto_entity.empresa_id,
            "codigo": producto_entity.codigo,
            "codigo_barras": producto_entity.codigo_barras,
            "codigo_sunat": producto_entity.codigo_sunat,
            "descripcion": producto_entity.descripcion,
            "descripcion_corta": producto_entity.descripcion_corta,
            "tipo_producto": producto_entity.tipo_producto,
            "es_servicio": producto_entity.es_servicio,
            "categoria_id": producto_entity.categoria_id,
            "marca_id": producto_entity.marca_id,
            "precio_venta": producto_entity.precio_venta,
            "costo_promedio": producto_entity.precio_compra,
            "precio_venta_minimo": producto_entity.precio_venta_minimo,
            "precio_venta_mayorista": producto_entity.precio_venta_mayorista,
            "precio_venta_especial": producto_entity.precio_venta_especial,
            "margen_ganancia": producto_entity.margen_ganancia,
            "incluye_igv": producto_entity.incluye_igv,
            "stock_actual": producto_entity.stock_actual,
            "stock_minimo": producto_entity.stock_minimo,
            "stock_maximo": producto_entity.stock_maximo,
            "stock_disponible": producto_entity.stock_disponible,
            "stock_reservado": producto_entity.stock_reservado,
            "costo_promedio": producto_entity.costo_promedio,
            "costo_ultima_compra": producto_entity.costo_ultima_compra,
            "codigo_afectacion_igv": producto_entity.codigo_afectacion_igv,
            "afecto_isc": producto_entity.afecto_isc,
            "tasa_isc": producto_entity.tasa_isc,
            "sistema_isc": producto_entity.sistema_isc,
            "afecto_icbper": producto_entity.afecto_icbper,
            "unidad_medida": producto_entity.unidad_medida,
            "peso_kg": producto_entity.peso_kg,
            "volumen_m3": producto_entity.volumen_m3,
            "control_lotes": producto_entity.control_lotes,
            "control_series": producto_entity.control_series,
            "producto_vencible": producto_entity.producto_vencible,
            "dias_vencimiento_alerta": producto_entity.dias_vencimiento_alerta,
            "permite_descuento": producto_entity.permite_descuento,
            "descuento_maximo": producto_entity.descuento_maximo,
            "modelo": producto_entity.modelo,
            "color": producto_entity.color,
            "talla": producto_entity.talla,
            "material": producto_entity.material,
            "imagen_principal": producto_entity.imagen_principal,
            "imagenes": producto_entity.imagenes,
            "especificaciones": producto_entity.especificaciones,
            "favorito": producto_entity.favorito,
            "activo": producto_entity.activo,
        }

        return await self.create(db, obj_in=producto_dict)


# Instancia singleton
producto_repository = ProductoRepository()
