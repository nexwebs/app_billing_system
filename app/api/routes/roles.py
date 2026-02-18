"""
Endpoints para gestión de Roles y Permisos.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from app.api.dependencies import get_db, get_current_user
from app.infrastructure.database.models import Usuario, Rol
from app.core.config import settings
from app.schemas import RolCreate, RolResponse
from app.repositories import rol_repository


router = APIRouter(tags=["Roles y Permisos"])


# Schemas simples (RolResponse se importa desde app.schemas)
class RolAsignarRequest:
    usuario_id: int
    rol_id: int


class PermisoActualizarRequest:
    rol_id: int
    permisos: dict


def check_admin_access(current_user: Usuario):
    """Verifica que el usuario tenga permisos de administrador"""
    if current_user.rol_id not in [1, 2]:  # SUPERADMIN o ADMIN
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para realizar esta acción",
        )


@router.get("/", response_model=List[dict])
async def listar_roles(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista todos los roles disponibles en el sistema.
    Requiere autenticación.
    """
    result = await db.execute(select(Rol).where(Rol.activo == True))
    roles = result.scalars().all()

    return [
        {
            "id": rol.id,
            "codigo": rol.codigo,
            "nombre": rol.nombre,
            "descripcion": rol.descripcion,
            "permisos": rol.permisos,
            "nivel_acceso": rol.nivel_acceso,
            "activo": rol.activo,
        }
        for rol in roles
    ]


@router.get("/buscar", response_model=List[dict])
async def buscar_roles(
    q: str,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Busca roles por nombre o código.

    Parámetros:
    - q: Término de búsqueda (mínimo 2 caracteres)
      Busca en código (ej: 'ADMIN', 'USER') y nombre (ej: 'Administrador')

    Ejemplos:
    - /roles/buscar?q=admin → Encuentra ADMIN, SUPERADMIN
    - /roles/buscar?q=venta → Encuentra VENDEDOR
    - /roles/buscar?q=super → Encuentra SUPERADMIN
    """
    if len(q) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El término de búsqueda debe tener al menos 2 caracteres",
        )

    roles = await rol_repository.search_roles(db, query=q)

    return [
        {
            "id": rol.id,
            "codigo": rol.codigo,
            "nombre": rol.nombre,
            "descripcion": rol.descripcion,
            "permisos": rol.permisos,
            "nivel_acceso": rol.nivel_acceso,
            "activo": rol.activo,
        }
        for rol in roles
    ]


@router.get("/codigo/{codigo}", response_model=dict)
async def obtener_rol_por_codigo(
    codigo: str,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene un rol por su código (ej: 'SUPERADMIN', 'ADMIN', 'USER').

    Es más práctico que buscar por ID numérico.
    """
    rol = await rol_repository.get_by_codigo(db, codigo)

    if not rol:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rol con código '{codigo}' no encontrado",
        )

    return {
        "id": rol.id,
        "codigo": rol.codigo,
        "nombre": rol.nombre,
        "descripcion": rol.descripcion,
        "permisos": rol.permisos,
        "nivel_acceso": rol.nivel_acceso,
        "activo": rol.activo,
    }


# Mantener compatibilidad temporal con endpoint antiguo
@router.get("/listar", response_model=List[dict], include_in_schema=False)
async def listar_roles_compatibilidad(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Endpoint de compatibilidad para /roles/listar.
    Usar /roles/ en su lugar.
    """
    return await listar_roles(db, current_user)


@router.get("/{rol_id}", response_model=dict)
async def obtener_rol(
    rol_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene un rol específico por ID.
    Requiere autenticación.
    """
    result = await db.execute(select(Rol).where(Rol.id == rol_id, Rol.activo == True))
    rol = result.scalar_one_or_none()

    if not rol:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rol no encontrado"
        )

    return {
        "id": rol.id,
        "codigo": rol.codigo,
        "nombre": rol.nombre,
        "descripcion": rol.descripcion,
        "permisos": rol.permisos,
        "nivel_acceso": rol.nivel_acceso,
        "activo": rol.activo,
    }


