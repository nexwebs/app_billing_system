from datetime import datetime, timedelta, timezone
from typing import Optional, Union
import jwt
import bcrypt
from jwt.exceptions import PyJWTError, ExpiredSignatureError, InvalidTokenError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.infrastructure.database.models import Usuario


ALGORITHM = "HS256"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica si la contraseña coincide con el hash usando bcrypt."""
    password_bytes = plain_password.encode("utf-8")

    try:
        # Intentar decodificar como base64 primero (nuevo formato)
        import base64

        try:
            hash_bytes = base64.b64decode(hashed_password)
            return bcrypt.checkpw(password_bytes, hash_bytes)
        except:
            # Si falla base64, intentar como string directo (formato antiguo)
            if hashed_password.startswith("$2"):
                # Hash bcrypt en formato string
                hash_bytes = hashed_password.encode("utf-8")
            else:
                # Intentar latin-1 como último recurso
                hash_bytes = hashed_password.encode("latin-1")

            return bcrypt.checkpw(password_bytes, hash_bytes)
    except Exception as e:
        print(f"Error en verify_password: {e}")
        return False


def get_password_hash(password: str) -> str:
    """Genera un hash de la contraseña usando bcrypt."""
    password_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password_bytes, salt)
    # Almacenar como string base64 para evitar problemas de encoding
    import base64

    return base64.b64encode(hashed).decode("utf-8")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Crea un token JWT de acceso."""
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)

    return encoded_jwt


def create_refresh_token(data: dict) -> str:
    """Crea un token JWT de refresco (más largo)."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=7)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)

    return encoded_jwt


def decode_token(token: str) -> Optional[dict]:
    """Decodifica un token JWT y retorna el payload."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except (ExpiredSignatureError, InvalidTokenError, PyJWTError):
        return None


async def get_current_user(db: AsyncSession, token: str) -> Optional[Usuario]:
    """
    Obtiene el usuario actual a partir del token JWT.

    Args:
        db: Sesión de base de datos
        token: Token JWT

    Returns:
        Usuario si el token es válido, None si no
    """
    payload = decode_token(token)

    if payload is None:
        return None

    user_id = payload.get("sub")

    if user_id is None:
        return None

    # Convertir a int si es necesario
    if isinstance(user_id, str) and user_id.isdigit():
        user_id = int(user_id)

    result = await db.execute(select(Usuario).where(Usuario.id == user_id))
    user = result.scalar_one_or_none()

    return user


async def authenticate_user(
    db: AsyncSession, username: str, password: str
) -> Optional[Usuario]:
    """
    Autentica un usuario por username y contraseña.

    Args:
        db: Sesión de base de datos
        username: Nombre de usuario
        password: Contraseña en texto plano

    Returns:
        Usuario si la autenticación es exitosa, None si no
    """
    result = await db.execute(
        select(Usuario).where(
            (Usuario.username == username) | (Usuario.email == username)
        )
    )
    user = result.scalar_one_or_none()

    if user is None:
        return None

    if not verify_password(password, str(user.password_hash)):
        return None

    return user
