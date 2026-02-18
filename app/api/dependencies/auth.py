from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.database import get_db
from app.core.security import get_current_user as security_get_current_user
from app.core.exceptions import AuthenticationError
from app.infrastructure.database.models import Usuario


# Esquema de seguridad para Swagger UI
security_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> Usuario:
    """
    Dependencia para obtener el usuario autenticado.

    Args:
        credentials: Credenciales HTTP Bearer
        db: Sesión de base de datos

    Returns:
        Usuario autenticado

    Raises:
        HTTPException: 401 si no está autenticado
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No se proporcionó token de autenticación",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    user = await security_get_current_user(db, token)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.activo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Usuario inactivo"
        )

    return user


async def get_current_active_user(
    current_user: Usuario = Depends(get_current_user),
) -> Usuario:
    """
    Verifica que el usuario esté activo.
    """
    if not current_user.activo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Usuario inactivo"
        )
    return current_user


async def require_permissions(required_permissions: list):
    """
    Factory para crear dependencias de permisos.

    Example:
        @router.post("/admin-only")
        async def admin_endpoint(
            user: Usuario = Depends(require_permissions(["admin"]))
        ):
            pass
    """

    async def permission_checker(
        current_user: Usuario = Depends(get_current_user),
    ) -> Usuario:
        # TODO: Implementar verificación de permisos basada en roles
        # Por ahora solo verifica que esté autenticado
        return current_user

    return permission_checker
