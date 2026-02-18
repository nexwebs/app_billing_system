"""
Repositorio para la entidad Sucursal
"""

from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.infrastructure.database.models import Sucursal
from app.repositories.base import BaseRepository


class SucursalRepository(BaseRepository[Sucursal]):
    """Repositorio para operaciones CRUD de Sucursales."""

    def __init__(self):
        super().__init__(Sucursal)

    async def get_by_empresa(
        self,
        db: AsyncSession,
        empresa_id: str,
        activo: Optional[bool] = None,
    ) -> List[Sucursal]:
        """
        Obtiene todas las sucursales de una empresa.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            activo: Filtrar por estado activo (opcional)

        Returns:
            Lista de sucursales
        """
        query = select(Sucursal).where(Sucursal.empresa_id == empresa_id)

        if activo is not None:
            query = query.where(Sucursal.activo == activo)

        query = query.order_by(Sucursal.es_principal.desc(), Sucursal.nombre)

        result = await db.execute(query)
        return result.scalars().all()

    async def get_by_codigo(
        self,
        db: AsyncSession,
        empresa_id: str,
        codigo: str,
    ) -> Optional[Sucursal]:
        """
        Obtiene una sucursal por su código en una empresa específica.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            codigo: Código de la sucursal

        Returns:
            Sucursal encontrada o None
        """
        query = select(Sucursal).where(
            and_(
                Sucursal.empresa_id == empresa_id,
                Sucursal.codigo == codigo,
            )
        )

        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def get_principal(
        self,
        db: AsyncSession,
        empresa_id: str,
    ) -> Optional[Sucursal]:
        """
        Obtiene la sucursal principal de una empresa.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa

        Returns:
            Sucursal principal o None
        """
        query = select(Sucursal).where(
            and_(
                Sucursal.empresa_id == empresa_id,
                Sucursal.es_principal == True,
                Sucursal.activo == True,
            )
        )

        result = await db.execute(query)
        return result.scalar_one_or_none()


# Instancia global del repositorio
sucursal_repository = SucursalRepository()
