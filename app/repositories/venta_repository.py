"""
Repositorio específico para Venta.
"""

from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Venta as VentaModel
from app.repositories.base import BaseRepository
from app.domain.entities.venta import Venta as VentaEntity


class VentaRepository(BaseRepository[VentaModel]):
    """
    Repositorio para operaciones específicas de Venta.
    """

    def __init__(self):
        super().__init__(VentaModel)

    async def get_by_empresa(
        self,
        db: AsyncSession,
        empresa_id: str,
        skip: int = 0,
        limit: int = 100,
        estado: Optional[str] = None,
        tipo_comprobante: Optional[str] = None,
        cliente_id: Optional[int] = None,
        fecha_desde: Optional[str] = None,
        fecha_hasta: Optional[str] = None,
    ):
        """
        Obtiene ventas de una empresa específica con filtros.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            skip: Registros a omitir
            limit: Máximo de registros
            estado: Estado del comprobante
            tipo_comprobante: Tipo de comprobante (01=Factura, 03=Boleta)
            cliente_id: ID del cliente para filtrar
            fecha_desde: Fecha desde (YYYY-MM-DD)
            fecha_hasta: Fecha hasta (YYYY-MM-DD)

        Returns:
            Lista de ventas
        """
        query = select(VentaModel).where(VentaModel.empresa_id == empresa_id)

        if estado:
            query = query.where(VentaModel.estado == estado)

        if tipo_comprobante:
            query = query.where(VentaModel.tipo_comprobante == tipo_comprobante)

        if cliente_id:
            query = query.where(VentaModel.cliente_id == cliente_id)

        if fecha_desde:
            from datetime import datetime

            query = query.where(
                VentaModel.fecha_emision >= datetime.fromisoformat(fecha_desde)
            )

        if fecha_hasta:
            from datetime import datetime

            query = query.where(
                VentaModel.fecha_emision <= datetime.fromisoformat(fecha_hasta)
            )

        # Ordenar por fecha de emisión descendente (últimos primero)
        query = query.order_by(VentaModel.fecha_emision.desc())

        result = await db.execute(query.offset(skip).limit(limit))
        return result.scalars().all()

    async def count_by_empresa(
        self,
        db: AsyncSession,
        empresa_id: str,
        estado: Optional[str] = None,
        tipo_comprobante: Optional[str] = None,
        cliente_id: Optional[int] = None,
        fecha_desde: Optional[str] = None,
        fecha_hasta: Optional[str] = None,
    ):
        """
        Cuenta ventas de una empresa específica con filtros.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            estado: Estado del comprobante
            tipo_comprobante: Tipo de comprobante (01=Factura, 03=Boleta)
            cliente_id: ID del cliente para filtrar
            fecha_desde: Fecha desde (YYYY-MM-DD)
            fecha_hasta: Fecha hasta (YYYY-MM-DD)

        Returns:
            Total de ventas
        """
        from sqlalchemy import func

        query = (
            select(func.count())
            .select_from(VentaModel)
            .where(VentaModel.empresa_id == empresa_id)
        )

        if estado:
            query = query.where(VentaModel.estado == estado)

        if tipo_comprobante:
            query = query.where(VentaModel.tipo_comprobante == tipo_comprobante)

        if cliente_id:
            query = query.where(VentaModel.cliente_id == cliente_id)

        if fecha_desde:
            from datetime import datetime

            query = query.where(
                VentaModel.fecha_emision >= datetime.fromisoformat(fecha_desde)
            )

        if fecha_hasta:
            from datetime import datetime

            query = query.where(
                VentaModel.fecha_emision <= datetime.fromisoformat(fecha_hasta)
            )

        result = await db.execute(query)
        return result.scalar()

    async def get_by_sucursal(
        self, db: AsyncSession, sucursal_id: int, skip: int = 0, limit: int = 100
    ):
        """
        Obtiene ventas de una sucursal específica.

        Args:
            db: Sesión de base de datos
            sucursal_id: ID de la sucursal
            skip: Registros a omitir
            limit: Máximo de registros

        Returns:
            Lista de ventas
        """
        result = await db.execute(
            select(VentaModel)
            .where(VentaModel.sucursal_id == sucursal_id)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def create_from_entity(
        self, db: AsyncSession, entity: VentaEntity
    ) -> VentaModel:
        """
        Crea una venta a partir de una entidad de dominio.

        Args:
            db: Sesión de base de datos
            entity: Entidad de dominio Venta

        Returns:
            VentaModel ORM creado
        """
        from datetime import datetime

        venta_dict = {
            "empresa_id": str(entity.empresa_id),
            "sucursal_id": entity.sucursal_id,
            "fecha_emision": entity.fecha_emision or datetime.now(),
            "tipo_comprobante": entity.tipo_comprobante,
            "serie": entity.serie,
            "numero": entity.numero,
            "cliente_id": entity.cliente_id,
            "tipo_documento_cliente": entity.tipo_documento_cliente,
            "numero_documento_cliente": entity.numero_documento_cliente,
            "nombre_cliente": entity.nombre_cliente,
            "direccion_cliente": entity.direccion_cliente,
            "email_cliente": entity.email_cliente,
            "telefono_cliente": entity.telefono_cliente,
            "forma_pago": entity.forma_pago,
            "tipo_pago": entity.tipo_pago,
            "moneda": entity.moneda,
            "tipo_cambio": float(entity.tipo_cambio) if entity.tipo_cambio else 1.0,
            "subtotal_gravado": float(entity.subtotal_gravado),
            "igv_gravado": float(entity.igv_gravado),
            "subtotal_exonerado": float(entity.subtotal_exonerado),
            "subtotal_inafecto": float(entity.subtotal_inafecto),
            "subtotal_gratuito": float(entity.subtotal_gratuito),
            "isc": float(entity.isc),
            "icbper": float(entity.icbper),
            "descuento_global": float(entity.descuento_global),
            "total_otros_cargos": float(entity.total_otros_cargos),
            "redondeo": float(entity.redondeo),
            "importe_total": float(entity.importe_total),
            "total_letras": entity.total_letras,
            "estado": entity.estado,
            "estado_sunat": entity.estado_sunat,
            "xml_generado": entity.xml_generado,
            "xml_firmado": entity.xml_firmado,
            "hash_cpe": entity.hash_cpe,
            "hash_cdr": entity.hash_cdr,
            "cdr_xml": entity.cdr_xml,
            "codigo_qr": entity.codigo_qr,
            "pdf_url": entity.pdf_url,
            "observaciones": entity.observaciones,
            "condiciones_pago": entity.condiciones_pago,
            "usuario_id": getattr(entity, "usuario_id", None),
            "caja_id": getattr(entity, "caja_id", None),
        }

        return await self.create(db, obj_in=venta_dict)


# Instancia singleton
venta_repository = VentaRepository()
