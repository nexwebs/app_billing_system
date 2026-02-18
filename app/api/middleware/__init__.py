"""
Middleware para manejo de autenticación
"""

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
import logging

logger = logging.getLogger(__name__)


class AuthMiddleware(BaseHTTPMiddleware):
    """
    Middleware que maneja errores de autenticación de forma elegante
    """

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        # Continuar con la solicitud normalmente
        response = await call_next(request)

        # No modificar la respuesta aquí - el manejo de errores 401
        # ya se hace en las dependencias de autenticación
        return response
