"""
Repositorio específico para Compra.
"""

from typing import Optional, List
from sqlalchemy import select, or_
from sqlalchemy.orm import joinedload
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Compra, DetalleCompra
from app.repositories.base import BaseRepository


class CompraRepository(BaseRepository[Compra]):
    """
    Repositorio para operaciones específicas de Compra.
    """

    def __init__(self):
        super().__init__(Compra)

    async def get_by_empresa(
        self,
        db: AsyncSession,
        empresa_id: str,
        skip: int = 0,
        limit: int = 100,
        estado: Optional[str] = None,
        proveedor_id: Optional[int] = None,
        tipo_compra: Optional[str] = None,
        fecha_desde: Optional[str] = None,
        fecha_hasta: Optional[str] = None,
        anulado: Optional[bool] = None,
    ) -> List[Compra]:
        """
        Obtiene compras de una empresa.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            skip: Registros a omitir
            limit: Máximo de registros
            estado: Estado de la compra
            proveedor_id: Filtrar por proveedor
            tipo_compra: Filtrar por tipo (PRODUCTO o GASTO/SERVICIO)
            fecha_desde: Fecha desde (YYYY-MM-DD)
            fecha_hasta: Fecha hasta (YYYY-MM-DD)
            anulado: Filtrar por anulado

        Returns:
            Lista de compras
        """
        print(
            f"[DEBUG] get_by_empresa: empresa_id={empresa_id}, skip={skip}, limit={limit}, estado={estado}, tipo_compra={tipo_compra}"
        )
        query = select(Compra).where(Compra.empresa_id == empresa_id)

        if estado:
            query = query.where(Compra.estado == estado)

        if proveedor_id:
            query = query.where(Compra.proveedor_id == proveedor_id)

        if tipo_compra:
            if tipo_compra.upper() == "GASTO" or tipo_compra.upper() == "SERVICIO":
                query = query.where(Compra.tipo_compra.in_(["SERVICIO", "GASTO"]))
            elif tipo_compra.upper() == "PRODUCTO":
                query = query.where(Compra.tipo_compra == "PRODUCTO")

        if fecha_desde:
            from datetime import datetime

            query = query.where(
                Compra.fecha_emision >= datetime.fromisoformat(fecha_desde)
            )

        if fecha_hasta:
            from datetime import datetime, timedelta

            # Agregar un día para que sea inclusive hasta el final del día
            fecha_hasta_dt = datetime.fromisoformat(fecha_hasta) + timedelta(days=1)
            query = query.where(Compra.fecha_emision < fecha_hasta_dt)

        if anulado is not None:
            query = query.where(Compra.anulado == anulado)

        query = query.offset(skip).limit(limit)
        query = query.options(joinedload(Compra.proveedor))
        result = await db.execute(query)
        compras = list(result.unique().scalars().all())
        return compras

    async def search(
        self, db: AsyncSession, empresa_id: str, query_text: str, limit: int = 20
    ) -> List[Compra]:
        """
        Busca compras por número de comprobante, proveedor u observaciones.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            query_text: Texto a buscar
            limit: Máximo de resultados

        Returns:
            Lista de compras que coinciden
        """
        search_pattern = f"%{query_text}%"
        result = await db.execute(
            select(Compra)
            .where(
                (Compra.empresa_id == empresa_id)
                & (
                    Compra.numero.ilike(search_pattern)
                    | Compra.serie.ilike(search_pattern)
                    | Compra.observaciones.ilike(search_pattern)
                    | Compra.orden_compra.ilike(search_pattern)
                    | Compra.guia_remision.ilike(search_pattern)
                )
            )
            .options(joinedload(Compra.proveedor))
            .limit(limit)
        )
        compras = list(result.scalars().all())
        # La propiedad razon_social_proveedor es una hybrid_property de solo lectura
        # Se calcula automáticamente a partir de la relación proveedor
        return compras

    async def comprobante_exists(
        self,
        db: AsyncSession,
        empresa_id: str,
        tipo_comprobante: str,
        serie: str,
        numero: str,
        proveedor_id: int,
    ) -> bool:
        """
        Verifica si ya existe una compra con ese comprobante para el proveedor.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa
            tipo_comprobante: Tipo de comprobante (01=Factura, 03=Boleta, etc.)
            serie: Serie del comprobante
            numero: Número del comprobante
            proveedor_id: ID del proveedor

        Returns:
            True si existe, False si no
        """
        result = await db.execute(
            select(Compra).where(
                (Compra.empresa_id == empresa_id)
                & (Compra.tipo_comprobante == tipo_comprobante)
                & (Compra.serie == serie)
                & (Compra.numero == numero)
                & (Compra.proveedor_id == proveedor_id)
            )
        )
        return result.scalar_one_or_none() is not None

    async def create_from_entity(self, db: AsyncSession, compra_entity) -> Compra:
        """
        Crea una compra a partir de una entidad de dominio.

        Args:
            db: Sesión de base de datos
            compra_entity: Entidad de dominio Compra

        Returns:
            Modelo Compra creado
        """
        from datetime import datetime

        # Convertir Entity a diccionario para el modelo ORM
        compra_dict = {
            "empresa_id": str(compra_entity.empresa_id),
            "sucursal_id": compra_entity.sucursal_id,
            "proveedor_id": compra_entity.proveedor_id,
            "tipo_comprobante": compra_entity.tipo_comprobante,
            "serie": compra_entity.serie,
            "numero": compra_entity.numero,
            "fecha_emision": compra_entity.fecha_emision or datetime.now(),
            "fecha_recepcion": compra_entity.fecha_recepcion,
            "fecha_vencimiento": compra_entity.fecha_vencimiento,
            "orden_compra": compra_entity.orden_compra,
            "guia_remision": compra_entity.guia_remision,
            "total_gravado": float(compra_entity.subtotal_gravado),
            "total_exonerado": float(compra_entity.subtotal_exonerado),
            "total_inafecto": float(compra_entity.subtotal_inafecto),
            "total_igv": float(compra_entity.igv),
            "total_isc": float(compra_entity.isc),
            "total_icbper": float(compra_entity.icbper),
            "total_otros_cargos": float(compra_entity.otros_cargos),
            "total_descuentos": float(compra_entity.descuento),
            "importe_total": float(compra_entity.importe_total),
            "moneda": compra_entity.moneda,
            "tipo_cambio": float(compra_entity.tipo_cambio),
            "forma_pago": compra_entity.forma_pago,
            "estado": compra_entity.estado,
            "estado_pago": compra_entity.estado_pago,
            "almacen_destino_id": compra_entity.almacen_destino_id,
            "detraccion_aplicable": compra_entity.detraccion_aplicable,
            "monto_detraccion": float(compra_entity.monto_detraccion)
            if compra_entity.monto_detraccion
            else None,
            "retencion_aplicable": compra_entity.retencion_aplicable,
            "monto_retencion": float(compra_entity.monto_retencion)
            if compra_entity.monto_retencion
            else None,
            "observaciones": compra_entity.observaciones,
            "usuario_id": compra_entity.usuario_id,
            "caja_id": getattr(compra_entity, "caja_id", None),
            "anulado": compra_entity.anulado,
            "fecha_anulacion": compra_entity.fecha_anulacion,
        }

        db_compra = await self.create(db, obj_in=compra_dict)

        # Crear detalles de compra
        if compra_entity.detalles:
            for idx, detalle in enumerate(compra_entity.detalles, start=1):
                detalle_dict = {
                    "compra_id": db_compra.id,
                    "numero_item": idx,
                    "tipo_item": getattr(detalle, "tipo_item", "PRODUCTO"),
                    "referencia_id": detalle.referencia_id,
                    "producto_id": detalle.producto_id,
                    "codigo_producto": getattr(detalle, "codigo_producto", None),
                    "descripcion": detalle.descripcion,
                    "cantidad": float(detalle.cantidad),
                    "cantidad_recibida": float(detalle.cantidad_recibida)
                    if hasattr(detalle, "cantidad_recibida")
                    else 0,
                    "unidad_medida": getattr(detalle, "unidad_medida", "NIU"),
                    "precio_unitario": float(detalle.precio_unitario),
                    "valor_unitario": float(detalle.valor_unitario),
                    "codigo_afectacion_igv": detalle.codigo_afectacion_igv,
                    "descuento": float(detalle.descuento),
                    "subtotal": float(detalle.subtotal),
                    "igv": float(detalle.igv),
                    "isc": float(detalle.isc),
                    "total": float(detalle.total),
                    "almacen_id": detalle.almacen_id,
                    "lote_id": None,
                    "cuenta_contable": getattr(detalle, "cuenta_contable", None),
                    "centro_costo": getattr(detalle, "centro_costo", None),
                }
                detalle_obj = DetalleCompra(**detalle_dict)
                db.add(detalle_obj)

        await db.flush()
        await db.refresh(db_compra)
        return db_compra

    async def get_detalles(
        self, db: AsyncSession, compra_id: int
    ) -> List[DetalleCompra]:
        """
        Obtiene los detalles de una compra.

        Args:
            db: Sesión de base de datos
            compra_id: ID de la compra

        Returns:
            Lista de detalles
        """
        result = await db.execute(
            select(DetalleCompra).where(DetalleCompra.compra_id == compra_id)
        )
        return result.scalars().all()

    async def contar_por_estado(self, db: AsyncSession, empresa_id: str) -> dict:
        """
        Cuenta compras por estado.

        Args:
            db: Sesión de base de datos
            empresa_id: ID de la empresa

        Returns:
            Diccionario con conteo por estado
        """
        from sqlalchemy import func

        result = await db.execute(
            select(Compra.estado, func.count(Compra.id))
            .where(Compra.empresa_id == empresa_id)
            .group_by(Compra.estado)
        )

        return dict(result.all())


# Instancia singleton
compra_repository = CompraRepository()
