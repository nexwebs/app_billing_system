"""
Repositorio específico para Usuario.
"""

from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Usuario
from app.repositories.base import BaseRepository
from app.domain.entities.usuario import Usuario as UsuarioEntity


class UsuarioRepository(BaseRepository[Usuario]):
    """
    Repositorio para operaciones específicas de Usuario.
    """

    def __init__(self):
        super().__init__(Usuario)

    async def get_by_username(
        self, db: AsyncSession, username: str
    ) -> Optional[Usuario]:
        """
        Busca un usuario por username.

        Args:
            db: Sesión de base de datos
            username: Nombre de usuario

        Returns:
            Usuario si existe, None si no
        """
        result = await db.execute(select(Usuario).where(Usuario.username == username))
        return result.scalar_one_or_none()

    async def get_by_email(self, db: AsyncSession, email: str) -> Optional[Usuario]:
        """
        Busca un usuario por email.

        Args:
            db: Sesión de base de datos
            email: Correo electrónico

        Returns:
            Usuario si existe, None si no
        """
        result = await db.execute(select(Usuario).where(Usuario.email == email))
        return result.scalar_one_or_none()

    async def get_by_empresa(
        self, db: AsyncSession, empresa_id: str, skip: int = 0, limit: int = 100
    ):
        """
        Obtiene usuarios de una empresa específica.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            skip: Registros a omitir
            limit: Máximo de registros

        Returns:
            Lista de usuarios
        """
        result = await db.execute(
            select(Usuario)
            .where(Usuario.empresa_id == empresa_id)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def username_exists(self, db: AsyncSession, username: str) -> bool:
        """
        Verifica si un username ya existe.

        Args:
            db: Sesión de base de datos
            username: Nombre de usuario

        Returns:
            True si existe, False si no
        """
        result = await db.execute(select(Usuario).where(Usuario.username == username))
        return result.scalar_one_or_none() is not None

    async def email_exists(self, db: AsyncSession, email: str) -> bool:
        """
        Verifica si un email ya existe.

        Args:
            db: Sesión de base de datos
            email: Correo electrónico

        Returns:
            True si existe, False si no
        """
        result = await db.execute(select(Usuario).where(Usuario.email == email))
        return result.scalar_one_or_none() is not None

    async def search_by_name(
        self,
        db: AsyncSession,
        query: str,
        empresa_id: str = None,
        skip: int = 0,
        limit: int = 100,
    ):
        """
        Busca usuarios por nombre, apellido, username o email.

        Args:
            db: Sesión de base de datos
            query: Término de búsqueda
            empresa_id: Filtrar por empresa específica (opcional)
            skip: Registros a omitir
            limit: Máximo de registros

        Returns:
            Lista de usuarios que coinciden con la búsqueda
        """
        from sqlalchemy import or_

        search_pattern = f"%{query}%"

        query_stmt = select(Usuario).where(
            or_(
                Usuario.nombres.ilike(search_pattern),
                Usuario.apellidos.ilike(search_pattern),
                Usuario.username.ilike(search_pattern),
                Usuario.email.ilike(search_pattern),
            )
        )

        if empresa_id:
            query_stmt = query_stmt.where(Usuario.empresa_id == empresa_id)

        query_stmt = query_stmt.offset(skip).limit(limit)
        result = await db.execute(query_stmt)
        return result.scalars().all()

    async def create_from_entity(
        self, db: AsyncSession, entity: UsuarioEntity
    ) -> Usuario:
        """
        Crea un usuario a partir de una entidad de dominio.

        Args:
            db: Sesión de base de datos
            entity: Entidad de dominio Usuario

        Returns:
            Usuario ORM creado
        """
        usuario_dict = {
            "username": entity.username,
            "email": entity.email,
            "password_hash": entity.password_hash,
            "empresa_id": str(entity.empresa_id),
            "nombres": entity.nombres,
            "apellidos": entity.apellidos,
            "tipo_documento": entity.tipo_documento,
            "numero_documento": entity.numero_documento,
            "telefono": entity.telefono,
            "direccion": entity.direccion,
            "foto_url": entity.foto_url,
            "rol_id": entity.rol_id,
            "requiere_cambio_password": entity.requiere_cambio_password,
            "intentos_fallidos": entity.intentos_fallidos,
            "activo": entity.activo,
            "verificado": entity.verificado,
        }

        return await self.create(db, obj_in=usuario_dict)


# Instancia singleton
usuario_repository = UsuarioRepository()
