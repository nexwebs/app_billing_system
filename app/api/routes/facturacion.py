"""
Endpoints para facturación electrónica SUNAT
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from app.api.dependencies import get_db, get_current_user
from app.application.use_cases.emitir_comprobante import (
    EmitirComprobanteUseCase,
    EmitirComprobanteRequest,
    ItemComprobanteRequest,
)
from app.application.use_cases.enviar_comprobante_sunat import (
    EnviarComprobanteSunatUseCase,
    EnviarSunatResult,
)
from app.infrastructure.database.models import Usuario, Venta
from app.repositories import venta_repository
from app.infrastructure.services import (
    get_generador_xml,
    get_firmador_digital,
    get_generador_pdf,
)


router = APIRouter(tags=["Facturación SUNAT"])


@router.post("/emitir", status_code=201)
async def emitir_comprobante(
    request: dict,  # Simplified for now
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Emite un comprobante de venta (factura o boleta).

    Ejemplo de request:
    {
        "tipo_comprobante": "01",  // 01=Factura, 03=Boleta
        "cliente_id": 1,
        "items": [
            {
                "producto_id": 1,
                "cantidad": 2,
                "precio_unitario": 100.00
            }
        ]
    }
    """
    try:
        # Preparar request
        items = [
            ItemComprobanteRequest(
                producto_id=item["producto_id"],
                cantidad=item["cantidad"],
                precio_unitario=item["precio_unitario"],
                descripcion=item.get("descripcion"),
            )
            for item in request.get("items", [])
        ]

        emitir_request = EmitirComprobanteRequest(
            empresa_id=current_user.empresa_id,
            sucursal_id=request.get("sucursal_id", 1),  # Default sucursal
            tipo_comprobante=request["tipo_comprobante"],
            cliente_id=request["cliente_id"],
            items=items,
            forma_pago=request.get("forma_pago", "01"),
            tipo_pago=request.get("tipo_pago", "CONTADO"),
            observaciones=request.get("observaciones"),
        )

        # Ejecutar use case con servicios de firma y generación
        use_case = EmitirComprobanteUseCase(
            generador_xml=get_generador_xml(),
            firmador=get_firmador_digital(),
            generador_pdf=get_generador_pdf(),
        )
        venta = await use_case.execute(db, emitir_request)

        return {
            "success": True,
            "message": "Comprobante emitido correctamente",
            "data": {
                "id": venta.id,
                "tipo_comprobante": venta.tipo_comprobante,
                "serie": venta.serie,
                "numero": venta.numero,
                "cliente": venta.nombre_cliente,
                "importe_total": float(venta.importe_total),
                "estado": venta.estado,
                "xml_firmado": venta.xml_firmado is not None,
                "hash_cpe": venta.hash_cpe,
                "pdf_url": venta.pdf_url,
            },
        }

    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/enviar-sunat/{venta_id}")
async def enviar_sunat(
    venta_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Envía un comprobante a SUNAT para su validación.
    """
    try:
        use_case = EnviarComprobanteSunatUseCase()
        resultado = await use_case.execute(db, venta_id)

        return {
            "success": resultado.estado == "ACEPTADO",
            "message": resultado.mensaje_sunat,
            "data": {
                "estado": resultado.estado,
                "codigo_sunat": resultado.codigo_sunat,
                "ticket": resultado.ticket,
            },
        }

    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/comprobantes")
async def listar_comprobantes(
    estado: Optional[str] = None,
    tipo: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista los comprobantes de la empresa.
    """
    # Obtener ventas de la empresa
    ventas = await venta_repository.get_by_empresa(
        db, empresa_id=str(current_user.empresa_id), limit=100
    )

    return {
        "success": True,
        "data": [
            {
                "id": v.id,
                "tipo": v.tipo_comprobante,
                "serie_numero": f"{v.serie}-{v.numero}",
                "cliente": v.nombre_cliente,
                "total": float(v.importe_total),
                "estado": v.estado,
                "estado_sunat": v.estado_sunat,
            }
            for v in ventas
        ],
    }


@router.get("/comprobantes/{venta_id}")
async def obtener_comprobante(
    venta_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene los detalles de un comprobante.
    """
    venta = await venta_repository.get(db, venta_id)

    if not venta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comprobante no encontrado"
        )

    return {
        "success": True,
        "data": {
            "id": venta.id,
            "tipo_comprobante": venta.tipo_comprobante,
            "serie": venta.serie,
            "numero": venta.numero,
            "cliente": {
                "nombre": venta.nombre_cliente,
                "documento": f"{venta.tipo_documento_cliente}-{venta.numero_documento_cliente}",
            },
            "totales": {
                "subtotal": float(venta.subtotal_gravado),
                "igv": float(venta.igv_gravado),
                "total": float(venta.importe_total),
            },
            "estado": venta.estado,
            "estado_sunat": venta.estado_sunat,
            "xml_generado": venta.xml_generado is not None,
        },
    }
