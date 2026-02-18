"""
Servicio para generación automática de asientos contables
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.infrastructure.database.models import (
    AsientoContable,
    AsientoLinea,
    Venta,
    Caja,
    PeriodoContable,
    CuentaDefecto,
)


class AsientoContableService:
    """Servicio para generar asientos contables automáticos"""

    @staticmethod
    async def generar_asiento_venta(
        db: AsyncSession,
        venta,
        usuario_id: int,
        caja: Optional[Caja] = None,
    ) -> Optional[AsientoContable]:
        """
        Genera el asiento contable para una venta

        Venta al contado:
        - DEBE: Caja (10) - Monto total recibido
        - HABER: Ventas (70) - Monto gravado
        - HABER: IGV (40) - Monto del IGV

        Venta al crédito:
        - DEBE: Clientes/Cuentas por cobrar (12) - Monto total
        - HABER: Ventas (70) - Monto gravado
        - HABER: IGV (40) - Monto del IGV
        """
        try:
            # Obtener el período contable activo para la fecha de la venta
            periodo_result = await db.execute(
                select(PeriodoContable).where(
                    PeriodoContable.empresa_id == venta.empresa_id,
                    PeriodoContable.fecha_inicio <= venta.fecha_emision,
                    PeriodoContable.fecha_fin >= venta.fecha_emision,
                    PeriodoContable.estado == "ABIERTO",
                )
            )
            periodo = periodo_result.scalar_one_or_none()

            if not periodo:
                print(
                    f"[ASIENTO] No se encontró período contable abierto para la fecha {venta.fecha_emision}"
                )
                return None

            # Obtener cuentas por defecto de la empresa
            cuentas_defecto_result = await db.execute(
                select(CuentaDefecto).where(
                    CuentaDefecto.empresa_id == venta.empresa_id
                )
            )
            cuentas_defecto = cuentas_defecto_result.scalar_one_or_none()

            # Determinar tipo de venta
            es_contado = caja is not None

            # Usar cuenta de caja o clientes según el tipo de venta
            if es_contado:
                cuenta_debe = caja.cuenta_contable or (
                    cuentas_defecto.caja_general if cuentas_defecto else "1011"
                )
                nombre_cuenta_debe = "CAJA - EFECTIVO EN SOLES"
                glosa_detallada = f"Venta al contado registrada en {caja.nombre}. Cliente: {venta.nombre_cliente}"
            else:
                cuenta_debe = cuentas_defecto.clientes if cuentas_defecto else "121"
                nombre_cuenta_debe = "CUENTAS POR COBRAR COMERCIALES"
                glosa_detallada = f"Venta al crédito - Factura por cobrar. Cliente: {venta.nombre_cliente}"

            cuenta_ventas = (
                cuentas_defecto.ventas_gravadas if cuentas_defecto else "7011"
            )
            cuenta_igv = cuentas_defecto.igv_ventas if cuentas_defecto else "4011"

            # Calcular montos
            total = (
                Decimal(str(venta.importe_total))
                if venta.importe_total
                else Decimal("0")
            )
            # Usar igv_gravado (campo correcto del modelo Venta)
            igv = (
                Decimal(str(venta.igv_gravado))
                if hasattr(venta, "igv_gravado") and venta.igv_gravado
                else Decimal("0")
            )
            # Usar subtotal_gravado (campo correcto del modelo Venta)
            gravado = (
                Decimal(str(venta.subtotal_gravado))
                if hasattr(venta, "subtotal_gravado") and venta.subtotal_gravado
                else (total - igv)
            )

            # Generar número de asiento
            numero_asiento = await AsientoContableService._generar_numero_asiento(
                db, venta.empresa_id, periodo.id
            )

            # Crear el asiento contable
            asiento = AsientoContable(
                empresa_id=venta.empresa_id,
                periodo_id=periodo.id,
                numero_asiento=numero_asiento,
                tipo_asiento="OPERATIVO",
                fecha_contable=venta.fecha_emision.date()
                if hasattr(venta.fecha_emision, "date")
                else venta.fecha_emision,
                glosa=f"Venta {venta.serie}-{venta.numero} - {venta.nombre_cliente}",
                glosa_detallada=glosa_detallada,
                origen="VENTA",
                documento_origen_type="VENTA",
                documento_origen_id=venta.id,
                sucursal_id=venta.sucursal_id,
                total_debe=total,
                total_haber=total,
                # diferencia es GENERATED ALWAYS en la BD, no se asigna
                estado="APROBADO",  # Automáticamente aprobado
                es_automatico=True,
                created_by=usuario_id,
                approved_by=usuario_id,
                fecha_aprobacion=datetime.now(),
            )
            db.add(asiento)
            await db.flush()  # Para obtener el ID del asiento

            # Crear líneas del asiento
            lineas = []

            # Línea 1: DEBE - Caja (10) o Clientes (12)
            lineas.append(
                AsientoLinea(
                    asiento_id=asiento.id,
                    linea=1,
                    cuenta_codigo=cuenta_debe,
                    cuenta_nombre=nombre_cuenta_debe,
                    debe=total,
                    haber=Decimal("0"),
                    moneda=venta.moneda or "PEN",
                    glosa_linea=f"{'Ingreso' if es_contado else 'Cuenta por cobrar'} por venta {venta.serie}-{venta.numero}",
                )
            )

            # Línea 2: HABER - Ventas (70)
            if gravado > 0:
                lineas.append(
                    AsientoLinea(
                        asiento_id=asiento.id,
                        linea=2,
                        cuenta_codigo=cuenta_ventas,
                        cuenta_nombre="VENTAS GRAVADAS",
                        debe=Decimal("0"),
                        haber=gravado,
                        moneda=venta.moneda or "PEN",
                        glosa_linea=f"Venta gravada {venta.serie}-{venta.numero}",
                    )
                )

            # Línea 3: HABER - IGV (40)
            if igv > 0:
                lineas.append(
                    AsientoLinea(
                        asiento_id=asiento.id,
                        linea=3,
                        cuenta_codigo=cuenta_igv,
                        cuenta_nombre="IGV - CUENTA PROPIA",
                        debe=Decimal("0"),
                        haber=igv,
                        moneda=venta.moneda or "PEN",
                        glosa_linea=f"IGV generado en venta {venta.serie}-{venta.numero}",
                    )
                )

            for linea in lineas:
                db.add(linea)

            # Actualizar la venta con el ID del asiento
            venta.asiento_id = asiento.id

            tipo_venta = "contado" if es_contado else "crédito"
            print(
                f"[ASIENTO] Asiento contable #{numero_asiento} generado para venta al {tipo_venta} {venta.serie}-{venta.numero}"
            )
            return asiento

        except Exception as e:
            print(f"[ASIENTO] Error generando asiento contable: {e}")
            import traceback

            traceback.print_exc()
            return None

    @staticmethod
    async def generar_asiento_cobro_cliente(
        db: AsyncSession,
        venta: Venta,
        caja: Caja,
        monto: Decimal,
        usuario_id: int,
    ) -> Optional[AsientoContable]:
        """
        Genera el asiento contable para el cobro de una factura por cobrar

        Asiento:
        - DEBE: Caja (10) - Monto recibido
        - HABER: Clientes/Cuentas por cobrar (12) - Monto recibido
        """
        try:
            # Obtener el período contable activo
            periodo_result = await db.execute(
                select(PeriodoContable).where(
                    PeriodoContable.empresa_id == venta.empresa_id,
                    PeriodoContable.fecha_inicio <= datetime.now().date(),
                    PeriodoContable.fecha_fin >= datetime.now().date(),
                    PeriodoContable.estado == "ABIERTO",
                )
            )
            periodo = periodo_result.scalar_one_or_none()

            if not periodo:
                print(f"[ASIENTO] No se encontró período contable abierto")
                return None

            # Obtener cuentas por defecto
            cuentas_defecto_result = await db.execute(
                select(CuentaDefecto).where(
                    CuentaDefecto.empresa_id == venta.empresa_id
                )
            )
            cuentas_defecto = cuentas_defecto_result.scalar_one_or_none()

            cuenta_caja = caja.cuenta_contable or (
                cuentas_defecto.caja_general if cuentas_defecto else "1011"
            )
            cuenta_clientes = cuentas_defecto.clientes if cuentas_defecto else "121"

            # Generar número de asiento
            numero_asiento = await AsientoContableService._generar_numero_asiento(
                db, venta.empresa_id, periodo.id
            )

            # Crear el asiento contable
            asiento = AsientoContable(
                empresa_id=venta.empresa_id,
                periodo_id=periodo.id,
                numero_asiento=numero_asiento,
                tipo_asiento="OPERATIVO",
                fecha_contable=datetime.now().date(),
                glosa=f"Cobro factura {venta.serie}-{venta.numero} - {venta.nombre_cliente}",
                glosa_detallada=f"Cobro de factura por cobrar en {caja.nombre}. Cliente: {venta.nombre_cliente}",
                origen="COBRO",
                documento_origen_type="VENTA",
                documento_origen_id=venta.id,
                sucursal_id=venta.sucursal_id,
                total_debe=monto,
                total_haber=monto,
                # diferencia es GENERATED ALWAYS en la BD, no se asigna
                estado="APROBADO",
                es_automatico=True,
                created_by=usuario_id,
                approved_by=usuario_id,
                fecha_aprobacion=datetime.now(),
            )
            db.add(asiento)
            await db.flush()

            # Línea 1: DEBE - Caja
            db.add(
                AsientoLinea(
                    asiento_id=asiento.id,
                    linea=1,
                    cuenta_codigo=cuenta_caja,
                    cuenta_nombre="CAJA - EFECTIVO EN SOLES",
                    debe=monto,
                    haber=Decimal("0"),
                    moneda=venta.moneda or "PEN",
                    glosa_linea=f"Cobro factura {venta.serie}-{venta.numero}",
                )
            )

            # Línea 2: HABER - Clientes
            db.add(
                AsientoLinea(
                    asiento_id=asiento.id,
                    linea=2,
                    cuenta_codigo=cuenta_clientes,
                    cuenta_nombre="CUENTAS POR COBRAR COMERCIALES",
                    debe=Decimal("0"),
                    haber=monto,
                    moneda=venta.moneda or "PEN",
                    glosa_linea=f"Cancelación cuenta por cobrar {venta.serie}-{venta.numero}",
                )
            )

            print(
                f"[ASIENTO] Asiento contable #{numero_asiento} generado para cobro de factura {venta.serie}-{venta.numero}"
            )
            return asiento

        except Exception as e:
            print(f"[ASIENTO] Error generando asiento de cobro: {e}")
            import traceback

            traceback.print_exc()
            return None

    @staticmethod
    async def generar_asiento_compra(
        db: AsyncSession,
        compra,
        usuario_id: int,
        caja: Optional[Caja] = None,
    ) -> Optional[AsientoContable]:
        """
        Genera el asiento contable para una compra

        Compra al contado (con caja):
        - DEBE: Compras (60) - Monto gravado
        - DEBE: IGV (40) - Monto del IGV
        - HABER: Caja (10) - Monto total pagado

        Compra al crédito (sin caja):
        - DEBE: Compras (60) - Monto gravado
        - DEBE: IGV (40) - Monto del IGV
        - HABER: Proveedores/Cuentas por pagar (42) - Monto total
        """
        try:
            from app.infrastructure.database.models import Compra

            # Obtener el período contable activo para la fecha de la compra
            periodo_result = await db.execute(
                select(PeriodoContable).where(
                    PeriodoContable.empresa_id == compra.empresa_id,
                    PeriodoContable.fecha_inicio <= compra.fecha_emision,
                    PeriodoContable.fecha_fin >= compra.fecha_emision,
                    PeriodoContable.estado == "ABIERTO",
                )
            )
            periodo = periodo_result.scalar_one_or_none()

            if not periodo:
                print(
                    f"[ASIENTO] No se encontró período contable abierto para la fecha {compra.fecha_emision}"
                )
                return None

            # Obtener cuentas por defecto de la empresa
            cuentas_defecto_result = await db.execute(
                select(CuentaDefecto).where(
                    CuentaDefecto.empresa_id == compra.empresa_id
                )
            )
            cuentas_defecto = cuentas_defecto_result.scalar_one_or_none()

            # Determinar tipo de compra
            es_contado = caja is not None

            # Usar cuenta de caja o proveedores según el tipo de compra
            if es_contado:
                cuenta_haber = caja.cuenta_contable or (
                    cuentas_defecto.caja_general if cuentas_defecto else "1011"
                )
                nombre_cuenta_haber = "CAJA - EFECTIVO EN SOLES"
                glosa_detallada = f"Compra al contado pagada desde {caja.nombre}. Proveedor: {compra.nombre_proveedor}"
            else:
                cuenta_haber = cuentas_defecto.proveedores if cuentas_defecto else "421"
                nombre_cuenta_haber = "CUENTAS POR PAGAR COMERCIALES"
                glosa_detallada = f"Compra al crédito - Factura por pagar. Proveedor: {compra.nombre_proveedor}"

            cuenta_compras = cuentas_defecto.costo_ventas if cuentas_defecto else "6011"
            cuenta_igv = cuentas_defecto.igv_compras if cuentas_defecto else "4012"

            # Calcular montos
            total = (
                Decimal(str(compra.importe_total))
                if compra.importe_total
                else Decimal("0")
            )
            igv = Decimal(str(compra.total_igv)) if compra.total_igv else Decimal("0")
            gravado = (
                Decimal(str(compra.total_gravado))
                if compra.total_gravado
                else (total - igv)
            )

            # Generar número de asiento
            numero_asiento = await AsientoContableService._generar_numero_asiento(
                db, compra.empresa_id, periodo.id
            )

            # Crear el asiento contable
            asiento = AsientoContable(
                empresa_id=compra.empresa_id,
                periodo_id=periodo.id,
                numero_asiento=numero_asiento,
                tipo_asiento="OPERATIVO",
                fecha_contable=compra.fecha_emision.date()
                if hasattr(compra.fecha_emision, "date")
                else compra.fecha_emision,
                glosa=f"Compra {compra.serie}-{compra.numero} - {compra.nombre_proveedor}",
                glosa_detallada=glosa_detallada,
                origen="COMPRA",
                documento_origen_type="COMPRA",
                documento_origen_id=compra.id,
                sucursal_id=compra.sucursal_id,
                total_debe=total,
                total_haber=total,
                # diferencia es GENERATED ALWAYS en la BD, no se asigna
                estado="APROBADO",
                es_automatico=True,
                created_by=usuario_id,
                approved_by=usuario_id,
                fecha_aprobacion=datetime.now(),
            )
            db.add(asiento)
            await db.flush()

            # Crear líneas del asiento
            lineas = []

            # Línea 1: DEBE - Compras (60)
            if gravado > 0:
                lineas.append(
                    AsientoLinea(
                        asiento_id=asiento.id,
                        linea=1,
                        cuenta_codigo=cuenta_compras,
                        cuenta_nombre="COMPRAS",
                        debe=gravado,
                        haber=Decimal("0"),
                        moneda=compra.moneda or "PEN",
                        glosa_linea=f"Compra gravada {compra.serie}-{compra.numero}",
                    )
                )

            # Línea 2: DEBE - IGV (40)
            if igv > 0:
                lineas.append(
                    AsientoLinea(
                        asiento_id=asiento.id,
                        linea=2,
                        cuenta_codigo=cuenta_igv,
                        cuenta_nombre="IGV - CUENTA PROPIA",
                        debe=igv,
                        haber=Decimal("0"),
                        moneda=compra.moneda or "PEN",
                        glosa_linea=f"IGV en compra {compra.serie}-{compra.numero}",
                    )
                )

            # Línea 3: HABER - Caja (10) o Proveedores (42)
            lineas.append(
                AsientoLinea(
                    asiento_id=asiento.id,
                    linea=3,
                    cuenta_codigo=cuenta_haber,
                    cuenta_nombre=nombre_cuenta_haber,
                    debe=Decimal("0"),
                    haber=total,
                    moneda=compra.moneda or "PEN",
                    glosa_linea=f"{'Pago' if es_contado else 'Cuenta por pagar'} por compra {compra.serie}-{compra.numero}",
                )
            )

            for linea in lineas:
                db.add(linea)

            # Actualizar la compra con el ID del asiento
            compra.asiento_id = asiento.id

            tipo_compra = "contado" if es_contado else "crédito"
            print(
                f"[ASIENTO] Asiento contable #{numero_asiento} generado para compra al {tipo_compra} {compra.serie}-{compra.numero}"
            )
            return asiento

        except Exception as e:
            print(f"[ASIENTO] Error generando asiento contable de compra: {e}")
            import traceback

            traceback.print_exc()
            return None

    @staticmethod
    async def generar_asiento_pago_proveedor(
        db: AsyncSession,
        compra,
        caja: Caja,
        monto: Decimal,
        usuario_id: int,
    ) -> Optional[AsientoContable]:
        """
        Genera el asiento contable para el pago a un proveedor

        Asiento:
        - DEBE: Proveedores/Cuentas por pagar (42) - Monto pagado
        - HABER: Caja (10) - Monto pagado
        """
        try:
            # Obtener el período contable activo
            periodo_result = await db.execute(
                select(PeriodoContable).where(
                    PeriodoContable.empresa_id == compra.empresa_id,
                    PeriodoContable.fecha_inicio <= datetime.now().date(),
                    PeriodoContable.fecha_fin >= datetime.now().date(),
                    PeriodoContable.estado == "ABIERTO",
                )
            )
            periodo = periodo_result.scalar_one_or_none()

            if not periodo:
                print(f"[ASIENTO] No se encontró período contable abierto")
                return None

            # Obtener cuentas por defecto
            cuentas_defecto_result = await db.execute(
                select(CuentaDefecto).where(
                    CuentaDefecto.empresa_id == compra.empresa_id
                )
            )
            cuentas_defecto = cuentas_defecto_result.scalar_one_or_none()

            cuenta_caja = caja.cuenta_contable or (
                cuentas_defecto.caja_general if cuentas_defecto else "1011"
            )
            cuenta_proveedores = (
                cuentas_defecto.proveedores if cuentas_defecto else "421"
            )

            # Generar número de asiento
            numero_asiento = await AsientoContableService._generar_numero_asiento(
                db, compra.empresa_id, periodo.id
            )

            # Crear el asiento contable
            asiento = AsientoContable(
                empresa_id=compra.empresa_id,
                periodo_id=periodo.id,
                numero_asiento=numero_asiento,
                tipo_asiento="OPERATIVO",
                fecha_contable=datetime.now().date(),
                glosa=f"Pago factura {compra.serie}-{compra.numero} - {compra.nombre_proveedor}",
                glosa_detallada=f"Pago de factura por pagar desde {caja.nombre}. Proveedor: {compra.nombre_proveedor}",
                origen="PAGO",
                documento_origen_type="COMPRA",
                documento_origen_id=compra.id,
                sucursal_id=compra.sucursal_id,
                total_debe=monto,
                total_haber=monto,
                # diferencia es GENERATED ALWAYS en la BD, no se asigna
                estado="APROBADO",
                es_automatico=True,
                created_by=usuario_id,
                approved_by=usuario_id,
                fecha_aprobacion=datetime.now(),
            )
            db.add(asiento)
            await db.flush()

            # Línea 1: DEBE - Proveedores
            db.add(
                AsientoLinea(
                    asiento_id=asiento.id,
                    linea=1,
                    cuenta_codigo=cuenta_proveedores,
                    cuenta_nombre="CUENTAS POR PAGAR COMERCIALES",
                    debe=monto,
                    haber=Decimal("0"),
                    moneda=compra.moneda or "PEN",
                    glosa_linea=f"Cancelación cuenta por pagar {compra.serie}-{compra.numero}",
                )
            )

            # Línea 2: HABER - Caja
            db.add(
                AsientoLinea(
                    asiento_id=asiento.id,
                    linea=2,
                    cuenta_codigo=cuenta_caja,
                    cuenta_nombre="CAJA - EFECTIVO EN SOLES",
                    debe=Decimal("0"),
                    haber=monto,
                    moneda=compra.moneda or "PEN",
                    glosa_linea=f"Pago factura {compra.serie}-{compra.numero}",
                )
            )

            print(
                f"[ASIENTO] Asiento contable #{numero_asiento} generado para pago de factura {compra.serie}-{compra.numero}"
            )
            return asiento

        except Exception as e:
            print(f"[ASIENTO] Error generando asiento de pago: {e}")
            import traceback

            traceback.print_exc()
            return None

    @staticmethod
    async def _generar_numero_asiento(
        db: AsyncSession,
        empresa_id,
        periodo_id: int,
    ) -> str:
        """Genera un número único de asiento para el período"""
        # Buscar el último número de asiento del período
        result = await db.execute(
            select(func.count(AsientoContable.id)).where(
                AsientoContable.empresa_id == empresa_id,
                AsientoContable.periodo_id == periodo_id,
            )
        )
        count = result.scalar() or 0
        siguiente = count + 1

        return f"AS-{str(periodo_id).zfill(4)}-{str(siguiente).zfill(6)}"
