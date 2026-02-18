"""
Schemas de Entidades Comunes.
"""

from pydantic import BaseModel, Field, ConfigDict


class PaginationParams(BaseModel):
    """Parámetros de paginación para listados."""

    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(20, ge=1, le=100, description="Registros por página")


class PaginatedResponse(BaseModel):
    """Respuesta paginada genérica."""

    total: int
    page: int
    pages: int
    limit: int


class MessageResponse(BaseModel):
    """Respuesta simple con mensaje."""

    message: str
    success: bool = True
