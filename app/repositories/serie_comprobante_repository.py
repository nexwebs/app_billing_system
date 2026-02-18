"""
Repositorio específico para SerieComprobante.
Maneja la numeración de comprobantes según SUNAT.
"""

from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import SerieComprobante
from app.repositories.base import BaseRepository


class SerieComprobanteRepository(BaseRepository[SerieComprobante]):
    """
    Repositorio para gestionar series de comprobantes.
    """

    def __init__(self):
        super().__init__(SerieComprobante)

    async def get_by_empresa_tipo(
        self,
        db: AsyncSession,
        empresa_id: str,
        tipo_comprobante: str,
        activo: bool = True,
    ):
        """
        Obtiene series de comprobantes por empresa y tipo.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            tipo_comprobante: Tipo de comprobante (01, 03, etc.)
            activo: Solo series activas

        Returns:
            Lista de series
        """
        query = (
            select(SerieComprobante)
            .where(SerieComprobante.empresa_id == empresa_id)
            .where(SerieComprobante.tipo_comprobante == tipo_comprobante)
        )

        if activo:
            query = query.where(SerieComprobante.activo == True)

        result = await db.execute(query)
        return result.scalars().all()

    async def get_by_empresa(
        self,
        db: AsyncSession,
        empresa_id: str,
        tipo_comprobante: Optional[str] = None,
        sucursal_id: Optional[int] = None,
        activo: Optional[bool] = None,
    ):
        """
        Obtiene series de comprobantes por empresa con filtros opcionales.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            tipo_comprobante: Tipo de comprobante (opcional)
            sucursal_id: ID de sucursal (opcional)
            activo: Filtrar por estado activo (opcional)

        Returns:
            Lista de series
        """
        query = select(SerieComprobante).where(
            SerieComprobante.empresa_id == empresa_id
        )

        if tipo_comprobante:
            query = query.where(SerieComprobante.tipo_comprobante == tipo_comprobante)

        if sucursal_id:
            query = query.where(SerieComprobante.sucursal_id == sucursal_id)

        if activo is not None:
            query = query.where(SerieComprobante.activo == activo)

        query = query.order_by(
            SerieComprobante.tipo_comprobante,
            SerieComprobante.serie,
        )

        result = await db.execute(query)
        return result.scalars().all()

    async def get_por_defecto(
        self,
        db: AsyncSession,
        empresa_id: str,
        tipo_comprobante: str,
        sucursal_id: Optional[int] = None,
    ) -> Optional[SerieComprobante]:
        """
        Obtiene la serie por defecto para un tipo de comprobante.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            tipo_comprobante: Tipo de comprobante
            sucursal_id: ID de sucursal (opcional)

        Returns:
            Serie por defecto o None
        """
        query = (
            select(SerieComprobante)
            .where(SerieComprobante.empresa_id == empresa_id)
            .where(SerieComprobante.tipo_comprobante == tipo_comprobante)
            .where(SerieComprobante.por_defecto == True)
            .where(SerieComprobante.activo == True)
        )
        
        if sucursal_id:
            query = query.where(SerieComprobante.sucursal_id == sucursal_id)
        
        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def obtener_siguiente_numero(
        self,
        db: AsyncSession,
        serie_id: int,
    ) -> int:
        """
        Obtiene el siguiente número correlativo para una serie.
        Este método debe llamarse dentro de una transacción.

        Args:
            db: Sesión de base de datos
            serie_id: ID de la serie

        Returns:
            Siguiente número disponible
        """
        from sqlalchemy import text

        # Bloquear la fila para evitar race conditions
        result = await db.execute(
            select(SerieComprobante)
            .where(SerieComprobante.id == serie_id)
            .with_for_update()
        )
        serie = result.scalar_one_or_none()

        if not serie:
            raise ValueError("Serie no encontrada")

        siguiente_numero = serie.numero_actual + 1

        if siguiente_numero > serie.numero_fin:
            raise ValueError("Se ha alcanzado el límite de numeración de la serie")

        # Actualizar número actual
        serie.numero_actual = siguiente_numero
        await db.flush()

        return siguiente_numero

    async def obtener_serie_y_numero(
        self,
        db: AsyncSession,
        empresa_id: str,
        tipo_comprobante: str,
        sucursal_id: Optional[int] = None,
    ) -> tuple[str, int]:
        """
        Obtiene la serie y siguiente número para emitir un comprobante.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            tipo_comprobante: Tipo de comprobante
            sucursal_id: ID de sucursal (opcional)

        Returns:
            Tupla (serie, numero)
        """
        # Buscar serie por defecto
        serie = await self.get_por_defecto(db, empresa_id, tipo_comprobante, sucursal_id)

        if not serie and sucursal_id:
            # Buscar serie de la sucursal
            result = await db.execute(
                select(SerieComprobante)
                .where(SerieComprobante.empresa_id == empresa_id)
                .where(SerieComprobante.sucursal_id == sucursal_id)
                .where(SerieComprobante.tipo_comprobante == tipo_comprobante)
                .where(SerieComprobante.activo == True)
            )
            serie = result.scalar_one_or_none()

        if not serie:
            raise ValueError(
                f"No se encontró serie activa para tipo {tipo_comprobante}"
            )

        numero = await self.obtener_siguiente_numero(db, serie.id)

        return serie.serie, numero

    async def existe_serie(
        self,
        db: AsyncSession,
        empresa_id: str,
        serie: str,
    ) -> bool:
        """
        Verifica si existe una serie en la empresa.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            serie: Serie a verificar

        Returns:
            True si existe
        """
        result = await db.execute(
            select(SerieComprobante)
            .where(SerieComprobante.empresa_id == empresa_id)
            .where(SerieComprobante.serie == serie)
        )
        return result.scalar_one_or_none() is not None

    async def get_by_serie(
        self,
        db: AsyncSession,
        empresa_id: str,
        tipo_comprobante: str,
        serie: str,
        sucursal_id: Optional[int] = None,
    ) -> Optional[SerieComprobante]:
        """
        Obtiene una serie específica por sus parámetros.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            tipo_comprobante: Tipo de comprobante
            serie: Serie a buscar
            sucursal_id: ID de sucursal (opcional)

        Returns:
            Serie encontrada o None
        """
        query = (
            select(SerieComprobante)
            .where(SerieComprobante.empresa_id == empresa_id)
            .where(SerieComprobante.tipo_comprobante == tipo_comprobante)
            .where(SerieComprobante.serie == serie)
        )

        if sucursal_id:
            query = query.where(SerieComprobante.sucursal_id == sucursal_id)
        else:
            query = query.where(SerieComprobante.sucursal_id.is_(None))

        result = await db.execute(query)
        return result.scalar_one_or_none()


# Instancia singleton
serie_comprobante_repository = SerieComprobanteRepository()