@router.get(
    "/usuario/{usuario_id}",
    response_model=dict,
    include_in_schema=False,
    deprecated=True,
)
async def obtener_rol_usuario(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    DEPRECATED: Usar GET /api/v1/usuarios/{usuario_id}/roles en su lugar.
    Obtiene el rol actual de un usuario específico.
    """
    # Verificar permisos
    if current_user.id != usuario_id and current_user.rol_id not in [1, 2]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No puedes ver el rol de otro usuario",
        )

    result = await db.execute(
        select(Usuario, Rol)
        .join(Rol, Usuario.rol_id == Rol.id)
        .where(Usuario.id == usuario_id)
    )
    usuario_rol = result.first()

    if not usuario_rol:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado"
        )

    usuario, rol = usuario_rol

    return {
        "usuario_id": usuario.id,
        "username": usuario.username,
        "nombre_completo": f"{usuario.nombres or ''} {usuario.apellidos or ''}".strip(),
        "rol": {
            "id": rol.id,
            "codigo": rol.codigo,
            "nombre": rol.nombre,
            "permisos": rol.permisos,
            "nivel_acceso": rol.nivel_acceso,
        },
    }


@router.post("/asignar", response_model=dict, include_in_schema=False, deprecated=True)
async def asignar_rol(
    usuario_id: int,
    rol_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    DEPRECATED: Usar POST /api/v1/usuarios/{usuario_id}/roles en su lugar.
    Asigna un rol a un usuario.
    Solo administradores pueden asignar roles.
    """
    check_admin_access(current_user)

    # Verificar que el rol existe
    result = await db.execute(select(Rol).where(Rol.id == rol_id))
    rol = result.scalar_one_or_none()

    if not rol:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rol no encontrado"
        )

    # Verificar que el usuario existe
    result = await db.execute(select(Usuario).where(Usuario.id == usuario_id))
    usuario = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado"
        )

    # Solo SUPERADMIN puede asignar rol de SUPERADMIN
    if rol_id == 1 and current_user.rol_id != 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo SUPERADMIN puede asignar rol de SUPERADMIN",
        )

    # Actualizar rol del usuario
    usuario.rol_id = rol_id
    await db.commit()

    return {
        "mensaje": f"Rol '{rol.nombre}' asignado correctamente al usuario '{usuario.username}'",
        "usuario_id": usuario.id,
        "username": usuario.username,
        "rol_id": rol.id,
        "rol_nombre": rol.nombre,
        "permisos": rol.permisos,
    }


@router.post("/quitar", response_model=dict, include_in_schema=False, deprecated=True)
async def quitar_rol(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    DEPRECATED: Usar DELETE /api/v1/usuarios/{usuario_id}/roles/{rol_id} en su lugar.
    Quita el rol actual de un usuario (lo deja sin rol).
    Solo administradores pueden quitar roles.
    """
    check_admin_access(current_user)

    # Verificar que el usuario existe
    result = await db.execute(select(Usuario).where(Usuario.id == usuario_id))
    usuario = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado"
        )

    # No permitir quitarse el rol a sí mismo
    if usuario.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes quitarte tu propio rol",
        )

    # Guardar rol anterior para el mensaje
    rol_anterior_id = usuario.rol_id

    result = await db.execute(select(Rol).where(Rol.id == rol_anterior_id))
    rol_anterior = result.scalar_one_or_none()
    rol_anterior_nombre = rol_anterior.nombre if rol_anterior else "Sin rol"

    # Quitar rol (asignar None)
    usuario.rol_id = None
    await db.commit()

    return {
        "mensaje": f"Rol '{rol_anterior_nombre}' quitado correctamente del usuario '{usuario.username}'",
        "usuario_id": usuario.id,
        "username": usuario.username,
        "rol_anterior_id": rol_anterior_id,
        "rol_actual": None,
    }


@router.put(
    "/permisos/{rol_id}", response_model=dict, include_in_schema=False, deprecated=True
)
async def actualizar_permisos_rol(
    rol_id: int,
    permisos: dict,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    DEPRECATED: Usar PUT /api/v1/roles/{rol_id}/permisos en su lugar.
    Actualiza los permisos de un rol.
    Solo SUPERADMIN puede modificar permisos.
    """
    if current_user.rol_id != 1:  # Solo SUPERADMIN
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo SUPERADMIN puede modificar permisos de roles",
        )

    # Verificar que el rol existe
    result = await db.execute(select(Rol).where(Rol.id == rol_id))
    rol = result.scalar_one_or_none()

    if not rol:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rol no encontrado"
        )

    # No permitir modificar permisos del rol SUPERADMIN
    if rol.codigo == "SUPERADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No se pueden modificar los permisos del rol SUPERADMIN",
        )

    # Actualizar permisos
    rol.permisos = permisos
    await db.commit()

    return {
        "mensaje": f"Permisos del rol '{rol.nombre}' actualizados correctamente",
        "rol_id": rol.id,
        "rol_codigo": rol.codigo,
        "permisos_anteriores": rol.permisos,
        "permisos_nuevos": permisos,
    }


