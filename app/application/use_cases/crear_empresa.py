"""
Caso de uso: Crear Empresa
Sigue Clean Architecture - solo orquesta, no contiene lógica de negocio
"""

from datetime import date
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.empresa import Empresa
from app.repositories import empresa_repository
from app.core import ValidationError


async def crear_empresa(
    db: AsyncSession,
    *,
    ruc: str,
    razon_social: str,
    nombre_comercial: Optional[str] = None,
    direccion_fiscal: Optional[str] = None,
    ubigeo: Optional[str] = None,
    departamento: Optional[str] = None,
    provincia: Optional[str] = None,
    distrito: Optional[str] = None,
    urbanizacion: Optional[str] = None,
    telefono: Optional[str] = None,
    email: Optional[str] = None,
    web: Optional[str] = None,
    logo_url: Optional[str] = None,
    usuario_sol: Optional[str] = None,
    regimen_sunat: str = "GENERAL",
    representante_legal: Optional[str] = None,
    tipo_contribuyente: Optional[str] = None,
    estado_contribuyente: Optional[str] = None,
    condicion_contribuyente: Optional[str] = None,
    sistema_emision: str = "ONLINE",
    agente_retencion: bool = False,
    agente_percepcion: bool = False,
    buen_contribuyente: bool = False,
    fecha_inicio_actividades: Optional[date] = None,
) -> Empresa:
    """
    Caso de uso: Crear una nueva empresa.

    Args:
        db: Sesión de base de datos
        ruc: RUC de 11 dígitos
        razon_social: Razón social
        (otros campos opcionales...)

    Returns:
        Empresa creada

    Raises:
        ValidationError: Si ya existe una empresa con ese RUC
    """
    # 1. Verificar si ya existe (regla de negocio/integridad)
    if await empresa_repository.ruc_exists(db, ruc):
        raise ValidationError(f"Ya existe una empresa con RUC {ruc}")

    # 2. Crear entidad de dominio (lógica de negocio está en la entidad)
    empresa = Empresa(
        ruc=ruc,
        razon_social=razon_social,
        nombre_comercial=nombre_comercial,
        direccion_fiscal=direccion_fiscal,
        ubigeo=ubigeo,
        departamento=departamento,
        provincia=provincia,
        distrito=distrito,
        urbanizacion=urbanizacion,
        telefono=telefono,
        email=email,
        web=web,
        logo_url=logo_url,
        usuario_sol=usuario_sol,
        regimen_sunat=regimen_sunat,
        representante_legal=representante_legal,
        tipo_contribuyente=tipo_contribuyente,
        estado_contribuyente=estado_contribuyente,
        condicion_contribuyente=condicion_contribuyente,
        sistema_emision=sistema_emision,
        agente_retencion=agente_retencion,
        agente_percepcion=agente_percepcion,
        buen_contribuyente=buen_contribuyente,
        fecha_inicio_actividades=fecha_inicio_actividades,
        activo=True,
    )

    # 3. Persistir via repository (el repositorio traduce Entity -> ORM)
    db_empresa = await empresa_repository.create_from_entity(db, empresa)
    await db.commit()

    # 4. Retornar nueva entidad con ID y timestamps asignados
    empresa_con_id = Empresa(
        id=db_empresa.id,
        ruc=empresa.ruc,
        razon_social=empresa.razon_social,
        nombre_comercial=empresa.nombre_comercial,
        direccion_fiscal=empresa.direccion_fiscal,
        ubigeo=empresa.ubigeo,
        departamento=empresa.departamento,
        provincia=empresa.provincia,
        distrito=empresa.distrito,
        urbanizacion=empresa.urbanizacion,
        telefono=empresa.telefono,
        email=empresa.email,
        web=empresa.web,
        logo_url=empresa.logo_url,
        usuario_sol=empresa.usuario_sol,
        regimen_sunat=empresa.regimen_sunat,
        representante_legal=empresa.representante_legal,
        tipo_contribuyente=empresa.tipo_contribuyente,
        estado_contribuyente=empresa.estado_contribuyente,
        condicion_contribuyente=empresa.condicion_contribuyente,
        sistema_emision=empresa.sistema_emision,
        agente_retencion=empresa.agente_retencion,
        agente_percepcion=empresa.agente_percepcion,
        buen_contribuyente=empresa.buen_contribuyente,
        fecha_inicio_actividades=empresa.fecha_inicio_actividades,
        activo=empresa.activo,
        created_at=db_empresa.created_at,
        updated_at=db_empresa.updated_at,
    )

    return empresa_con_id
