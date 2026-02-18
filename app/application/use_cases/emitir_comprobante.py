"""
Caso de uso: Emitir Comprobante de Venta (Facturación SUNAT)
Genera y firma el comprobante electrónico.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID
import os
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.venta import Venta, DetalleVentaItem
from app.domain.entities.empresa import Empresa
from app.domain.value_objects.tipo_comprobante import TipoComprobante
from app.domain.value_objects.estado_sunat import EstadoSunat
from app.repositories import (
    venta_repository,
    serie_comprobante_repository,
    cliente_repository,
    empresa_repository,
)
from app.core.exceptions import ValidationError
from app.domain.services import (
    GeneradorXMLService,
    FirmadorDigitalService,
    GeneradorPDFService,
)


@dataclass
class ItemComprobanteRequest:
    """DTO para ítems del comprobante."""

    producto_id: int
    cantidad: float
    precio_unitario: float
    descripcion: Optional[str] = None
    codigo_afectacion_igv: str = "10"  # 10=Gravado
    es_gratuito: bool = False
    descuento_porcentaje: float = 0
    lote_id: Optional[int] = None


@dataclass
class EmitirComprobanteRequest:
    """DTO para solicitud de emisión de comprobante."""

    empresa_id: UUID
    sucursal_id: int
    tipo_comprobante: str  # 01=Factura, 03=Boleta
    cliente_id: int
    items: List[ItemComprobanteRequest]
    forma_pago: str = "01"  # 01=Contado
    tipo_pago: str = "CONTADO"
    moneda: str = "PEN"
    tipo_cambio: float = 1.0
    observaciones: Optional[str] = None
    condiciones_pago: Optional[str] = None
    medio_pago_id: Optional[int] = None  # Medio de pago predeterminado
    usuario_id: Optional[int] = None  # Usuario que crea el comprobante
    caja_id: Optional[int] = None  # Caja para ventas al contado


class EmitirComprobanteUseCase:
    """
    Caso de uso para emitir un comprobante de venta.

    Flujo:
    1. Obtiene serie y número correlativo
    2. Crea la entidad Venta
    3. Genera XML UBL 2.1
    4. Firma digitalmente
    5. Persiste con datos SUNAT
    """

    def __init__(
        self,
        generador_xml: Optional[GeneradorXMLService] = None,
        firmador: Optional[FirmadorDigitalService] = None,
        generador_pdf: Optional[GeneradorPDFService] = None,
    ):
        self._generador_xml = generador_xml
        self._firmador = firmador
        self._generador_pdf = generador_pdf
        print(
            f"[DEBUG] EmitirComprobanteUseCase.__init__: generador_xml={type(generador_xml).__name__ if generador_xml else None}, firmador={type(firmador).__name__ if firmador else None}, generador_pdf={type(generador_pdf).__name__ if generador_pdf else None}"
        )

    async def execute(
        self,
        db: AsyncSession,
        request: EmitirComprobanteRequest,
    ) -> Venta:
        """
        Ejecuta el caso de uso de emisión.

        Args:
            db: Sesión de base de datos
            request: Datos del comprobante a emitir

        Returns:
            Entidad Venta creada y firmada

        Raises:
            ValidationError: Si los datos no son válidos
        """
        print(
            f"[DEBUG] EmitirComprobanteUseCase.execute called, generador={self._generador_xml}, firmador={self._firmador}, generador_pdf={self._generador_pdf}"
        )
        print(f"[DEBUG] PDF Service available: {self._generador_pdf is not None}")
        # 1. Validar tipo de comprobante
        tipo_comp = TipoComprobante.from_string(request.tipo_comprobante)

        # 2. Obtener cliente
        cliente = await cliente_repository.get(db, request.cliente_id)
        if not cliente:
            raise ValidationError(f"Cliente {request.cliente_id} no encontrado")

        # 2.5 Obtener empresa emisora
        empresa_model = await empresa_repository.get(db, str(request.empresa_id))
        if not empresa_model:
            raise ValidationError(f"Empresa {request.empresa_id} no encontrada")
        # Convertir modelo a entidad de dominio (extraer valores de Column)
        empresa_entity = Empresa(
            ruc=str(empresa_model.ruc),
            razon_social=str(empresa_model.razon_social),
            nombre_comercial=str(empresa_model.nombre_comercial)
            if empresa_model.nombre_comercial
            else None,
            direccion_fiscal=str(empresa_model.direccion_fiscal)
            if empresa_model.direccion_fiscal
            else None,
            ubigeo=str(empresa_model.ubigeo) if empresa_model.ubigeo else None,
            departamento=str(empresa_model.departamento)
            if empresa_model.departamento
            else None,
            provincia=str(empresa_model.provincia) if empresa_model.provincia else None,
            distrito=str(empresa_model.distrito) if empresa_model.distrito else None,
            urbanizacion=str(empresa_model.urbanizacion)
            if empresa_model.urbanizacion
            else None,
            telefono=str(empresa_model.telefono) if empresa_model.telefono else None,
            email=str(empresa_model.email) if empresa_model.email else None,
            web=str(empresa_model.web) if empresa_model.web else None,
            logo_url=str(empresa_model.logo_url) if empresa_model.logo_url else None,
            usuario_sol=str(empresa_model.usuario_sol)
            if empresa_model.usuario_sol
            else None,
            regimen_sunat=str(empresa_model.regimen_sunat)
            if empresa_model.regimen_sunat
            else "GENERAL",
            sistema_emision=str(empresa_model.sistema_emision)
            if empresa_model.sistema_emision
            else "ONLINE",
            representante_legal=str(empresa_model.representante_legal)
            if empresa_model.representante_legal
            else None,
            tipo_contribuyente=str(empresa_model.tipo_contribuyente)
            if empresa_model.tipo_contribuyente
            else None,
            estado_contribuyente=str(empresa_model.estado_contribuyente)
            if empresa_model.estado_contribuyente
            else None,
            condicion_contribuyente=str(empresa_model.condicion_contribuyente)
            if empresa_model.condicion_contribuyente
            else None,
            agente_retencion=bool(empresa_model.agente_retencion),
            agente_percepcion=bool(empresa_model.agente_percepcion),
            buen_contribuyente=bool(empresa_model.buen_contribuyente),
            fecha_inicio_actividades=empresa_model.fecha_inicio_actividades,
            activo=bool(empresa_model.activo),
        )

        # 3. Validar que el cliente tenga RUC para facturas
        if tipo_comp.requiere_ruc and cliente.tipo_documento != "6":
            raise ValidationError(
                "Las facturas requieren cliente con RUC (tipo_documento=6)"
            )

        # 4. Obtener serie y número correlativo
        serie, numero = await serie_comprobante_repository.obtener_serie_y_numero(
            db,
            empresa_id=str(request.empresa_id),
            tipo_comprobante=request.tipo_comprobante,
            sucursal_id=request.sucursal_id,
        )

        # 5. Crear ítems de venta
        detalles = self._crear_detalles(request.items)

        # 6. Crear entidad Venta (importe_total=0, se calculará después)
        venta = Venta(
            empresa_id=request.empresa_id,
            sucursal_id=request.sucursal_id,
            tipo_comprobante=request.tipo_comprobante,
            serie=serie,
            numero=str(numero).zfill(8),
            cliente_id=request.cliente_id,
            tipo_documento_cliente=cliente.tipo_documento,
            numero_documento_cliente=cliente.numero_documento,
            nombre_cliente=cliente.razon_social,
            importe_total=Decimal("0"),
            direccion_cliente=cliente.direccion,
            email_cliente=cliente.email,
            telefono_cliente=cliente.telefono or cliente.celular,
            forma_pago=request.forma_pago,
            tipo_pago=request.tipo_pago,
            moneda=request.moneda,
            tipo_cambio=Decimal(str(request.tipo_cambio)),
            observaciones=request.observaciones,
            condiciones_pago=request.condiciones_pago,
            detalles=detalles,
            estado="GENERADO",
            estado_sunat=EstadoSunat.GENERADO.value,
            usuario_id=request.usuario_id,
            caja_id=request.caja_id,
        )

        # 7. Calcular totales
        venta.calcular_totales()

        # 8. Generar XML si tenemos el servicio
        print(
            f"[DEBUG] XML generation: has generador={self._generador_xml is not None}, has firmador={self._firmador is not None}"
        )
        if self._generador_xml:
            xml_generado = self._generador_xml.generar(venta)
            print(
                f"[DEBUG] XML generated: {len(xml_generado) if xml_generado else 0} chars"
            )
            venta.xml_generado = xml_generado

            # 9. Firmar XML si tenemos el firmador
            if self._firmador and xml_generado:
                try:
                    xml_firmado = self._firmador.firmar(xml_generado)
                    print(
                        f"[DEBUG] XML signed: {len(xml_firmado) if xml_firmado else 0} chars"
                    )
                    hash_cpe = self._firmador.calcular_hash(xml_firmado)

                    venta.xml_firmado = xml_firmado
                    venta.hash_cpe = hash_cpe
                except Exception as e:
                    print(f"[ERROR] Error firmando XML: {e}")
                    import traceback

                    traceback.print_exc()
                    # NO continuar sin firma - lanzar error para evitar crear comprobante inválido
                    raise ValidationError(f"Error al firmar el comprobante: {str(e)}")

                # 9.5 Generar PDF si tenemos el servicio
                print(
                    f"[DEBUG PDF] generador_pdf={self._generador_pdf}, xml_firmado={'yes' if xml_firmado else 'no'}, empresa_entity={'yes' if empresa_entity else 'no'}"
                )
                if self._generador_pdf and xml_firmado and empresa_entity:
                    print("[DEBUG] Generando PDF...")
                    try:
                        pdf_bytes = self._generador_pdf.generar(
                            venta, empresa_entity, xml_firmado
                        )
                        print(f"[DEBUG] PDF bytes generados: {len(pdf_bytes)} bytes")
                        # Guardar PDF en sistema de archivos
                        project_root = Path(__file__).parent.parent.parent.parent
                        pdfs_dir = project_root / "uploads" / "pdfs"
                        pdfs_dir.mkdir(parents=True, exist_ok=True)
                        print(f"[DEBUG] PDF directory: {pdfs_dir}")

                        # Nombre del archivo
                        pdf_filename = (
                            f"{empresa_entity.ruc}_{venta.serie}_{venta.numero}.pdf"
                        )
                        pdf_path = pdfs_dir / pdf_filename
                        print(f"[DEBUG] PDF path: {pdf_path}")

                        with open(pdf_path, "wb") as f:
                            f.write(pdf_bytes)

                        # Asignar URL relativa
                        venta.pdf_url = f"/uploads/pdfs/{pdf_filename}"
                        print(f"[DEBUG] PDF guardado en: {venta.pdf_url}")
                    except Exception as e:
                        print(f"[ERROR] Error generando PDF: {e}")
                        import traceback

                        traceback.print_exc()
                        # No fallar la emisión por error en PDF
                        venta.pdf_url = None
                else:
                    print(
                        f"[DEBUG PDF] Condiciones no cumplidas: generador_pdf={self._generador_pdf is not None}, xml_firmado={bool(xml_firmado)}, empresa_entity={bool(empresa_entity)}"
                    )

        # 10. Persistir
        db_venta = await venta_repository.create_from_entity(db, venta)

        # 10.5 Crear registro de crédito si es a crédito
        if request.forma_pago == "02" or request.tipo_pago.upper() == "CREDITO":
            from app.infrastructure.database.models import Credito
            from datetime import timedelta
            import re

            # Calcular días de crédito desde condiciones_pago
            dias_credito = 30
            fecha_vencimiento = venta.fecha_emision + timedelta(days=dias_credito)
            if request.condiciones_pago:
                match = re.search(
                    r"(\d+)\s*(d[ií]a|d)", request.condiciones_pago, re.IGNORECASE
                )
                if match:
                    dias_credito = int(match.group(1))
                    fecha_vencimiento = venta.fecha_emision + timedelta(
                        days=dias_credito
                    )

            credito = Credito(
                venta_id=db_venta.id,
                cliente_id=venta.cliente_id,
                monto_total=venta.importe_total,
                monto_pagado=Decimal("0"),
                monto_pendiente=venta.importe_total,
                fecha_credito=venta.fecha_emision.date()
                if hasattr(venta.fecha_emision, "date")
                else venta.fecha_emision,
                fecha_vencimiento=fecha_vencimiento,
                dias_credito=dias_credito,
                estado="PENDIENTE",
            )
            db.add(credito)

        await db.commit()

        # 11. Retornar entidad actualizada
        return self._reconstruir_venta_con_id(venta, db_venta)

    def _crear_detalles(
        self,
        items: List[ItemComprobanteRequest],
    ) -> List[DetalleVentaItem]:
        """Convierte DTOs de ítems a entidades de dominio."""
        detalles = []

        for item in items:
            # Calcular valor unitario (precio sin IGV)
            precio_unitario = Decimal(str(item.precio_unitario))
            if item.codigo_afectacion_igv == "10":  # Gravado
                valor_unitario = precio_unitario / Decimal("1.18")
            else:
                valor_unitario = precio_unitario

            detalle = DetalleVentaItem(
                producto_id=item.producto_id,
                cantidad=Decimal(str(item.cantidad)),
                precio_unitario=precio_unitario,
                valor_unitario=valor_unitario.quantize(Decimal("0.000001")),
                codigo_afectacion_igv=item.codigo_afectacion_igv,
                es_gratuito=item.es_gratuito,
                descuento_porcentaje=Decimal(str(item.descuento_porcentaje)),
                lote_id=item.lote_id,
                descripcion=item.descripcion,
            )
            detalles.append(detalle)

        return detalles

    def _reconstruir_venta_con_id(
        self,
        venta: Venta,
        db_venta,
    ) -> Venta:
        """Reconstruye la entidad Venta con el ID asignado por la BD."""
        # Crear nueva instancia con todos los campos actualizados
        return Venta(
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
            forma_pago=venta.forma_pago,
            tipo_pago=venta.tipo_pago,
            moneda=venta.moneda,
            tipo_cambio=venta.tipo_cambio,
            subtotal_gravado=venta.subtotal_gravado,
            igv_gravado=venta.igv_gravado,
            subtotal_exonerado=venta.subtotal_exonerado,
            subtotal_inafecto=venta.subtotal_inafecto,
            importe_total=venta.importe_total,
            observaciones=venta.observaciones,
            condiciones_pago=venta.condiciones_pago,
            detalles=venta.detalles,
            estado=venta.estado,
            estado_sunat=venta.estado_sunat,
            xml_generado=venta.xml_generado,
            xml_firmado=venta.xml_firmado,
            hash_cpe=venta.hash_cpe,
            pdf_url=venta.pdf_url,
            created_at=db_venta.created_at,
            caja_id=venta.caja_id,
        )
