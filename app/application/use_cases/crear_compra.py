"""
Caso de uso: Crear Compra
Genera asiento contable automático para gastos (NIIF)
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from sqlalchemy import select, func, and_, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.compra import Compra, DetalleCompraItem
from app.repositories import (
    compra_repository,
    proveedor_repository,
    producto_repository,
    items_gasto_repository,
)
from app.infrastructure.database.models import (
    AsientoContable,
    AsientoLinea,
    PeriodoContable,
)
from app.core.exceptions import ValidationError, BusinessRuleError


@dataclass
class ItemCompraRequest:
    """DTO para ítems de compra."""

    tipo_item: str = "PRODUCTO"
    referencia_id: Optional[int] = None
    producto_id: Optional[int] = None
    cantidad: float = 1.0
    precio_unitario: float = 0.0
    valor_unitario: Optional[float] = None
    descripcion: Optional[str] = None
    codigo_afectacion_igv: str = "10"
    descuento: float = 0
    almacen_id: Optional[int] = None
    numero_lote: Optional[str] = None
    fecha_produccion: Optional[date] = None
    fecha_vencimiento: Optional[date] = None
    cuenta_contable: Optional[str] = None
    centro_costo: Optional[str] = None


@dataclass
class CrearCompraRequest:
    """DTO para creación de compra."""

    empresa_id: UUID
    sucursal_id: int
    proveedor_id: int
    tipo_comprobante: str
    serie: str
    numero: str
    fecha_emision: date
    importe_total: float
    items: List[ItemCompraRequest]
    tipo_compra: str = "PRODUCTO"
    origen_compra: str = "INVENTARIO"
    fecha_recepcion: Optional[date] = None
    fecha_vencimiento: Optional[date] = None
    orden_compra: Optional[str] = None
    guia_remision: Optional[str] = None
    moneda: str = "PEN"
    tipo_cambio: float = 1.0
    forma_pago: str = "CONTADO"
    almacen_destino_id: Optional[int] = None
    detraccion_aplicable: bool = False
    monto_detraccion: Optional[float] = None
    retencion_aplicable: bool = False
    monto_retencion: Optional[float] = None
    observaciones: Optional[str] = None
    usuario_id: Optional[int] = None
    caja_id: Optional[int] = None  # Caja para pagos en efectivo/contado


class CrearCompraUseCase:
    """Caso de uso para crear una compra con asiento contable automático."""

    async def execute(
        self,
        db: AsyncSession,
        request: CrearCompraRequest,
    ) -> Compra:
        """Ejecuta la creación de compra."""

        # 1. Validar proveedor
        proveedor = await proveedor_repository.get(db, request.proveedor_id)
        if not proveedor:
            raise ValidationError(f"Proveedor {request.proveedor_id} no encontrado")

        if not proveedor.activo:
            raise BusinessRuleError(f"Proveedor {proveedor.razon_social} está inactivo")

        # 2. Verificar unicidad de comprobante
        existe = await compra_repository.comprobante_exists(
            db,
            empresa_id=str(request.empresa_id),
            tipo_comprobante=request.tipo_comprobante,
            serie=request.serie,
            numero=request.numero,
            proveedor_id=request.proveedor_id,
        )

        if existe:
            raise ValidationError(
                f"Ya existe comprobante {request.tipo_comprobante}-{request.serie}-{request.numero}"
            )

        # 3. Validar items
        detalles = []
        lineas_asiento = []
        total_gravado = Decimal("0")
        total_igv = Decimal("0")

        for idx, item in enumerate(request.items, 1):
            referencia_id = item.referencia_id or item.producto_id
            tipo_item = item.tipo_item or "PRODUCTO"

            if tipo_item.upper() == "PRODUCTO":
                producto = await producto_repository.get(db, referencia_id)
                if not producto:
                    raise ValidationError(f"Producto {referencia_id} no encontrado")

                if producto.activo != True:
                    raise BusinessRuleError(
                        f"Producto {producto.descripcion} está inactivo"
                    )

                descripcion = item.descripcion or producto.descripcion
                unidad_medida = producto.unidad_medida or "NIU"
                cuenta_contable = item.cuenta_contable or producto.cuenta_compra
                detalle_tipo = "PRODUCTO"
                detalle_referencia_id = referencia_id

            else:  # GASTO
                if not referencia_id:
                    raise ValidationError(
                        f"Item {idx}: Para gastos debe especificar referencia_id"
                    )

                item_gasto = await items_gasto_repository.get(db, referencia_id)
                if not item_gasto:
                    raise ValidationError(
                        f"Item de gasto {referencia_id} no encontrado"
                    )

                descripcion = item.descripcion or item_gasto.descripcion
                unidad_medida = item_gasto.unidad_medida or "ZZ"
                cuenta_contable = item.cuenta_contable or item_gasto.cuenta_contable
                detalle_tipo = "GASTO"
                detalle_referencia_id = referencia_id

            valor_unitario = (
                Decimal(str(item.precio_unitario)) / Decimal("1.18")
                if item.codigo_afectacion_igv == "10"
                else Decimal(str(item.precio_unitario))
            )
            subtotal = valor_unitario * Decimal(str(item.cantidad))
            igv = (
                subtotal * Decimal("0.18")
                if item.codigo_afectacion_igv == "10"
                else Decimal("0")
            )
            total_item = subtotal + igv

            total_gravado += subtotal
            total_igv += igv

            detalle = DetalleCompraItem(
                tipo_item=detalle_tipo,
                referencia_id=detalle_referencia_id,
                producto_id=detalle_referencia_id
                if detalle_tipo == "PRODUCTO"
                else None,
                descripcion=descripcion,
                cantidad=Decimal(str(item.cantidad)),
                precio_unitario=Decimal(str(item.precio_unitario)),
                valor_unitario=valor_unitario,
                codigo_afectacion_igv=item.codigo_afectacion_igv,
                descuento=Decimal(str(item.descuento)),
                almacen_id=item.almacen_id if detalle_tipo == "PRODUCTO" else None,
                numero_lote=item.numero_lote if detalle_tipo == "PRODUCTO" else None,
                fecha_produccion=item.fecha_produccion
                if detalle_tipo == "PRODUCTO"
                else None,
                fecha_vencimiento=item.fecha_vencimiento
                if detalle_tipo == "PRODUCTO"
                else None,
                cuenta_contable=cuenta_contable,
                centro_costo=item.centro_costo,
            )
            detalle.subtotal = subtotal
            detalle.igv = igv
            detalle.total = total_item
            detalles.append(detalle)

            if detalle_tipo == "GASTO":
                lineas_asiento.append(
                    {
                        "cuenta_codigo": cuenta_contable,
                        "descripcion": descripcion,
                        "debe": float(subtotal),
                        "haber": 0,
                    }
                )

        # 4. Crear entidad Compra
        compra = Compra(
            empresa_id=request.empresa_id,
            sucursal_id=request.sucursal_id,
            proveedor_id=request.proveedor_id,
            tipo_comprobante=request.tipo_comprobante,
            serie=request.serie,
            numero=request.numero,
            fecha_emision=request.fecha_emision,
            importe_total=Decimal(str(request.importe_total)),
            fecha_recepcion=request.fecha_recepcion,
            fecha_vencimiento=request.fecha_vencimiento,
            orden_compra=request.orden_compra,
            guia_remision=request.guia_remision,
            moneda=request.moneda,
            tipo_cambio=Decimal(str(request.tipo_cambio)),
            forma_pago=request.forma_pago,
            almacen_destino_id=request.almacen_destino_id,
            detraccion_aplicable=request.detraccion_aplicable,
            monto_detraccion=Decimal(str(request.monto_detraccion))
            if request.monto_detraccion
            else None,
            retencion_aplicable=request.retencion_aplicable,
            monto_retencion=Decimal(str(request.monto_retencion))
            if request.monto_retencion
            else None,
            observaciones=request.observaciones,
            usuario_id=request.usuario_id,
            caja_id=request.caja_id,
            detalles=detalles,
            estado="REGISTRADO",
            estado_pago="PENDIENTE",
            anulado=False,
        )
        compra.total_gravado = total_gravado
        compra.total_igv = total_igv

        # 5. Persistir compra
        db_compra = await compra_repository.create_from_entity(db, compra)
        await db.commit()
        await db.refresh(db_compra)

        # 6. GENERAR ASIENTOS CONTABLES AUTOMÁTICOS
        await self._generar_asiento_compra(
            db, db_compra, proveedor, lineas_asiento, total_igv
        )

        return db_compra

    async def _generar_asiento_compra(
        self,
        db: AsyncSession,
        compra_db,
        proveedor,
        lineas_gastos: List[dict],
        total_igv: Decimal,
    ) -> Optional[int]:
        """Genera el asiento contable automático para la compra."""

        if not lineas_gastos:
            return None

        # Obtener período contable
        periodo_query = select(PeriodoContable).where(
            and_(
                PeriodoContable.empresa_id == compra_db.empresa_id,
                PeriodoContable.anio == compra_db.fecha_emision.year,
                PeriodoContable.mes == compra_db.fecha_emision.month,
            )
        )
        periodo_result = await db.execute(periodo_query)
        periodo = periodo_result.scalar_one_or_none()

        if not periodo:
            return None

        if periodo.estado != "ABIERTO":
            return None

        # Generar número de asiento
        num_asiento_query = select(func.max(AsientoContable.numero_asiento)).where(
            AsientoContable.empresa_id == compra_db.empresa_id
        )
        max_num = await db.execute(num_asiento_query)
        max_val = max_num.scalar()
        nuevo_numero = (int(max_val) if max_val else 0) + 1
        nuevo_numero = f"{int(nuevo_numero):04d}"

        # Crear asiento con SQL nativo (evita GENERATED COLUMN)
        result = await db.execute(
            text("""
                INSERT INTO asientos_contables 
                (empresa_id, periodo_id, numero_asiento, tipo_asiento, fecha_contable, 
                glosa, glosa_detallada, origen, documento_origen_type, documento_origen_id, 
                sucursal_id, centro_costo, total_debe, total_haber, estado, 
                es_automatico, es_ajuste, codigo_libro, codigo_plan_contable, created_by)
                VALUES 
                (:empresa_id, :periodo_id, :numero_asiento, :tipo_asiento, :fecha_contable, 
                :glosa, :glosa_detallada, :origen, :documento_origen_type, :documento_origen_id, 
                :sucursal_id, :centro_costo, :total_debe, :total_haber, :estado, 
                :es_automatico, :es_ajuste, :codigo_libro, :codigo_plan_contable, :created_by)
                RETURNING id
            """),
            {
                "empresa_id": str(compra_db.empresa_id),
                "periodo_id": periodo.id,
                "numero_asiento": nuevo_numero,
                "tipo_asiento": "OPERATIVO",
                "fecha_contable": compra_db.fecha_emision,
                "glosa": f"Compra {compra_db.serie}-{compra_db.numero} - {proveedor.razon_social}",
                "glosa_detallada": f"Compra a {proveedor.razon_social}",
                "origen": "COMPRA",
                "documento_origen_type": "compra",
                "documento_origen_id": compra_db.id,
                "sucursal_id": compra_db.sucursal_id,
                "centro_costo": None,
                "total_debe": float(compra_db.importe_total),
                "total_haber": float(compra_db.importe_total),
                "estado": "APROBADO",
                "es_automatico": True,
                "es_ajuste": False,
                "codigo_libro": None,
                "codigo_plan_contable": "01",
                "created_by": compra_db.usuario_id or 1,
            },
        )
        row = result.fetchone()
        asiento_id = row[0]

        # Líneas del asiento (Doble Partida)
        lineas = []

        for i, linea_gasto in enumerate(lineas_gastos, 1):
            linea = AsientoLinea(
                asiento_id=asiento_id,
                linea=i,
                cuenta_codigo=linea_gasto["cuenta_codigo"],
                cuenta_nombre=linea_gasto["descripcion"],
                debe=Decimal(str(linea_gasto["debe"])),
                haber=Decimal("0"),
                glosa_linea=linea_gasto["descripcion"],
            )
            lineas.append(linea)

        if total_igv > 0:
            linea_igv = AsientoLinea(
                asiento_id=asiento_id,
                linea=len(lineas) + 1,
                cuenta_codigo="40111",
                cuenta_nombre="IGV POR PAGAR",
                debe=Decimal("0"),
                haber=total_igv,
                glosa_linea="IGV de la compra",
            )
            lineas.append(linea_igv)

        # Proveedores (HABER)
        linea_proveedor = AsientoLinea(
            asiento_id=asiento_id,
            linea=len(lineas) + 1,
            cuenta_codigo="4211",
            cuenta_nombre=f"Proveedores - {proveedor.razon_social[:30]}",
            debe=Decimal("0"),
            haber=compra_db.importe_total - total_igv,
            glosa_linea=f"Compra a {proveedor.razon_social}",
        )
        lineas.append(linea_proveedor)

        for linea in lineas:
            db.add(linea)

        await db.commit()
        return asiento_id
