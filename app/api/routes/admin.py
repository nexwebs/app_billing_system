"""
Endpoints administrativos para setup y gestión del sistema.
"""

from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select

from app.api.dependencies import get_db, get_current_user
from app.infrastructure.database.models import Empresa, Usuario
from app.core.security import get_password_hash
from app.schemas import MessageResponse

router = APIRouter(tags=["Administración"])


# Datos por defecto para el setup inicial
DEFAULT_EMPRESA = {
    "ruc": "20607479462",
    "razon_social": "CONSULTORIA FINANCIERA PRIME S.A.C.",
    "nombre_comercial": "CONSULTORIA FINANCIERA PRIME",
    "direccion_fiscal": "CAL.MANCO CAPAC CUADRA 5 MZA. B LOTE. 26 INT. B URB. SAN MARTIN",
    "ubigeo": "150133",
    "departamento": "LIMA",
    "provincia": "LIMA",
    "distrito": "SAN JUAN DE MIRAFLORES",
    "urbanizacion": "SAN MARTIN",
    "telefono": "+51 907 321 211",
    "email": "clblommberg@gmail.com",
    "web": "https://nexwebs.soy.pe",
    "representante_legal": "QUISPE ALARCON CLAUDIO VALERIO",
    "tipo_contribuyente": "SOCIEDAD ANONIMA CERRADA",
    "estado_contribuyente": "BAJA DE OFICIO",
    "condicion_contribuyente": "HABIDO",
    "sistema_emision": "ONLINE",
    "regimen_sunat": "GENERAL",
}

DEFAULT_USUARIO = {
    "username": "clblommberg",
    "password": "adminp7y",
    "email": "clblommberg@gmail.com",
    "nombres": "Claudio",
    "apellidos": "Quispe Alarcon",
    "tipo_documento": "1",
    "numero_documento": "74225991",
    "telefono": "+51 907 321 211",
    "direccion": "CAL.MANCO CAPAC CUADRA 5 MZA. B LOTE. 26 INT. B",
}


def check_superadmin_access(current_user: Usuario):
    """Verifica que el usuario sea SUPERADMIN"""
    if current_user.rol_id != 1:  # Solo SUPERADMIN
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo SUPERADMIN puede realizar operaciones administrativas",
        )


@router.post("/setup", response_model=MessageResponse)
async def setup_inicial(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Setup inicial del sistema.

    Crea la empresa principal y el usuario administrador.
    Solo funciona si no hay empresas registradas.
    Requiere autenticación como SUPERADMIN.
    """
    check_superadmin_access(current_user)

    # Verificar que no existan empresas
    result = await db.execute(select(func.count(Empresa.id)))
    count = result.scalar()

    if count > 0:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Setup inicial ya fue ejecutado. El sistema ya tiene empresas registradas.",
        )

    try:
        # PASO 1: Crear empresa principal directamente
        empresa_data = {
            "ruc": DEFAULT_EMPRESA["ruc"],
            "razon_social": DEFAULT_EMPRESA["razon_social"],
            "nombre_comercial": DEFAULT_EMPRESA.get("nombre_comercial"),
            "direccion_fiscal": DEFAULT_EMPRESA["direccion_fiscal"],
            "ubigeo": DEFAULT_EMPRESA["ubigeo"],
            "departamento": DEFAULT_EMPRESA["departamento"],
            "provincia": DEFAULT_EMPRESA["provincia"],
            "distrito": DEFAULT_EMPRESA["distrito"],
            "urbanizacion": DEFAULT_EMPRESA.get("urbanizacion"),
            "telefono": DEFAULT_EMPRESA["telefono"],
            "email": DEFAULT_EMPRESA["email"],
            "web": DEFAULT_EMPRESA.get("web"),
            "representante_legal": DEFAULT_EMPRESA["representante_legal"],
            "tipo_contribuyente": DEFAULT_EMPRESA["tipo_contribuyente"],
            "estado_contribuyente": DEFAULT_EMPRESA["estado_contribuyente"],
            "condicion_contribuyente": DEFAULT_EMPRESA["condicion_contribuyente"],
            "sistema_emision": DEFAULT_EMPRESA["sistema_emision"],
            "regimen_sunat": DEFAULT_EMPRESA["regimen_sunat"],
        }

        empresa = Empresa(**empresa_data)
        db.add(empresa)
        await db.commit()
        await db.refresh(empresa)

        # PASO 2: Crear usuario administrador
        usuario_data = {
            "username": DEFAULT_USUARIO["username"],
            "password_hash": get_password_hash(DEFAULT_USUARIO["password"]),
            "email": DEFAULT_USUARIO["email"],
            "nombres": DEFAULT_USUARIO["nombres"],
            "apellidos": DEFAULT_USUARIO["apellidos"],
            "tipo_documento": DEFAULT_USUARIO["tipo_documento"],
            "numero_documento": DEFAULT_USUARIO["numero_documento"],
            "telefono": DEFAULT_USUARIO["telefono"],
            "direccion": DEFAULT_USUARIO["direccion"],
            "empresa_id": empresa.id,
            "rol_id": 1,  # SUPERADMIN
            "activo": True,
            "verificado": True,
        }

        usuario = Usuario(**usuario_data)
        db.add(usuario)
        await db.commit()

        return MessageResponse(
            message="Setup inicial completado exitosamente",
            details={
                "empresa_creada": {
                    "id": str(empresa.id),
                    "ruc": empresa.ruc,
                    "razon_social": empresa.razon_social,
                },
                "usuario_creado": {
                    "id": usuario.id,
                    "username": usuario.username,
                    "email": usuario.email,
                    "rol": "SUPERADMIN",
                },
                "credenciales": {
                    "username": DEFAULT_USUARIO["username"],
                    "password": DEFAULT_USUARIO["password"],
                },
            },
        )

    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error durante el setup: {str(e)}",
        )


@router.get("/setup/status")
async def verificar_estado_setup(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Verifica si el setup inicial ya fue ejecutado.
    Requiere autenticación como SUPERADMIN.
    """
    check_superadmin_access(current_user)

    result = await db.execute(select(func.count(Empresa.id)))
    count_empresas = result.scalar()

    result = await db.execute(select(func.count(Usuario.id)))
    count_usuarios = result.scalar()

    return {
        "setup_completado": count_empresas > 0,
        "empresas_registradas": count_empresas,
        "usuarios_registrados": count_usuarios,
        "setup_disponible": count_empresas == 0,
    }
