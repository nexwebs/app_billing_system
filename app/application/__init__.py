"""
Application Layer - Casos de Uso

Esta capa orquesta las operaciones de la aplicación siguiendo Clean Architecture.
NO contiene lógica de negocio - solo coordina entre Domain y Infrastructure.
"""

from app.application.use_cases.crear_cliente import crear_cliente
from app.application.use_cases.registrar_venta import registrar_venta

__all__ = [
    "crear_cliente",
    "registrar_venta",
]
