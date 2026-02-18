"""
Endpoints para gestión de Usuarios.
Usa Clean Architecture: Routes -> Use Cases -> Entities
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db, get_current_user
from app.application.use_cases.registrar_usuario import registrar_usuario
from app.repositories import usuario_repository, rol_repository
from app.schemas import (
    UsuarioCreate,
    UsuarioResponse,
    UsuarioUpdate,
    UsuarioListResponse,
    UsuarioCompletoResponse,
    PaginationParams,
)
from app.infrastructure.database.models import Usuario


router = APIRouter(tags=["Usuarios"])


async def resolver_rol(
    db, rol_id: int = None, rol_codigo: str = None
) -> tuple[int, str]:
    """
    Resuelve un rol dado su ID o código.

    Args:
        db: Sesión de base de datos
        rol_id: ID numérico del rol (opcional)
        rol_codigo: Código del rol ej: 'SUPERADMIN', 'ADMIN' (opcional)

    Returns:
        Tupla (rol_id, rol_codigo)

    Raises:
        HTTPException: Si no se encuentra el rol
    """
    if rol_id:
        # Buscar por ID
        rol = await rol_repository.get(db, rol_id)
        if not rol:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rol con ID {rol_id} no encontrado",
            )
        return rol.id, rol.codigo
    elif rol_codigo:
        # Buscar por código
        rol = await rol_repository.get_by_codigo(db, rol_codigo.upper())
        if not rol:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rol con código '{rol_codigo}' no encontrado",
            )
        return rol.id, rol.codigo
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debe proporcionar rol_id o rol_codigo",
        )


@router.get("", response_model=List[UsuarioListResponse])
async def list_usuarios(
    empresa_id: Optional[str] = None,
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista usuarios básicos (versión reducida).

    Filtros:
    - empresa_id: Filtrar por empresa específica

    Permisos:
    - SUPERADMIN (rol_id=1): Puede ver usuarios de todas las empresas
    - ADMIN (rol_id=2): Puede ver usuarios de su empresa
    - Otros: Solo pueden verse a sí mismos
    """
    # SUPERADMIN tiene acceso total a todos los usuarios
    if current_user.rol_id == 1:
        if empresa_id:
            usuarios = await usuario_repository.get_by_empresa(
                db,
                empresa_id=empresa_id,
                skip=(pagination.page - 1) * pagination.limit,
                limit=pagination.limit,
            )
        else:
            usuarios = await usuario_repository.get_multi(
                db,
                skip=(pagination.page - 1) * pagination.limit,
                limit=pagination.limit,
            )
    elif current_user.rol_id == 2:
        # ADMIN puede ver usuarios de su empresa
        usuarios = await usuario_repository.get_by_empresa(
            db,
            empresa_id=str(current_user.empresa_id),
            skip=(pagination.page - 1) * pagination.limit,
            limit=pagination.limit,
        )
    else:
        # Usuarios normales solo se ven a sí mismos
        usuarios = [current_user]

    return usuarios


@router.get("/todos", response_model=List[UsuarioCompletoResponse])
async def list_usuarios_completos(
    empresa_id: Optional[str] = None,
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista TODOS los usuarios con información COMPLETA.

    **SOLO PARA SUPERADMIN (rol_id=1)**

    Este endpoint devuelve todos los campos de todos los usuarios:
    - Datos personales completos
    - Información de contacto
    - Datos de autenticación y seguridad
    - Roles y permisos
    - Fechas de creación y actualización
    - Estado de verificación y bloqueo

    Filtros:
    - empresa_id: Filtrar por empresa específica (opcional)

    Permisos:
    - SUPERADMIN (rol_id=1): Acceso total a todos los usuarios de todas las empresas
    - Otros roles: Acceso denegado (403 Forbidden)
    """
    # Solo SUPERADMIN puede acceder a este endpoint
    if current_user.rol_id != 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el SUPERADMIN puede acceder a la lista completa de usuarios",
        )

    # SUPERADMIN tiene acceso total - obtiene todos los campos de todos los usuarios
    if empresa_id:
        usuarios = await usuario_repository.get_by_empresa(
            db,
            empresa_id=empresa_id,
            skip=(pagination.page - 1) * pagination.limit,
            limit=pagination.limit,
        )
    else:
        usuarios = await usuario_repository.get_multi(
            db,
            skip=(pagination.page - 1) * pagination.limit,
            limit=pagination.limit,
        )

    return usuarios


@router.get("/buscar", response_model=List[UsuarioListResponse])
async def buscar_usuarios(
    q: str,
    empresa_id: Optional[str] = None,
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Busca usuarios por nombre, apellido, username o email.

    Parámetros:
    - q: Término de búsqueda (mínimo 2 caracteres)
    - empresa_id: Opcional, filtrar por empresa

    Permisos:
    - SUPERADMIN (rol_id=1): Puede buscar en todas las empresas
    - ADMIN (rol_id=2): Solo puede buscar en su empresa
    """
    if len(q) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El término de búsqueda debe tener al menos 2 caracteres",
        )

    # Verificar permisos
    if current_user.rol_id not in [1, 2]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para buscar usuarios",
        )

    # Si es ADMIN, forzar empresa_id a su propia empresa
    if current_user.rol_id == 2:
        empresa_id = str(current_user.empresa_id)

    usuarios = await usuario_repository.search_by_name(
        db,
        query=q,
        empresa_id=empresa_id,
        skip=(pagination.page - 1) * pagination.limit,
        limit=pagination.limit,
    )

    return usuarios


