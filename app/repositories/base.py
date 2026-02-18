from typing import Generic, TypeVar, Type, Optional, List, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, update
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import EntityNotFound, DuplicateError


ModelType = TypeVar("ModelType")


class BaseRepository(Generic[ModelType]):
    """
    Repositorio base genérico con operaciones CRUD básicas.

    Args:
        model: Clase del modelo SQLAlchemy
    """

    def __init__(self, model: Type[ModelType]):
        self.model = model

    async def get(self, db: AsyncSession, id: Any) -> Optional[ModelType]:
        """
        Obtiene una entidad por su ID.

        Args:
            db: Sesión de base de datos
            id: Identificador de la entidad

        Returns:
            Entidad si existe, None si no
        """
        result = await db.execute(select(self.model).where(self.model.id == id))
        return result.scalar_one_or_none()

    async def get_multi(
        self, db: AsyncSession, *, skip: int = 0, limit: int = 100, **filters
    ) -> List[ModelType]:
        """
        Obtiene múltiples entidades con paginación.

        Args:
            db: Sesión de base de datos
            skip: Registros a omitir (offset)
            limit: Máximo de registros a retornar
            **filters: Filtros adicionales

        Returns:
            Lista de entidades
        """
        query = select(self.model)

        # Aplicar filtros
        for key, value in filters.items():
            if value is not None and hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)

        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

    async def create(self, db: AsyncSession, *, obj_in: dict) -> ModelType:
        """
        Crea una nueva entidad.

        Args:
            db: Sesión de base de datos
            obj_in: Diccionario con los datos

        Returns:
            Entidad creada

        Raises:
            DuplicateError: Si viola una restricción unique
        """
        try:
            db_obj = self.model(**obj_in)
            db.add(db_obj)
            await db.flush()
            # Refresh to ensure all lazy-loaded attributes are populated
            await db.refresh(db_obj)
            return db_obj
        except IntegrityError as e:
            await db.rollback()
            raise DuplicateError(f"Entidad duplicada: {str(e)}")

    async def update(
        self, db: AsyncSession, *, db_obj: ModelType, obj_in: dict
    ) -> ModelType:
        """
        Actualiza una entidad existente.

        Args:
            db: Sesión de base de datos
            db_obj: Entidad a actualizar
            obj_in: Diccionario con los datos a actualizar

        Returns:
            Entidad actualizada
        """
        for field, value in obj_in.items():
            if hasattr(db_obj, field) and value is not None:
                setattr(db_obj, field, value)

        db.add(db_obj)
        await db.flush()
        # Refresh to ensure all lazy-loaded attributes are populated
        await db.refresh(db_obj)
        return db_obj

    async def delete(self, db: AsyncSession, *, id: Any) -> bool:
        """
        Elimina una entidad por su ID.

        Args:
            db: Sesión de base de datos
            id: Identificador de la entidad

        Returns:
            True si se eliminó, False si no existía
        """
        obj = await self.get(db, id)

        if obj:
            await db.delete(obj)
            return True

        return False

    async def count(self, db: AsyncSession, **filters) -> int:
        """
        Cuenta el número total de entidades.

        Args:
            db: Sesión de base de datos
            **filters: Filtros opcionales

        Returns:
            Número total de registros
        """
        from sqlalchemy import func

        query = select(func.count(self.model.id))

        # Aplicar filtros
        for key, value in filters.items():
            if value is not None and hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)

        result = await db.execute(query)
        return result.scalar()
