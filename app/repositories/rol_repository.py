"""
Repositorio específico para Rol.
"""

from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Rol
from app.repositories.base import BaseRepository


class RolRepository(BaseRepository[Rol]):
    """
    Repositorio para operaciones específicas de Rol.
    """

    def __init__(self):
        super().__init__(Rol)

    async def get_by_codigo(self, db: AsyncSession, codigo: str) -> Optional[Rol]:
        """
        Busca un rol por su código (ej: 'SUPERADMIN', 'ADMIN', 'USER').

        Args:
            db: Sesión de base de datos
            codigo: Código del rol (case-insensitive)

        Returns:
            Rol si existe, None si no
        """
        result = await db.execute(select(Rol).where(Rol.codigo.ilike(codigo)))
        return result.scalar_one_or_none()

    async def get_by_nombre(self, db: AsyncSession, nombre: str) -> Optional[Rol]:
        """
        Busca un rol por su nombre (ej: 'Super Administrador').

        Args:
            db: Sesión de base de datos
            nombre: Nombre del rol (case-insensitive, búsqueda parcial)

        Returns:
            Rol si existe, None si no
        """
        result = await db.execute(select(Rol).where(Rol.nombre.ilike(f"%{nombre}%")))
        return result.scalar_one_or_none()

    async def search_roles(
        self, db: AsyncSession, query: str, skip: int = 0, limit: int = 100
    ):
        """
        Busca roles por código o nombre.

        Args:
            db: Sesión de base de datos
            query: Término de búsqueda
            skip: Registros a omitir
            limit: Máximo de registros

        Returns:
            Lista de roles que coinciden con la búsqueda
        """
        from sqlalchemy import or_

        search_pattern = f"%{query}%"

        result = await db.execute(
            select(Rol)
            .where(
                or_(
                    Rol.codigo.ilike(search_pattern),
                    Rol.nombre.ilike(search_pattern),
                )
            )
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_id_by_codigo(self, db: AsyncSession, codigo: str) -> Optional[int]:
        """
        Obtiene el ID de un rol dado su código.
        Útil para convertir código de rol a ID interno.

        Args:
            db: Sesión de base de datos
            codigo: Código del rol (ej: 'SUPERADMIN', 'ADMIN')

        Returns:
            ID del rol si existe, None si no
        """
        rol = await self.get_by_codigo(db, codigo)
        return rol.id if rol else None

    async def codigo_exists(self, db: AsyncSession, codigo: str) -> bool:
        """
        Verifica si un código de rol ya existe.

        Args:
            db: Sesión de base de datos
            codigo: Código del rol

        Returns:
            True si existe, False si no
        """
        result = await db.execute(select(Rol).where(Rol.codigo.ilike(codigo)))
        return result.scalar_one_or_none() is not None


# Instancia singleton
rol_repository = RolRepository()
