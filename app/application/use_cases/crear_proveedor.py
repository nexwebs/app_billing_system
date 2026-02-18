"""
Caso de uso: Crear Proveedor
Sigue Clean Architecture - solo orquesta, no contiene lógica de negocio
"""

from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.proveedor import Proveedor
from app.repositories import proveedor_repository
from app.core import ValidationError


async def crear_proveedor(
    db: AsyncSession,
    *,
    empresa_id: UUID,
    ruc: str,
    razon_social: str,
    codigo: Optional[str] = None,
    nombre_comercial: Optional[str] = None,
    direccion: Optional[str] = None,
    ubigeo: Optional[str] = None,
    telefono: Optional[str] = None,
    email: Optional[str] = None,
    contacto_nombre: Optional[str] = None,
    contacto_cargo: Optional[str] = None,
    contacto_telefono: Optional[str] = None,
    contacto_email: Optional[str] = None,
    banco: Optional[str] = None,
    cuenta_bancaria: Optional[str] = None,
    cuenta_interbancaria: Optional[str] = None,
    moneda_preferida: str = "PEN",
    dias_credito: int = 0,
    limite_credito: float = 0,
    calificacion: int = 0,
    tipo_proveedor: Optional[str] = None,
    observaciones: Optional[str] = None,
) -> Proveedor:
    """
    Caso de uso: Crear un nuevo proveedor.

    Args:
        db: Sesión de base de datos
        empresa_id: ID de la empresa
        ruc: Número de RUC (11 dígitos)
        razon_social: Razón social del proveedor
        (otros campos opcionales...)

    Returns:
        Proveedor creado

    Raises:
        ValidationError: Si ya existe un proveedor con ese RUC
    """
    # 1. Verificar si ya existe (regla de negocio/integridad)
    existe = await proveedor_repository.ruc_exists(
        db,
        empresa_id=str(empresa_id),
        ruc=ruc,
    )

    if existe:
        raise ValidationError(f"Ya existe un proveedor con RUC {ruc} en esta empresa")

    # 2. Crear entidad de dominio (lógica de negocio está en la entidad)
    proveedor = Proveedor(
        ruc=ruc,
        razon_social=razon_social,
        empresa_id=str(empresa_id),
        codigo=codigo,
        nombre_comercial=nombre_comercial,
        direccion=direccion,
        ubigeo=ubigeo,
        telefono=telefono,
        email=email,
        contacto_nombre=contacto_nombre,
        contacto_cargo=contacto_cargo,
        contacto_telefono=contacto_telefono,
        contacto_email=contacto_email,
        banco=banco,
        cuenta_bancaria=cuenta_bancaria,
        cuenta_interbancaria=cuenta_interbancaria,
        moneda_preferida=moneda_preferida,
        dias_credito=dias_credito,
        limite_credito=Decimal(str(limite_credito)),
        calificacion=calificacion,
        tipo_proveedor=tipo_proveedor,
        observaciones=observaciones,
        activo=True,
    )

    # 3. Persistir (el repositorio traduce Entity -> ORM)
    db_proveedor = await proveedor_repository.create_from_entity(db, proveedor)
    await db.commit()

    # 4. Retornar entidad con ID asignado
    return Proveedor(
        id=db_proveedor.id,
        ruc=proveedor.ruc,
        razon_social=proveedor.razon_social,
        empresa_id=proveedor.empresa_id,
        codigo=proveedor.codigo,
        nombre_comercial=proveedor.nombre_comercial,
        direccion=proveedor.direccion,
        ubigeo=proveedor.ubigeo,
        telefono=proveedor.telefono,
        email=proveedor.email,
        contacto_nombre=proveedor.contacto_nombre,
        contacto_cargo=proveedor.contacto_cargo,
        contacto_telefono=proveedor.contacto_telefono,
        contacto_email=proveedor.contacto_email,
        banco=proveedor.banco,
        cuenta_bancaria=proveedor.cuenta_bancaria,
        cuenta_interbancaria=proveedor.cuenta_interbancaria,
        moneda_preferida=proveedor.moneda_preferida,
        dias_credito=proveedor.dias_credito,
        limite_credito=proveedor.limite_credito,
        calificacion=proveedor.calificacion,
        tipo_proveedor=proveedor.tipo_proveedor,
        observaciones=proveedor.observaciones,
        activo=proveedor.activo,
        created_at=db_proveedor.created_at,
    )
