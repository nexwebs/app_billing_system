"""
Repositorio específico para Cliente.
"""

from typing import Optional, List
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Cliente
from app.repositories.base import BaseRepository


class ClienteRepository(BaseRepository[Cliente]):
    """
    Repositorio para operaciones específicas de Cliente.
    """

    def __init__(self):
        super().__init__(Cliente)

    async def get_by_documento(
        self, db: AsyncSession, tipo_documento: str, numero_documento: str
    ) -> Optional[Cliente]:
        """
        Busca un cliente por tipo y número de documento.

        Args:
            db: Sesión de base de datos
            tipo_documento: Tipo de documento (1=DNI, 6=RUC, etc.)
            numero_documento: Número de documento

        Returns:
            Cliente si existe, None si no
        """
        result = await db.execute(
            select(Cliente).where(
                (Cliente.tipo_documento == tipo_documento)
                & (Cliente.numero_documento == numero_documento)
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
    ) -> List[Cliente]:
        """
        Obtiene clientes de una empresa.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            skip: Registros a omitir
            limit: Máximo de registros
            activo: Filtrar por estado activo
            orden: Orden por created_at (ASC o DESC)

        Returns:
            Lista de clientes
        """
        from sqlalchemy import desc, asc

        query = select(Cliente).where(Cliente.empresa_id == empresa_id)

        if activo is not None:
            query = query.where(Cliente.activo == activo)

        # Ordenamiento eficiente en la base de datos
        if orden.upper() == "DESC":
            query = query.order_by(desc(Cliente.created_at))
        else:
            query = query.order_by(asc(Cliente.created_at))

        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()

    async def search(
        self, db: AsyncSession, empresa_id: str, query_text: str, limit: int = 20
    ) -> List[Cliente]:
        """
        Busca clientes por razón social o número de documento.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            query_text: Texto a buscar
            limit: Máximo de resultados

        Returns:
            Lista de clientes que coinciden
        """
        search_pattern = f"%{query_text}%"
        result = await db.execute(
            select(Cliente)
            .where(
                (Cliente.empresa_id == empresa_id)
                & (
                    Cliente.razon_social.ilike(search_pattern)
                    | Cliente.numero_documento.ilike(search_pattern)
                )
            )
            .limit(limit)
        )
        return result.scalars().all()

    async def documento_exists(
        self,
        db: AsyncSession,
        empresa_id: str,
        tipo_documento: str,
        numero_documento: str,
    ) -> bool:
        """
        Verifica si ya existe un cliente con ese documento en la empresa.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            tipo_documento: Tipo de documento
            numero_documento: Número de documento

        Returns:
            True si existe, False si no
        """
        result = await db.execute(
            select(Cliente).where(
                (Cliente.empresa_id == empresa_id)
                & (Cliente.tipo_documento == tipo_documento)
                & (Cliente.numero_documento == numero_documento)
            )
        )
        return result.scalar_one_or_none() is not None

    async def create_from_entity(self, db: AsyncSession, cliente_entity) -> Cliente:
        """
        Crea un cliente a partir de una entidad de dominio.

        Args:
            db: Sesión de base de datos
            cliente_entity: Entidad de dominio Cliente

        Returns:
            Modelo Cliente creado
        """
        # Convertir Entity a diccionario para el modelo ORM
        cliente_dict = {
            "empresa_id": cliente_entity.empresa_id,
            "codigo": cliente_entity.codigo,
            "tipo_documento": cliente_entity.tipo_documento,
            "numero_documento": cliente_entity.numero_documento,
            "razon_social": cliente_entity.razon_social,
            "nombre_comercial": cliente_entity.nombre_comercial,
            "nombres": cliente_entity.nombres,
            "apellido_paterno": cliente_entity.apellido_paterno,
            "apellido_materno": cliente_entity.apellido_materno,
            "direccion": cliente_entity.direccion,
            "direccion_completa": cliente_entity.direccion_completa,
            "ubigeo": cliente_entity.ubigeo,
            "departamento": cliente_entity.departamento,
            "provincia": cliente_entity.provincia,
            "distrito": cliente_entity.distrito,
            "referencia": cliente_entity.referencia,
            "telefono": cliente_entity.telefono,
            "celular": cliente_entity.celular,
            "email": cliente_entity.email,
            "fecha_nacimiento": cliente_entity.fecha_nacimiento,
            "sexo": cliente_entity.sexo,
            "estado_civil": cliente_entity.estado_civil,
            "profesion": cliente_entity.profesion,
            "segmento": cliente_entity.segmento,
            "clasificacion": cliente_entity.clasificacion,
            "vendedor_asignado_id": cliente_entity.vendedor_asignado_id,
            "limite_credito": cliente_entity.limite_credito,
            "credito_disponible": cliente_entity.credito_disponible,
            "credito_utilizado": cliente_entity.credito_utilizado,
            "dias_credito": cliente_entity.dias_credito,
            "descuento_permitido": cliente_entity.descuento_permitido,
            "lista_precio": cliente_entity.lista_precio,
            "tipo_cliente": cliente_entity.tipo_cliente,
            "contactos": cliente_entity.contactos,
            "observaciones": cliente_entity.observaciones,
            "tags": cliente_entity.tags,
            "cantidad_compras": cliente_entity.cantidad_compras,
            "total_compras": cliente_entity.total_compras,
            "promedio_compra": cliente_entity.promedio_compra,
            "activo": cliente_entity.activo,
        }

        return await self.create(db, obj_in=cliente_dict)


# Instancia singleton
cliente_repository = ClienteRepository()
