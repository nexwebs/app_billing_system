"""
Repositorio específico para Empresa.
"""

from typing import Optional, List
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Empresa
from app.repositories.base import BaseRepository
from app.domain.entities.empresa import Empresa as EmpresaEntity


class EmpresaRepository(BaseRepository[Empresa]):
    """
    Repositorio para operaciones específicas de Empresa.
    """

    def __init__(self):
        super().__init__(Empresa)

    async def get_by_ruc(self, db: AsyncSession, ruc: str) -> Optional[Empresa]:
        """
        Busca una empresa por RUC.

        Args:
            db: Sesión de base de datos
            ruc: RUC de 11 dígitos

        Returns:
            Empresa si existe, None si no
        """
        result = await db.execute(select(Empresa).where(Empresa.ruc == ruc))
        return result.scalar_one_or_none()

    async def search(
        self, db: AsyncSession, query_text: str, skip: int = 0, limit: int = 100
    ) -> List[Empresa]:
        """
        Busca empresas por RUC o razón social.

        Args:
            db: Sesión de base de datos
            query_text: Texto a buscar
            skip: Registros a omitir
            limit: Máximo de resultados

        Returns:
            Lista de empresas que coinciden
        """
        search_pattern = f"%{query_text}%"
        result = await db.execute(
            select(Empresa)
            .where(
                (Empresa.activo == True)
                & (
                    or_(
                        Empresa.ruc.ilike(search_pattern),
                        Empresa.razon_social.ilike(search_pattern),
                        Empresa.nombre_comercial.ilike(search_pattern),
                    )
                )
            )
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_active(self, db: AsyncSession, skip: int = 0, limit: int = 100):
        """
        Obtiene empresas activas.

        Args:
            db: Sesión de base de datos
            skip: Registros a omitir
            limit: Máximo de registros

        Returns:
            Lista de empresas activas
        """
        result = await db.execute(
            select(Empresa).where(Empresa.activo == True).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def ruc_exists(self, db: AsyncSession, ruc: str) -> bool:
        """
        Verifica si un RUC ya existe.

        Args:
            db: Sesión de base de datos
            ruc: RUC a verificar

        Returns:
            True si existe, False si no
        """
        result = await db.execute(select(Empresa).where(Empresa.ruc == ruc))
        return result.scalar_one_or_none() is not None

    async def create_from_entity(
        self, db: AsyncSession, entity: EmpresaEntity
    ) -> Empresa:
        """
        Crea una empresa a partir de una entidad de dominio.

        Args:
            db: Sesión de base de datos
            entity: Entidad de dominio Empresa

        Returns:
            Empresa ORM creada
        """
        empresa_dict = {
            "id": entity.id,
            "ruc": entity.ruc,
            "razon_social": entity.razon_social,
            "nombre_comercial": entity.nombre_comercial,
            "direccion_fiscal": entity.direccion_fiscal,
            "ubigeo": entity.ubigeo,
            "departamento": entity.departamento,
            "provincia": entity.provincia,
            "distrito": entity.distrito,
            "urbanizacion": entity.urbanizacion,
            "telefono": entity.telefono,
            "email": entity.email,
            "web": entity.web,
            "logo_url": entity.logo_url,
            "usuario_sol": entity.usuario_sol,
            "regimen_sunat": entity.regimen_sunat,
            "representante_legal": entity.representante_legal,
            "tipo_contribuyente": entity.tipo_contribuyente,
            "estado_contribuyente": entity.estado_contribuyente,
            "condicion_contribuyente": entity.condicion_contribuyente,
            "sistema_emision": entity.sistema_emision,
            "agente_retencion": entity.agente_retencion,
            "agente_percepcion": entity.agente_percepcion,
            "buen_contribuyente": entity.buen_contribuyente,
            "fecha_inicio_actividades": entity.fecha_inicio_actividades,
            "activo": entity.activo,
        }

        return await self.create(db, obj_in=empresa_dict)


# Instancia singleton
empresa_repository = EmpresaRepository()
