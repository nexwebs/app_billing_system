"""
Schemas Pydantic para Sucursales
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SucursalBase(BaseModel):
    """Schema base para Sucursal."""

    model_config = ConfigDict(from_attributes=True)

    codigo: str = Field(..., max_length=20)
    nombre: str = Field(..., max_length=200)
    direccion: Optional[str] = Field(None, max_length=500)
    ubigeo: Optional[str] = Field(None, max_length=6)
    telefono: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    responsable_id: Optional[int] = None
    es_principal: bool = False
    activo: bool = True


class SucursalCreate(SucursalBase):
    """Schema para crear Sucursal."""

    empresa_id: UUID


class SucursalUpdate(BaseModel):
    """Schema para actualizar Sucursal."""

    model_config = ConfigDict(from_attributes=True)

    codigo: Optional[str] = Field(None, max_length=20)
    nombre: Optional[str] = Field(None, max_length=200)
    direccion: Optional[str] = Field(None, max_length=500)
    telefono: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    responsable_id: Optional[int] = None
    es_principal: Optional[bool] = None
    activo: Optional[bool] = None


class SucursalResponse(SucursalBase):
    """Schema de respuesta para Sucursal."""

    id: int
    empresa_id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None


class SucursalListResponse(BaseModel):
    """Schema para listado de Sucursales."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo: str
    nombre: str
    es_principal: bool
    activo: bool
    created_at: datetime
