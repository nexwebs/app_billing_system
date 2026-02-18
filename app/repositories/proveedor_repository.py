"""
Repositorio específico para Proveedor.
"""

from typing import Optional, List
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Proveedor
from app.repositories.base import BaseRepository


class ProveedorRepository(BaseRepository[Proveedor]):
    """
    Repositorio para operaciones específicas de Proveedor.
    """

    def __init__(self):
        super().__init__(Proveedor)

    async def get_by_ruc(
        self, db: AsyncSession, empresa_id: str, ruc: str
    ) -> Optional[Proveedor]:
        """
        Busca un proveedor por RUC (numero_documento) dentro de una empresa.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            ruc: Número de RUC

        Returns:
            Proveedor si existe, None si no
        """
        result = await db.execute(
            select(Proveedor).where(
                (Proveedor.empresa_id == empresa_id)
                & (Proveedor.numero_documento == ruc)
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
        orden: str = "DESC",
    ) -> List[Proveedor]:
        """
        Obtiene proveedores de una empresa.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            skip: Registros a omitir
            limit: Máximo de registros
            activo: Filtrar por estado activo
            orden: Orden por created_at (ASC o DESC)

        Returns:
            Lista de proveedores
        """
        from sqlalchemy import desc, asc

        query = select(Proveedor).where(Proveedor.empresa_id == empresa_id)

        if activo is not None:
            query = query.where(Proveedor.activo == activo)

        # Ordenamiento eficiente en la base de datos
        if orden.upper() == "DESC":
            query = query.order_by(desc(Proveedor.created_at))
        else:
            query = query.order_by(asc(Proveedor.created_at))

        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

    async def search(
        self, db: AsyncSession, empresa_id: str, query_text: str, limit: int = 20
    ) -> List[Proveedor]:
        """
        Busca proveedores por razón social o RUC (numero_documento).

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            query_text: Texto a buscar
            limit: Máximo de resultados

        Returns:
            Lista de proveedores que coinciden
        """
        search_pattern = f"%{query_text}%"
        result = await db.execute(
            select(Proveedor)
            .where(
                (Proveedor.empresa_id == empresa_id)
                & (
                    Proveedor.razon_social.ilike(search_pattern)
                    | Proveedor.numero_documento.ilike(search_pattern)
                )
            )
            .limit(limit)
        )
        return result.scalars().all()

    async def ruc_exists(
        self,
        db: AsyncSession,
        empresa_id: str,
        ruc: str,
    ) -> bool:
        """
        Verifica si ya existe un proveedor con ese RUC (numero_documento) en la empresa.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            ruc: Número de RUC

        Returns:
            True si existe, False si no
        """
        result = await db.execute(
            select(Proveedor).where(
                (Proveedor.empresa_id == empresa_id)
                & (Proveedor.numero_documento == ruc)
            )
        )
        return result.scalar_one_or_none() is not None

    async def create_from_entity(self, db: AsyncSession, proveedor_entity) -> Proveedor:
        """
        Crea un proveedor a partir de una entidad de dominio.

        Args:
            db: Sesión de base de datos
            proveedor_entity: Entidad de dominio Proveedor

        Returns:
            Modelo Proveedor creado
        """
        # Convertir Entity a diccionario para el modelo ORM
        proveedor_dict = {
            "empresa_id": proveedor_entity.empresa_id,
            "codigo": proveedor_entity.codigo,
            "numero_documento": proveedor_entity.ruc,  # Mapear ruc a numero_documento
            "razon_social": proveedor_entity.razon_social,
            "nombre_comercial": proveedor_entity.nombre_comercial,
            "direccion": proveedor_entity.direccion,
            "ubigeo": proveedor_entity.ubigeo,
            "telefono": proveedor_entity.telefono,
            "email": proveedor_entity.email,
            "contacto_nombre": proveedor_entity.contacto_nombre,
            "contacto_cargo": proveedor_entity.contacto_cargo,
            "contacto_telefono": proveedor_entity.contacto_telefono,
            "contacto_email": proveedor_entity.contacto_email,
            "banco_principal": proveedor_entity.banco,
            "cuenta_bancaria": proveedor_entity.cuenta_bancaria,
            "cuenta_interbancaria": proveedor_entity.cuenta_interbancaria,
            "moneda_cuenta": proveedor_entity.moneda_preferida,
            "dias_credito": proveedor_entity.dias_credito,
            "limite_credito": proveedor_entity.limite_credito,
            "calificacion": proveedor_entity.calificacion,
            "tipo_proveedor": proveedor_entity.tipo_proveedor,
            "observaciones": proveedor_entity.observaciones,
            "activo": proveedor_entity.activo,
        }

        return await self.create(db, obj_in=proveedor_dict)


# Instancia singleton
proveedor_repository = ProveedorRepository()