@router.post("", response_model=UsuarioResponse, status_code=201)
async def create_usuario_endpoint(
    user_data: UsuarioCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Crea un nuevo usuario.

    Para asignar un rol, se puede usar:
    - rol_id: ID numérico del rol (ej: 1, 2, 3)
    - rol_codigo: Código del rol (ej: 'SUPERADMIN', 'ADMIN', 'USER', 'VENDEDOR')

    Si se proporcionan ambos, se usa rol_id.
    """
    try:
        # Resolver rol si se proporciona rol_codigo
        rol_id = user_data.rol_id
        if not rol_id and user_data.rol_codigo:
            rol_id, _ = await resolver_rol(db, rol_codigo=user_data.rol_codigo)

        usuario = await registrar_usuario(
            db,
            username=user_data.username,
            email=user_data.email,
            password=user_data.password,
            empresa_id=user_data.empresa_id,
            nombres=user_data.nombres,
            apellidos=user_data.apellidos,
            tipo_documento=user_data.tipo_documento,
            numero_documento=user_data.numero_documento,
            telefono=user_data.telefono,
            direccion=user_data.direccion,
            foto_url=user_data.foto_url,
            rol_id=rol_id,
            sucursal_id=user_data.sucursal_id,
            almacen_id=user_data.almacen_id,
            caja_asignada_id=user_data.caja_asignada_id,
        )
        return usuario
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/me", response_model=UsuarioResponse)
async def get_current_user_info(
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene información del usuario autenticado.
    """
    return current_user


@router.get("/{usuario_id}", response_model=UsuarioResponse)
async def get_usuario(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene un usuario por ID.
    """
    usuario = await usuario_repository.get(db, usuario_id)
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado"
        )
    return usuario


@router.put("/{usuario_id}", response_model=UsuarioResponse)
async def update_usuario(
    usuario_id: int,
    user_data: UsuarioUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Actualiza un usuario.

    Permisos:
    - SUPERADMIN (rol_id=1): Puede actualizar cualquier usuario incluyendo ADMIN y USER
    - ADMIN (rol_id=2): Puede actualizar usuarios de su empresa (excepto otros ADMIN)
    - Usuarios normales: Solo pueden actualizar su propia información
    """
    usuario = await usuario_repository.get(db, usuario_id)
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado"
        )

    # Verificar permisos
    if current_user.rol_id == 1:
        # SUPERADMIN puede actualizar cualquier usuario
        pass
    elif current_user.rol_id == 2:
        # ADMIN solo puede actualizar usuarios de su empresa
        if str(usuario.empresa_id) != str(current_user.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No puedes actualizar usuarios de otra empresa",
            )
        # ADMIN no puede actualizar a otros ADMIN
        if usuario.rol_id == 2 and usuario.id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No puedes actualizar a otros administradores",
            )
    else:
        # Usuarios normales solo se actualizan a sí mismos
        if usuario.id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para actualizar este usuario",
            )

    update_data = user_data.model_dump(exclude_unset=True)

    # Manejar cambio de rol por código si se proporciona
    if "rol_codigo" in update_data and update_data["rol_codigo"]:
        if "rol_id" not in update_data or update_data["rol_id"] is None:
            # Resolver código de rol a ID
            rol_id_resuelto, _ = await resolver_rol(
                db, rol_codigo=update_data["rol_codigo"]
            )
            update_data["rol_id"] = rol_id_resuelto
        # Eliminar rol_codigo del dict de actualización
        del update_data["rol_codigo"]

    usuario = await usuario_repository.update(db, db_obj=usuario, obj_in=update_data)
    await db.commit()

    # Refrescar para evitar problemas de lazy loading con async SQLAlchemy
    await db.refresh(usuario)

    return usuario


