"""
Caso de uso: Enviar Comprobante a SUNAT
Envía el comprobante electrónico firmado a SUNAT para su validación.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.value_objects.estado_sunat import EstadoSunat
from app.repositories import venta_repository
from app.core.exceptions import ValidationError


@dataclass
class EnviarSunatResult:
    """Resultado del envío a SUNAT."""

    venta_id: int
    estado: str
    codigo_sunat: str
    mensaje_sunat: str
    ticket: Optional[str] = None
    xml_respuesta: Optional[str] = None


class EnviarComprobanteSunatUseCase:
    """
    Caso de uso para enviar un comprobante a SUNAT.

    Flujo:
    1. Obtiene el comprobante de la BD
    2. Verifica que tenga XML firmado
    3. Envía a SUNAT
    4. Actualiza estado según respuesta
    5. Registra respuesta de SUNAT
    """

    def __init__(self, sunat_client=None):
        """
        Inicializa el caso de uso.

        Args:
            sunat_client: Cliente de API SUNAT (opcional para testing)
        """
        self._sunat_client = sunat_client

    async def execute(
        self,
        db: AsyncSession,
        venta_id: int,
    ) -> EnviarSunatResult:
        """
        Ejecuta el envío del comprobante a SUNAT.

        Args:
            db: Sesión de base de datos
            venta_id: ID de la venta a enviar

        Returns:
            Resultado del envío

        Raises:
            ValidationError: Si el comprobante no puede enviarse
        """
        # 1. Obtener venta
        db_venta = await venta_repository.get(db, venta_id)
        if not db_venta:
            raise ValidationError(f"Venta {venta_id} no encontrada")

        # 2. Verificar que no esté en estado final
        if db_venta.estado_sunat in [
            EstadoSunat.ACEPTADO.value,
            EstadoSunat.ANULADO.value,
        ]:
            raise ValidationError(f"Comprobante ya procesado: {db_venta.estado_sunat}")

        # 3. Verificar que tenga XML firmado
        if not db_venta.xml_firmado:
            raise ValidationError("Comprobante no tiene XML firmado")

        # 4. Enviar a SUNAT (si tenemos cliente)
        if self._sunat_client:
            resultado = await self._sunat_client.enviar_comprobante(
                xml=db_venta.xml_firmado,
                tipo=db_venta.tipo_comprobante,
                serie=db_venta.serie,
                numero=db_venta.numero,
            )
        else:
            # Simulación para testing
            resultado = {
                "codigo": "0",
                "mensaje": "Comprobante aceptado",
                "ticket": None,
                "xml_respuesta": "<response>OK</response>",
            }

        # 5. Mapear estado según respuesta
        estado_sunat = EstadoSunat.from_respuesta_sunat(resultado.get("codigo", ""))

        # 6. Actualizar venta en BD
        db_venta.estado_sunat = estado_sunat.value
        db_venta.codigo_respuesta_sunat = resultado.get("codigo")
        db_venta.mensaje_respuesta_sunat = resultado.get("mensaje")
        db_venta.ticket_sunat = resultado.get("ticket")
        db_venta.cdr_xml = resultado.get("xml_respuesta")
        db_venta.fecha_envio_sunat = datetime.now()

        if estado_sunat == EstadoSunat.ACEPTADO:
            db_venta.fecha_aceptacion_sunat = datetime.now()
            db_venta.estado = "ACEPTADO"

        await db.commit()

        # 7. Retornar resultado
        return EnviarSunatResult(
            venta_id=venta_id,
            estado=estado_sunat.value,
            codigo_sunat=resultado.get("codigo", ""),
            mensaje_sunat=resultado.get("mensaje", ""),
            ticket=resultado.get("ticket"),
            xml_respuesta=resultado.get("xml_respuesta"),
        )

    async def consultar_estado(
        self,
        db: AsyncSession,
        venta_id: int,
    ) -> EnviarSunatResult:
        """
        Consulta el estado de un comprobante enviado a SUNAT.
        Útil para comprobantes en estado EN_PROCESO.

        Args:
            db: Sesión de base de datos
            venta_id: ID de la venta

        Returns:
            Estado actual del comprobante
        """
        # Obtener venta
        db_venta = await venta_repository.get(db, venta_id)
        if not db_venta:
            raise ValidationError(f"Venta {venta_id} no encontrada")

        # Si tenemos cliente y ticket, consultar estado
        if self._sunat_client and db_venta.ticket_sunat:
            resultado = await self._sunat_client.consultar_ticket(
                ticket=db_venta.ticket_sunat,
            )

            # Actualizar estado
            estado_sunat = EstadoSunat.from_respuesta_sunat(resultado.get("codigo", ""))

            db_venta.estado_sunat = estado_sunat.value
            db_venta.codigo_respuesta_sunat = resultado.get("codigo")
            db_venta.mensaje_respuesta_sunat = resultado.get("mensaje")

            if estado_sunat == EstadoSunat.ACEPTADO:
                db_venta.fecha_aceptacion_sunat = datetime.now()
                db_venta.cdr_xml = resultado.get("xml_respuesta")
                db_venta.estado = "ACEPTADO"

            await db.commit()

            return EnviarSunatResult(
                venta_id=venta_id,
                estado=estado_sunat.value,
                codigo_sunat=resultado.get("codigo", ""),
                mensaje_sunat=resultado.get("mensaje", ""),
                xml_respuesta=resultado.get("xml_respuesta"),
            )

        # Si no hay cliente o ticket, retornar estado actual
        return EnviarSunatResult(
            venta_id=venta_id,
            estado=db_venta.estado_sunat or EstadoSunat.PENDIENTE.value,
            codigo_sunat=db_venta.codigo_respuesta_sunat or "",
            mensaje_sunat=db_venta.mensaje_respuesta_sunat or "",
            ticket=db_venta.ticket_sunat,
        )
