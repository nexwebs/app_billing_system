"""
Caso de uso: Crear Cliente
Sigue Clean Architecture - solo orquesta, no contiene lógica de negocio
"""

from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.cliente import Cliente
from app.repositories import cliente_repository
from app.core import ValidationError


async def crear_cliente(
    db: AsyncSession,
    *,
    empresa_id: UUID,
    tipo_documento: str,
    numero_documento: str,
    razon_social: str,
    codigo: Optional[str] = None,
    nombre_comercial: Optional[str] = None,
    nombres: Optional[str] = None,
    apellido_paterno: Optional[str] = None,
    apellido_materno: Optional[str] = None,
    direccion: Optional[str] = None,
    direccion_completa: Optional[str] = None,
    ubigeo: Optional[str] = None,
    departamento: Optional[str] = None,
    provincia: Optional[str] = None,
    distrito: Optional[str] = None,
    referencia: Optional[str] = None,
    telefono: Optional[str] = None,
    celular: Optional[str] = None,
    email: Optional[str] = None,
    fecha_nacimiento: Optional[date] = None,
    sexo: Optional[str] = None,
    estado_civil: Optional[str] = None,
    profesion: Optional[str] = None,
    segmento: Optional[str] = None,
    clasificacion: Optional[str] = None,
    vendedor_asignado_id: Optional[int] = None,
    limite_credito: float = 0,
    dias_credito: int = 0,
    descuento_permitido: float = 0,
    lista_precio: str = "REGULAR",
    tipo_cliente: str = "REGULAR",
    contactos: Optional[List[Dict[str, Any]]] = None,
    observaciones: Optional[str] = None,
    tags: Optional[List[str]] = None,
) -> Cliente:
    """
    Caso de uso: Crear un nuevo cliente.

    Args:
        db: Sesión de base de datos
        empresa_id: ID de la empresa
        tipo_documento: Tipo de documento (1=DNI, 6=RUC)
        numero_documento: Número de documento
        razon_social: Razón social
        (otros campos opcionales...)

    Returns:
        Cliente creado

    Raises:
        ValidationError: Si ya existe un cliente con ese documento
    """
    # 1. Verificar si ya existe (regla de negocio/integridad)
    existe = await cliente_repository.documento_exists(
        db,
        empresa_id=str(empresa_id),
        tipo_documento=tipo_documento,
        numero_documento=numero_documento,
    )

    if existe:
        raise ValidationError(
            f"Ya existe un cliente con documento {tipo_documento}-{numero_documento}"
        )

    # 2. Crear entidad de dominio (lógica de negocio está en la entidad)
    cliente = Cliente(
        tipo_documento=tipo_documento,
        numero_documento=numero_documento,
        razon_social=razon_social,
        empresa_id=str(empresa_id),
        codigo=codigo,
        nombre_comercial=nombre_comercial,
        nombres=nombres,
        apellido_paterno=apellido_paterno,
        apellido_materno=apellido_materno,
        direccion=direccion,
        direccion_completa=direccion_completa,
        ubigeo=ubigeo,
        departamento=departamento,
        provincia=provincia,
        distrito=distrito,
        referencia=referencia,
        telefono=telefono,
        celular=celular,
        email=email,
        fecha_nacimiento=fecha_nacimiento,
        sexo=sexo,
        estado_civil=estado_civil,
        profesion=profesion,
        segmento=segmento,
        clasificacion=clasificacion,
        vendedor_asignado_id=vendedor_asignado_id,
        limite_credito=Decimal(str(limite_credito)),
        dias_credito=dias_credito,
        descuento_permitido=Decimal(str(descuento_permitido)),
        lista_precio=lista_precio,
        tipo_cliente=tipo_cliente,
        contactos=contactos or [],
        observaciones=observaciones,
        tags=tags or [],
        credito_utilizado=Decimal("0"),
        credito_disponible=Decimal(str(limite_credito)),
        cantidad_compras=0,
        total_compras=Decimal("0"),
        promedio_compra=Decimal("0"),
        activo=True,
    )

    # 3. Persistir (el repositorio traduce Entity -> ORM)
    db_cliente = await cliente_repository.create_from_entity(db, cliente)
    await db.commit()

    # 4. Retornar entidad con ID asignado
    return Cliente(
        id=db_cliente.id,
        tipo_documento=cliente.tipo_documento,
        numero_documento=cliente.numero_documento,
        razon_social=cliente.razon_social,
        empresa_id=cliente.empresa_id,
        codigo=cliente.codigo,
        nombre_comercial=cliente.nombre_comercial,
        nombres=cliente.nombres,
        apellido_paterno=cliente.apellido_paterno,
        apellido_materno=cliente.apellido_materno,
        direccion=cliente.direccion,
        direccion_completa=cliente.direccion_completa,
        ubigeo=cliente.ubigeo,
        departamento=cliente.departamento,
        provincia=cliente.provincia,
        distrito=cliente.distrito,
        referencia=cliente.referencia,
        telefono=cliente.telefono,
        celular=cliente.celular,
        email=cliente.email,
        fecha_nacimiento=cliente.fecha_nacimiento,
        sexo=cliente.sexo,
        estado_civil=cliente.estado_civil,
        profesion=cliente.profesion,
        segmento=cliente.segmento,
        clasificacion=cliente.clasificacion,
        vendedor_asignado_id=cliente.vendedor_asignado_id,
        limite_credito=cliente.limite_credito,
        dias_credito=cliente.dias_credito,
        descuento_permitido=cliente.descuento_permitido,
        lista_precio=cliente.lista_precio,
        tipo_cliente=cliente.tipo_cliente,
        contactos=cliente.contactos,
        observaciones=cliente.observaciones,
        tags=cliente.tags,
        credito_utilizado=cliente.credito_utilizado,
        credito_disponible=cliente.credito_disponible,
        cantidad_compras=cliente.cantidad_compras,
        total_compras=cliente.total_compras,
        promedio_compra=cliente.promedio_compra,
        activo=cliente.activo,
        created_at=db_cliente.created_at,
    )