@router.delete("/{usuario_id}", status_code=204)
async def delete_usuario(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Elimina (desactiva) un usuario.

    Permisos:
    - SUPERADMIN (rol_id=1): Puede eliminar cualquier usuario incluyendo ADMIN y USER
    - ADMIN (rol_id=2): Puede eliminar usuarios de su empresa (excepto otros ADMIN)
    - Usuarios normales: No pueden eliminar usuarios
    """
    usuario = await usuario_repository.get(db, usuario_id)
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado"
        )

    # Verificar permisos
    if current_user.rol_id == 1:
        # SUPERADMIN puede eliminar cualquier usuario
        # No puede eliminarse a sí mismo
        if usuario.id == current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes eliminarte a ti mismo",
            )
    elif current_user.rol_id == 2:
        # ADMIN solo puede eliminar usuarios de su empresa
        if str(usuario.empresa_id) != str(current_user.empresa_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No puedes eliminar usuarios de otra empresa",
            )
        # ADMIN no puede eliminar a otros ADMIN
        if usuario.rol_id == 2:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No puedes eliminar a otros administradores",
            )
        # No puede eliminarse a sí mismo
        if usuario.id == current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes eliminarte a ti mismo",
            )
    else:
        # Usuarios normales no pueden eliminar usuarios
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para eliminar usuarios",
        )

    # Desactivar en lugar de eliminar
    await usuario_repository.update(db, db_obj=usuario, obj_in={"activo": False})
    await db.commit()

    return None


# ============================================================================
# Endpoints para gestión de roles de usuarios (RESTful)
# ============================================================================


@router.get("/{usuario_id}/roles", response_model=dict)
async def obtener_roles_usuario(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene los roles asignados a un usuario.
    """
    # Verificar permisos
    if current_user.id != usuario_id and current_user.rol_id not in [1, 2]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No puedes ver los roles de otro usuario",
        )

    usuario = await usuario_repository.get(db, usuario_id)
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado"
        )

    from app.infrastructure.database.models import Rol
    from sqlalchemy import select

    if not usuario.rol_id:
        return {
            "usuario_id": usuario.id,
            "username": usuario.username,
            "roles": [],
            "mensaje": "Usuario sin rol asignado",
        }

    result = await db.execute(select(Rol).where(Rol.id == usuario.rol_id))
    rol = result.scalar_one_or_none()

    return {
        "usuario_id": usuario.id,
        "username": usuario.username,
        "roles": [
            {
                "id": rol.id,
                "codigo": rol.codigo,
                "nombre": rol.nombre,
                "permisos": rol.permisos,
                "nivel_acceso": rol.nivel_acceso,
            }
        ]
        if rol
        else [],
    }


