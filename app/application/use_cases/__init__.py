"""
Casos de uso del sistema.
"""

from app.application.use_cases.crear_cliente import crear_cliente
from app.application.use_cases.crear_empresa import crear_empresa
from app.application.use_cases.crear_producto import crear_producto
from app.application.use_cases.crear_proveedor import crear_proveedor
from app.application.use_cases.crear_compra import (
    CrearCompraUseCase,
    CrearCompraRequest,
    ItemCompraRequest,
)
from app.application.use_cases.registrar_usuario import registrar_usuario
from app.application.use_cases.registrar_venta import registrar_venta
from app.application.use_cases.emitir_comprobante import (
    EmitirComprobanteUseCase,
    EmitirComprobanteRequest,
    ItemComprobanteRequest,
)
from app.application.use_cases.enviar_comprobante_sunat import (
    EnviarComprobanteSunatUseCase,
    EnviarSunatResult,
)

__all__ = [
    "crear_cliente",
    "crear_empresa",
    "crear_producto",
    "crear_proveedor",
    "CrearCompraUseCase",
    "CrearCompraRequest",
    "ItemCompraRequest",
    "registrar_usuario",
    "registrar_venta",
    "EmitirComprobanteUseCase",
    "EmitirComprobanteRequest",
    "ItemComprobanteRequest",
    "EnviarComprobanteSunatUseCase",
    "EnviarSunatResult",
]
