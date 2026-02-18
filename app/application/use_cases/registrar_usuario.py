"""
Caso de uso: Registrar Usuario
Sigue Clean Architecture - solo orquesta, no contiene lógica de negocio
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.usuario import Usuario
from app.repositories import usuario_repository
from app.core import ValidationError, get_password_hash


async def registrar_usuario(
    db: AsyncSession,
    *,
    username: str,
    email: Optional[str],
    password: str,
    empresa_id: UUID,
    nombres: Optional[str] = None,
    apellidos: Optional[str] = None,
    tipo_documento: str = "1",
    numero_documento: Optional[str] = None,
    telefono: Optional[str] = None,
    direccion: Optional[str] = None,
    foto_url: Optional[str] = None,
    rol_id: Optional[int] = None,
    sucursal_id: Optional[int] = None,
    almacen_id: Optional[int] = None,
    caja_asignada_id: Optional[int] = None,
) -> Usuario:
    """
    Caso de uso: Registrar un nuevo usuario.

    Args:
        db: Sesión de base de datos
        username: Nombre de usuario único
        email: Correo electrónico
        password: Contraseña en texto plano
        empresa_id: ID de la empresa
        (otros campos opcionales...)

    Returns:
        Usuario creado

    Raises:
        ValidationError: Si el username o email ya existen
    """
    # 1. Verificar si ya existe (regla de negocio/integridad)
    if await usuario_repository.username_exists(db, username):
        raise ValidationError(f"El username '{username}' ya está en uso")

    if email and await usuario_repository.email_exists(db, email):
        raise ValidationError(f"El email '{email}' ya está en uso")

    # 2. Hash password
    password_hash = get_password_hash(password)

    # 3. Crear entidad de dominio (lógica de negocio está en la entidad)
    usuario = Usuario(
        id=0,  # Temporal, será asignado por BD
        username=username,
        password_hash=password_hash,
        empresa_id=empresa_id,
        email=email,
        nombres=nombres,
        apellidos=apellidos,
        tipo_documento=tipo_documento,
        numero_documento=numero_documento,
        telefono=telefono,
        direccion=direccion,
        foto_url=foto_url,
        rol_id=rol_id,
        activo=True,
        verificado=False,
        requiere_cambio_password=False,
        intentos_fallidos=0,
    )

    # 4. Persistir via repository (el repositorio traduce Entity -> ORM)
    db_usuario = await usuario_repository.create_from_entity(db, usuario)
    await db.commit()

    # 5. Retornar nueva entidad con ID y timestamps asignados
    usuario_con_id = Usuario(
        id=db_usuario.id,
        username=usuario.username,
        password_hash=usuario.password_hash,
        empresa_id=usuario.empresa_id,
        email=usuario.email,
        nombres=usuario.nombres,
        apellidos=usuario.apellidos,
        tipo_documento=usuario.tipo_documento,
        numero_documento=usuario.numero_documento,
        telefono=usuario.telefono,
        direccion=usuario.direccion,
        foto_url=usuario.foto_url,
        rol_id=usuario.rol_id,
        activo=usuario.activo,
        verificado=usuario.verificado,
        requiere_cambio_password=usuario.requiere_cambio_password,
        intentos_fallidos=usuario.intentos_fallidos,
        created_at=db_usuario.created_at,
    )

    return usuario_con_id