@router.post("/{usuario_id}/roles", response_model=dict)
async def asignar_rol_usuario(
    usuario_id: int,
    rol_id: Optional[int] = None,
    rol_codigo: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Asigna un rol a un usuario.
    Solo administradores pueden asignar roles.

    Parámetros:
    - rol_id: ID numérico del rol (ej: 1, 2, 3)
    - rol_codigo: Código del rol (ej: 'SUPERADMIN', 'ADMIN', 'USER', 'VENDEDOR')

    Se puede usar cualquiera de los dos parámetros. Si se proporcionan ambos, se usa rol_id.
    """
    # Verificar permisos de administrador
    if current_user.rol_id not in [1, 2]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para asignar roles",
        )

    # Resolver el rol (por ID o por código)
    try:
        rol_id_resuelto, rol_codigo_resuelto = await resolver_rol(
            db, rol_id, rol_codigo
        )
    except HTTPException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rol no encontrado. Use rol_id (número) o rol_codigo (ej: 'ADMIN', 'USER')",
        )

    # Obtener información completa del rol
    from app.infrastructure.database.models import Rol
    from sqlalchemy import select

    result = await db.execute(select(Rol).where(Rol.id == rol_id_resuelto))
    rol = result.scalar_one_or_none()

    # Verificar que el usuario existe
    usuario = await usuario_repository.get(db, usuario_id)
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado"
        )

    # Solo SUPERADMIN puede asignar rol de SUPERADMIN
    if rol_id_resuelto == 1 and current_user.rol_id != 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo SUPERADMIN puede asignar rol de SUPERADMIN",
        )

    # Guardar rol anterior para el mensaje
    rol_anterior_id = usuario.rol_id
    rol_anterior = None
    if rol_anterior_id:
        result = await db.execute(select(Rol).where(Rol.id == rol_anterior_id))
        rol_anterior = result.scalar_one_or_none()

    # Actualizar rol del usuario
    usuario.rol_id = rol_id_resuelto
    await db.commit()

    return {
        "mensaje": f"Rol '{rol.nombre}' asignado correctamente al usuario '{usuario.username}'",
        "usuario_id": usuario.id,
        "username": usuario.username,
        "rol_anterior": {
            "id": rol_anterior_id,
            "nombre": rol_anterior.nombre if rol_anterior else "Sin rol",
            "codigo": rol_anterior.codigo if rol_anterior else None,
        },
        "rol_nuevo": {
            "id": rol.id,
            "codigo": rol.codigo,
            "nombre": rol.nombre,
            "permisos": rol.permisos,
        },
    }


@router.delete("/{usuario_id}/roles/{rol_id}", status_code=204)
async def quitar_rol_usuario(
    usuario_id: int,
    rol_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Quita un rol específico de un usuario.
    Solo administradores pueden quitar roles.
    """
    # Verificar permisos de administrador
    if current_user.rol_id not in [1, 2]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para quitar roles",
        )

    from app.infrastructure.database.models import Rol
    from sqlalchemy import select

    # Verificar que el usuario existe
    usuario = await usuario_repository.get(db, usuario_id)
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado"
        )

    # Verificar que el usuario tiene el rol que se quiere quitar
    if usuario.rol_id != rol_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El usuario no tiene asignado el rol con ID {rol_id}",
        )

    # No permitir quitarse el rol a sí mismo
    if usuario.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes quitarte tu propio rol",
        )

    # Obtener información del rol para el mensaje
    result = await db.execute(select(Rol).where(Rol.id == rol_id))
    rol = result.scalar_one_or_none()

    # Quitar rol (asignar None)
    usuario.rol_id = None
    await db.commit()

    return None


# ============================================================================
# Endpoints para gestión de permisos del usuario
# ============================================================================


@router.get("/me/permisos", response_model=dict)
async def obtener_permisos_usuario_actual(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene todos los permisos del usuario actual.
    """
    if not current_user.rol_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Usuario sin rol asignado"
        )

    from app.infrastructure.database.models import Rol
    from sqlalchemy import select

    result = await db.execute(select(Rol).where(Rol.id == current_user.rol_id))
    rol = result.scalar_one_or_none()

    if not rol:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rol no encontrado"
        )

    return {
        "usuario_id": current_user.id,
        "username": current_user.username,
        "rol_id": rol.id,
        "rol_codigo": rol.codigo,
        "rol_nombre": rol.nombre,
        "permisos": rol.permisos or {},
        "nivel_acceso": rol.nivel_acceso,
    }


@router.get("/me/permisos/{permiso}", response_model=dict)
async def verificar_permiso_usuario_actual(
    permiso: str,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Verifica si el usuario actual tiene un permiso específico.
    Formato del permiso: "recurso:accion" (ej: "ventas:R")
    """
    if not current_user.rol_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Usuario sin rol asignado"
        )

    # Parsear permiso (formato: "recurso:accion")
    if ":" not in permiso:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Formato de permiso inválido. Usar: recurso:accion",
        )

    recurso, accion = permiso.split(":", 1)

    from app.infrastructure.database.models import Rol
    from sqlalchemy import select

    result = await db.execute(select(Rol).where(Rol.id == current_user.rol_id))
    rol = result.scalar_one_or_none()

    if not rol:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rol no encontrado"
        )

    permisos = rol.permisos or {}

    # Verificar permiso all (acceso total)
    if permisos.get("all"):
        return {
            "tiene_permiso": True,
            "mensaje": "Acceso total concedido",
            "recurso": recurso,
            "accion": accion,
            "rol": rol.nombre,
            "permiso_solicitado": permiso,
        }

    # Verificar permiso específico del recurso
    permiso_recurso = permisos.get(recurso, "")
    tiene_permiso = accion.upper() in permiso_recurso.upper()

    return {
        "tiene_permiso": tiene_permiso,
        "mensaje": "Permiso concedido" if tiene_permiso else "Permiso denegado",
        "recurso": recurso,
        "accion": accion,
        "rol": rol.nombre,
        "permiso_solicitado": permiso,
        "permisos_disponibles": permiso_recurso,
    }