# Endpoint RESTful para actualizar permisos según propuesta: PUT /roles/{id}/permisos
@router.put("/{rol_id}/permisos", response_model=dict)
async def actualizar_permisos_rol_restful(
    rol_id: int,
    permisos: dict,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Actualiza los permisos de un rol (endpoint RESTful).
    Solo SUPERADMIN puede modificar permisos.
    """
    if current_user.rol_id != 1:  # Solo SUPERADMIN
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo SUPERADMIN puede modificar permisos de roles",
        )

    # Verificar que el rol existe
    result = await db.execute(select(Rol).where(Rol.id == rol_id))
    rol = result.scalar_one_or_none()

    if not rol:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rol no encontrado"
        )

    # No permitir modificar permisos del rol SUPERADMIN
    if rol.codigo == "SUPERADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No se pueden modificar los permisos del rol SUPERADMIN",
        )

    # Actualizar permisos
    rol.permisos = permisos
    await db.commit()

    return {
        "mensaje": f"Permisos del rol '{rol.nombre}' actualizados correctamente",
        "rol_id": rol.id,
        "rol_codigo": rol.codigo,
        "permisos": rol.permisos,
    }


@router.get(
    "/permisos/verificar", response_model=dict, include_in_schema=False, deprecated=True
)
async def verificar_permiso(
    recurso: str,
    accion: str,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    DEPRECATED: Usar GET /api/v1/usuarios/me/permisos/{permiso} en su lugar.
    Verifica si el usuario actual tiene un permiso específico.
    """
    if not current_user.rol_id:
        return {
            "tiene_permiso": False,
            "mensaje": "Usuario sin rol asignado",
            "recurso": recurso,
            "accion": accion,
        }

    result = await db.execute(select(Rol).where(Rol.id == current_user.rol_id))
    rol = result.scalar_one_or_none()

    if not rol:
        return {
            "tiene_permiso": False,
            "mensaje": "Rol no encontrado",
            "recurso": recurso,
            "accion": accion,
        }

    permisos = rol.permisos or {}

    # Verificar permiso all (acceso total)
    if permisos.get("all"):
        return {
            "tiene_permiso": True,
            "mensaje": "Acceso total concedido",
            "recurso": recurso,
            "accion": accion,
            "rol": rol.nombre,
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
        "permisos_rol": permisos,
    }


# Endpoint RESTful para verificar permisos del usuario actual
@router.get(
    "/usuarios/me/permisos/{permiso}",
    response_model=dict,
    include_in_schema=False,
    deprecated=True,
)
async def verificar_permiso_usuario_actual(
    permiso: str,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    DEPRECATED: Usar GET /api/v1/usuarios/me/permisos/{permiso} en su lugar.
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
        }

    # Verificar permiso específico del recurso
    permiso_recurso = permisos.get(recurso, "")
    tiene_permiso = accion.upper() in permiso_recurso.upper()

    if tiene_permiso:
        return {
            "tiene_permiso": True,
            "mensaje": "Permiso concedido",
            "recurso": recurso,
            "accion": accion,
            "rol": rol.nombre,
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Permiso denegado: {recurso}:{accion}",
        )


@router.post("", response_model=RolResponse, status_code=status.HTTP_201_CREATED)
async def crear_rol(
    rol_data: RolCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Crea un nuevo rol en el sistema.
    Solo SUPERADMIN puede crear roles.
    """
    # Solo SUPERADMIN puede crear roles
    if current_user.rol_id != 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo SUPERADMIN puede crear roles",
        )

    # Verificar que el código no exista
    result = await db.execute(select(Rol).where(Rol.codigo == rol_data.codigo))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ya existe un rol con el código '{rol_data.codigo}'",
        )

    # Crear el rol
    nuevo_rol = Rol(
        codigo=rol_data.codigo,
        nombre=rol_data.nombre,
        descripcion=rol_data.descripcion,
        permisos=rol_data.permisos,
        nivel_acceso=rol_data.nivel_acceso,
        activo=rol_data.activo,
    )

    db.add(nuevo_rol)
    await db.commit()
    await db.refresh(nuevo_rol)

    return nuevo_rol


@router.put("/{rol_id}", response_model=RolResponse)
async def actualizar_rol(
    rol_id: int,
    rol_data: RolCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Actualiza un rol existente.
    Solo SUPERADMIN puede actualizar roles.
    """
    # Solo SUPERADMIN puede actualizar roles
    if current_user.rol_id != 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo SUPERADMIN puede actualizar roles",
        )

    # Verificar que el rol existe
    result = await db.execute(select(Rol).where(Rol.id == rol_id))
    rol = result.scalar_one_or_none()
    if not rol:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rol no encontrado",
        )

    # Verificar que el código no exista (si se está cambiando)
    if rol_data.codigo != rol.codigo:
        result = await db.execute(select(Rol).where(Rol.codigo == rol_data.codigo))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Ya existe un rol con el código '{rol_data.codigo}'",
            )

    # Actualizar el rol
    rol.codigo = rol_data.codigo
    rol.nombre = rol_data.nombre
    rol.descripcion = rol_data.descripcion
    rol.permisos = rol_data.permisos
    rol.nivel_acceso = rol_data.nivel_acceso
    rol.activo = rol_data.activo

    await db.commit()
    await db.refresh(rol)

    return rol
