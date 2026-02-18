#!/usr/bin/env python3
"""
Script para crear el superusuario usando SQL directo.

Ejecutar DESPUÉS de haber creado la empresa con 03_empresa_inicial.sql:
    python scripts/create_superuser.py

Este script usa get_password_hash() del backend para generar el hash correcto.
"""

import asyncio
import sys
from pathlib import Path

# Agregar el directorio raíz al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select, text
from app.infrastructure.database.connection import AsyncSessionLocal
from app.infrastructure.database.models import Empresa, Sucursal
from app.core.security import get_password_hash


SUPERUSER_DATA = {
    "username": "clblommberg",
    "email": "admin@empresa.com",
    "password": "adminp7y",  # Contraseña en texto plano
    "nombres": "Super",
    "apellidos": "Administrador",
    "telefono": "999888777",
    "rol_id": 1,  # SUPERADMIN
}


async def get_empresa_and_sucursal(session):
    """Obtiene la empresa y sucursal creadas por el SQL."""
    # Buscar empresa
    result = await session.execute(select(Empresa).where(Empresa.ruc == "20123456789"))
    empresa = result.scalar_one_or_none()

    if not empresa:
        print(
            "❌ ERROR: No se encontró la empresa. Ejecuta primero 03_empresa_inicial.sql"
        )
        return None, None

    # Buscar sucursal principal
    result = await session.execute(
        select(Sucursal).where(
            Sucursal.empresa_id == empresa.id, Sucursal.codigo == "0000"
        )
    )
    sucursal = result.scalar_one_or_none()

    return empresa, sucursal


async def create_superuser():
    """Crea el superusuario usando SQL directo."""
    async with AsyncSessionLocal() as session:
        try:
            # Verificar si ya existe el usuario
            result = await session.execute(
                text("SELECT id FROM usuarios WHERE username = :username"),
                {"username": SUPERUSER_DATA["username"]},
            )
            existing = result.scalar_one_or_none()

            if existing:
                print(f"⚠️  El usuario '{SUPERUSER_DATA['username']}' ya existe.")
                print(f"   ID: {existing}")
                return

            # Obtener empresa y sucursal
            empresa, sucursal = await get_empresa_and_sucursal(session)
            if not empresa:
                return

            if not sucursal:
                print("❌ ERROR: No se encontró la sucursal principal.")
                return

            # Generar hash de contraseña
            password_hash = get_password_hash(SUPERUSER_DATA["password"])

            # Insertar usuario usando SQL directo con nextval
            sql = """
            INSERT INTO usuarios (
                id, username, email, password_hash, nombres, apellidos, 
                telefono, rol_id, empresa_id, sucursal_id, tipo_documento, numero_documento,
                verificado, activo, created_at, updated_at
            ) VALUES (
                nextval('usuarios_id_seq'), :username, :email, :password_hash, 
                :nombres, :apellidos, :telefono, :rol_id, 
                :empresa_id, :sucursal_id, :tipo_documento, :numero_documento,
                true, true, NOW(), NOW()
            )
            RETURNING id
            """

            result = await session.execute(
                text(sql),
                {
                    "username": SUPERUSER_DATA["username"],
                    "email": SUPERUSER_DATA["email"],
                    "password_hash": password_hash,
                    "nombres": SUPERUSER_DATA["nombres"],
                    "apellidos": SUPERUSER_DATA["apellidos"],
                    "telefono": SUPERUSER_DATA["telefono"],
                    "rol_id": SUPERUSER_DATA["rol_id"],
                    "empresa_id": str(empresa.id),
                    "sucursal_id": sucursal.id,
                    "tipo_documento": "1",  # DNI
                    "numero_documento": "00000000",
                },
            )
            user_id = result.scalar()
            await session.commit()

            print("✅ Superusuario creado exitosamente!")
            print(f"   ID: {user_id}")
            print(f"   Username: {SUPERUSER_DATA['username']}")
            print(f"   Email: {SUPERUSER_DATA['email']}")
            print(f"   Rol ID: {SUPERUSER_DATA['rol_id']} (SUPERADMIN)")
            print(f"   Empresa: {empresa.razon_social} (RUC: {empresa.ruc})")
            print(f"   Sucursal: {sucursal.nombre}")
            print(f"\n📝 Datos de acceso:")
            print(f"   URL: http://localhost:5173")
            print(f"   Usuario: {SUPERUSER_DATA['username']}")
            print(f"   Contraseña: {SUPERUSER_DATA['password']}")

        except Exception as e:
            await session.rollback()
            print(f"❌ ERROR al crear superusuario: {e}")
            raise


if __name__ == "__main__":
    print("🚀 Creando superusuario...")
    print("=" * 50)
    asyncio.run(create_superuser())
