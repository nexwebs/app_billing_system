"""
Caso de uso: Registrar Venta
Sigue Clean Architecture - solo orquesta
"""

from uuid import UUID
from decimal import Decimal
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.venta import Venta, DetalleVentaItem
from app.repositories import cliente_repository, producto_repository, venta_repository
from app.core import ValidationError, BusinessRuleError


async def registrar_venta(
    db: AsyncSession,
    *,
    empresa_id: UUID,
    sucursal_id: int,
    tipo_comprobante: str,
    serie: str,
    numero: str,
    cliente_id: int,
    items: List[dict],
    forma_pago: str = "01",
    tipo_pago: str = "CONTADO",
) -> Venta:
    """
    Caso de uso: Registrar una venta.

    Flujo:
    1. Obtener datos del cliente
    2. Validar stock de productos
    3. Crear entidad Venta con items
    4. Calcular totales (lógica en entidad)
    5. Actualizar stock (lógica en entidad)
    6. Persistir venta
    """
    # 1. Obtener cliente
    cliente = await cliente_repository.get(db, cliente_id)
    if not cliente:
        raise ValidationError("Cliente no encontrado")

    # 2. Validar productos y stock
    for item_data in items:
        producto = await producto_repository.get(db, item_data["producto_id"])
        if not producto:
            raise ValidationError(f"Producto {item_data['producto_id']} no existe")

        if not producto.activo:
            raise ValidationError(f"Producto {producto.codigo} está inactivo")

        # Validar stock disponible (lógica en entidad)
        cantidad = Decimal(str(item_data["cantidad"]))
        if not producto.hay_stock_disponible(cantidad):
            raise BusinessRuleError(
                f"Stock insuficiente para {producto.descripcion}. "
                f"Disponible: {producto.stock_disponible}, Solicitado: {cantidad}"
            )

    # 3. Crear items de venta
    detalle_items = []
    for item_data in items:
        producto = await producto_repository.get(db, item_data["producto_id"])

        item = DetalleVentaItem(
            producto_id=item_data["producto_id"],
            cantidad=Decimal(str(item_data["cantidad"])),
            precio_unitario=Decimal(str(item_data["precio_unitario"])),
            valor_unitario=Decimal(
                str(item_data.get("valor_unitario", item_data["precio_unitario"]))
            ),
            codigo_afectacion_igv=item_data.get("codigo_afectacion_igv", "10"),
            descuento_porcentaje=Decimal(str(item_data.get("descuento_porcentaje", 0))),
            es_gratuito=item_data.get("es_gratuito", False),
            descripcion=item_data.get("descripcion", producto.descripcion),
        )
        detalle_items.append(item)

    # 4. Crear entidad Venta (lógica de cálculo en __post_init__)
    venta = Venta(
        empresa_id=empresa_id,
        sucursal_id=sucursal_id,
        tipo_comprobante=tipo_comprobante,
        serie=serie,
        numero=numero,
        cliente_id=cliente_id,
        tipo_documento_cliente=cliente.tipo_documento,
        numero_documento_cliente=cliente.numero_documento,
        nombre_cliente=cliente.razon_social,
        forma_pago=forma_pago,
        tipo_pago=tipo_pago,
        detalles=detalle_items,
        importe_total=Decimal("0"),  # Se calculará en calcular_totales()
    )

    # Calcular totales automáticamente
    venta.calcular_totales()

    # 5. Actualizar stock de productos (lógica de negocio)
    for item_data in items:
        producto = await producto_repository.get(db, item_data["producto_id"])
        cantidad = Decimal(str(item_data["cantidad"]))
        producto.descontar_stock(cantidad)

        # Persistir cambio de stock
        await producto_repository.update(
            db,
            db_obj=producto,
            obj_in={
                "stock_actual": producto.stock_actual,
                "stock_disponible": producto.stock_disponible,
            },
        )

    # 6. Persistir via repository (el repositorio traduce Entity -> ORM)
    db_venta = await venta_repository.create_from_entity(db, venta)
    await db.commit()

    # 7. Retornar nueva entidad con ID y timestamps asignados
    venta_con_id = Venta(
        id=db_venta.id,
        empresa_id=venta.empresa_id,
        sucursal_id=venta.sucursal_id,
        tipo_comprobante=venta.tipo_comprobante,
        serie=venta.serie,
        numero=venta.numero,
        cliente_id=venta.cliente_id,
        tipo_documento_cliente=venta.tipo_documento_cliente,
        numero_documento_cliente=venta.numero_documento_cliente,
        nombre_cliente=venta.nombre_cliente,
        direccion_cliente=venta.direccion_cliente,
        email_cliente=venta.email_cliente,
        telefono_cliente=venta.telefono_cliente,
        numero_correlativo_interno=venta.numero_correlativo_interno,
        fecha_emision=venta.fecha_emision,
        hora_emision=venta.hora_emision,
        fecha_vencimiento=venta.fecha_vencimiento,
        moneda=venta.moneda,
        tipo_cambio=venta.tipo_cambio,
        forma_pago=venta.forma_pago,
        tipo_pago=venta.tipo_pago,
        subtotal_gravado=venta.subtotal_gravado,
        igv_gravado=venta.igv_gravado,
        subtotal_exonerado=venta.subtotal_exonerado,
        subtotal_inafecto=venta.subtotal_inafecto,
        subtotal_gratuito=venta.subtotal_gratuito,
        isc=venta.isc,
        icbper=venta.icbper,
        descuento_global=venta.descuento_global,
        descuento_porcentaje=venta.descuento_porcentaje,
        total_otros_cargos=venta.total_otros_cargos,
        redondeo=venta.redondeo,
        total_letras=venta.total_letras,
        tipo_operacion=venta.tipo_operacion,
        placa_vehiculo=venta.placa_vehiculo,
        orden_compra=venta.orden_compra,
        guia_remision=venta.guia_remision,
        condiciones_pago=venta.condiciones_pago,
        detraccion_aplicable=venta.detraccion_aplicable,
        codigo_detraccion=venta.codigo_detraccion,
        monto_detraccion=venta.monto_detraccion,
        porcentaje_detraccion=venta.porcentaje_detraccion,
        percepcion_aplicable=venta.percepcion_aplicable,
        monto_percepcion=venta.monto_percepcion,
        almacen_id=venta.almacen_id,
        vendedor_id=venta.vendedor_id,
        cajero_id=venta.cajero_id,
        usuario_id=venta.usuario_id,
        caja_id=venta.caja_id,
        detalles=venta.detalles,
        estado=venta.estado,
        estado_sunat=venta.estado_sunat,
        codigo_respuesta_sunat=venta.codigo_respuesta_sunat,
        mensaje_respuesta_sunat=venta.mensaje_respuesta_sunat,
        anulado=venta.anulado,
        motivo_anulacion=venta.motivo_anulacion,
        fecha_anulacion=venta.fecha_anulacion,
        usuario_anulacion_id=venta.usuario_anulacion_id,
        observaciones=venta.observaciones,
        notas_internas=venta.notas_internas,
        metadata=venta.metadata,
        importe_total=venta.importe_total,
        created_at=db_venta.created_at,
    )

    return venta_con_id
