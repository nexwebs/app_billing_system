"""
Repositorio específico para Items de Gasto.
"""

from typing import Optional, List
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import ItemGasto as ItemGastoModel
from app.repositories.base import BaseRepository


class ItemGastoRepository(BaseRepository[ItemGastoModel]):
    """
    Repositorio para operaciones específicas de Item de Gasto.
    """

    def __init__(self):
        super().__init__(ItemGastoModel)

    async def get_by_empresa(
        self,
        db: AsyncSession,
        empresa_id: str,
        skip: int = 0,
        limit: int = 100,
        categoria: Optional[str] = None,
        activo: Optional[bool] = True,
    ):
        """
        Obtiene items de gasto de una empresa específica.
        """
        query = select(ItemGastoModel).where(ItemGastoModel.empresa_id == empresa_id)

        if activo is not None:
            query = query.where(ItemGastoModel.activo == activo)

        if categoria:
            query = query.where(ItemGastoModel.categoria_gasto == categoria)

        # Ordenar por fecha de creación descendente
        query = query.order_by(ItemGastoModel.created_at.desc())

        result = await db.execute(query.offset(skip).limit(limit))
        return result.scalars().all()

    async def search(
        self,
        db: AsyncSession,
        empresa_id: str,
        query_text: str,
        limit: int = 20,
    ):
        """
        Busca items de gasto por descripción o código.
        """
        search_pattern = f"%{query_text}%"
        result = await db.execute(
            select(ItemGastoModel)
            .where(ItemGastoModel.empresa_id == empresa_id)
            .where(
                (ItemGastoModel.descripcion.ilike(search_pattern))
                | (ItemGastoModel.codigo.ilike(search_pattern))
            )
            .where(ItemGastoModel.activo == True)
            .order_by(ItemGastoModel.created_at.desc())
            .limit(limit)
        )
        return result.scalars().all()


# Instancia singleton
items_gasto_repository = ItemGastoRepository()
