"""
Endpoints de autenticación refactorizados con schemas Expand.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from app.api.dependencies import get_db, get_current_user
from app.core import (
    authenticate_user,
    create_access_token,
    create_refresh_token,
    verify_password,
    get_password_hash,
    EntityNotFound,
    ValidationError,
)
from app.schemas import (
    UsuarioLoginExpand,
    UsuarioLoginResponseExpand,
    UsuarioCreate,
    UsuarioResponseExpand,
    MessageResponseExpand,
    TokenRefreshExpand,
)
from app.repositories.base import BaseRepository
from app.infrastructure.database.models import Usuario, Rol


router = APIRouter(tags=["Autenticación"])
security = HTTPBearer()


async def _expand_user_relations(
    db: AsyncSession, user: Usuario, expand: Optional[str] = None
) -> dict:
    """Carga las relaciones del usuario según el parámetro expand."""
    result = {"usuario": user}

    if not expand:
        return result

    expand_fields = [f.strip() for f in expand.split(",")]

    if "empresa" in expand_fields and user.empresa_id:
        from app.repositories.empresa_repository import EmpresaRepository

        empresa_repo = EmpresaRepository()
        empresa = await empresa_repo.get_by_id(db, user.empresa_id)
        result["empresa"] = empresa

    if "rol" in expand_fields and user.rol_id:
        rol_repo = BaseRepository(Rol)
        rol = await rol_repo.get(db, user.rol_id)
        result["rol"] = rol

    if "sucursal" in expand_fields and user.sucursal_id:
        from app.repositories.sucursal_repository import SucursalRepository

        sucursal_repo = SucursalRepository()
        sucursal = await sucursal_repo.get_by_id(db, user.sucursal_id)
        result["sucursal"] = sucursal

    return result


async def _build_user_response_expand(
    db: AsyncSession, user: Usuario, expand_data: dict
) -> UsuarioResponseExpand:
    """Construye la respuesta de usuario con datos expandidos."""
    # Construir diccionario base del usuario (sin relaciones lazy-loaded)
    user_dict = {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "nombres": user.nombres,
        "apellidos": user.apellidos,
        "tipo_documento": user.tipo_documento,
        "numero_documento": user.numero_documento,
        "telefono": user.telefono,
        "direccion": user.direccion,
        "foto_url": user.foto_url,
        "rol_id": user.rol_id,
        "sucursal_id": user.sucursal_id,
        "almacen_id": user.almacen_id,
        "caja_asignada_id": user.caja_asignada_id,
        "empresa_id": user.empresa_id,
        "activo": user.activo,
        "verificado": user.verificado,
        "requiere_cambio_password": user.requiere_cambio_password,
        "intentos_fallidos": user.intentos_fallidos,
        "bloqueado_hasta": user.bloqueado_hasta,
        "ultimo_acceso": user.ultimo_acceso,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
        # Relaciones expandibles (inicialmente None)
        "empresa": None,
        "rol": None,
        "sucursal": None,
        "permisos": None,
        "permisos_dict": None,
    }

    # Agregar relaciones expandidas
    if "empresa" in expand_data and expand_data["empresa"]:
        empresa = expand_data["empresa"]
        user_dict["empresa"] = {
            "id": empresa.id,
            "ruc": empresa.ruc,
            "razon_social": empresa.razon_social,
            "nombre_comercial": empresa.nombre_comercial,
            "direccion_fiscal": empresa.direccion_fiscal,
            "ubigeo": empresa.ubigeo,
            "departamento": empresa.departamento,
            "provincia": empresa.provincia,
            "distrito": empresa.distrito,
            "telefono": empresa.telefono,
            "email": empresa.email,
            "regimen_sunat": empresa.regimen_sunat,
            "activo": empresa.activo,
            "created_at": empresa.created_at,
            "updated_at": empresa.updated_at,
        }

    if "rol" in expand_data and expand_data["rol"]:
        rol = expand_data["rol"]
        user_dict["rol"] = {
            "id": rol.id,
            "codigo": rol.codigo,
            "nombre": rol.nombre,
            "descripcion": rol.descripcion,
            "permisos": rol.permisos,
            "nivel_acceso": rol.nivel_acceso,
            "activo": rol.activo,
            "created_at": rol.created_at,
            "updated_at": rol.updated_at,
        }
        user_dict["permisos_dict"] = rol.permisos

    if "sucursal" in expand_data and expand_data["sucursal"]:
        sucursal = expand_data["sucursal"]
        user_dict["sucursal"] = {
            "id": sucursal.id,
            "codigo": sucursal.codigo,
            "nombre": sucursal.nombre,
            "direccion": sucursal.direccion,
            "telefono": sucursal.telefono,
            "email": sucursal.email,
            "es_principal": sucursal.es_principal,
            "activo": sucursal.activo,
            "empresa_id": sucursal.empresa_id,
            "created_at": sucursal.created_at,
            "updated_at": sucursal.updated_at,
        }

    return UsuarioResponseExpand.model_validate(user_dict)


@router.post("/login", response_model=UsuarioLoginResponseExpand)
async def login(credentials: UsuarioLoginExpand, db: AsyncSession = Depends(get_db)):
    """
    Iniciar sesión con username/email y contraseña.

    El parámetro `expand` permite incluir relaciones:
    - empresa: Datos de la empresa del usuario
    - rol: Información del rol y permisos
    - sucursal: Datos de la sucursal asignada
    """
    user = await authenticate_user(db, credentials.username, credentials.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Cargar relaciones si se solicitan
    expand_data = await _expand_user_relations(db, user, credentials.expand)

    # Crear tokens
    access_token = create_access_token(
        data={"sub": str(user.id), "username": user.username}
    )
    refresh_token = create_refresh_token(data={"sub": str(user.id)})

    # Construir respuesta expandida
    user_response = await _build_user_response_expand(db, user, expand_data)

    return UsuarioLoginResponseExpand(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=1800,  # 30 minutos
        usuario=user_response,
        requires_password_change=user.requiere_cambio_password or False,
    )


@router.post("/refresh", response_model=UsuarioLoginResponseExpand)
async def refresh_token(
    token_data: TokenRefreshExpand, db: AsyncSession = Depends(get_db)
):
    """
    Refrescar token de acceso usando refresh token.

    El parámetro `expand` permite incluir relaciones en la respuesta.
    """
    from app.core.security import decode_token

    payload = decode_token(token_data.refresh_token)

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token inválido"
        )

    user_id = payload.get("sub")

    # Obtener usuario
    repo = BaseRepository(Usuario)
    user = await repo.get(db, int(user_id))

    if not user or not user.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado o inactivo",
        )

    # Cargar relaciones si se solicitan
    expand_data = await _expand_user_relations(db, user, token_data.expand)

    # Crear nuevos tokens
    access_token = create_access_token(
        data={"sub": str(user.id), "username": user.username}
    )
    refresh_token = create_refresh_token(data={"sub": str(user.id)})

    # Construir respuesta expandida
    user_response = await _build_user_response_expand(db, user, expand_data)

    return UsuarioLoginResponseExpand(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=1800,
        usuario=user_response,
        requires_password_change=user.requiere_cambio_password or False,
    )


@router.post("/register", response_model=UsuarioResponseExpand, status_code=201)
async def register(user_data: UsuarioCreate, db: AsyncSession = Depends(get_db)):
    """
    Registrar un nuevo usuario.
    """
    # Verificar si username existe
    result = await db.execute(
        select(Usuario).where(Usuario.username == user_data.username)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="El username ya está en uso"
        )

    # Verificar si email existe
    if user_data.email:
        result = await db.execute(
            select(Usuario).where(Usuario.email == user_data.email)
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El email ya está en uso",
            )

    # Crear usuario
    repo = BaseRepository(Usuario)

    user_dict = user_data.model_dump()
    password = user_dict.pop("password")
    user_dict["password_hash"] = get_password_hash(password)

    user = await repo.create(db, obj_in=user_dict)
    await db.commit()

    return UsuarioResponseExpand.model_validate(user)


@router.get("/me", response_model=UsuarioResponseExpand)
async def get_me(
    expand: Optional[str] = Query(
        None, description="Campos a expandir: empresa,rol,sucursal,almacen"
    ),
    current_user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Obtener información del usuario autenticado con relaciones expandibles.

    Query params:
    - expand: Lista de relaciones a incluir (empresa,rol,sucursal,almacen)
    """
    # Cargar relaciones si se solicitan
    expand_data = await _expand_user_relations(db, current_user, expand)

    return await _build_user_response_expand(db, current_user, expand_data)
