"""
Entidad de Dominio: Usuario
Basado en tabla 'usuarios' de query-user.sql
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import UUID


@dataclass
class Usuario:
    """
    Entidad de dominio Usuario.

    Campos del SQL:
    - id SERIAL PRIMARY KEY
    - empresa_id UUID REFERENCES empresas(id)
    - username VARCHAR(50) UNIQUE NOT NULL
    - password_hash VARCHAR(255) NOT NULL
    - email VARCHAR(100)
    - nombres VARCHAR(100)
    - apellidos VARCHAR(100)
    - tipo_documento VARCHAR(2) DEFAULT '1'
    - numero_documento VARCHAR(15)
    - telefono VARCHAR(20)
    - direccion VARCHAR(500)
    - foto_url VARCHAR(500)
    - rol_id INT REFERENCES roles(id)
    - activo BOOLEAN DEFAULT TRUE
    """

    # Campos obligatorios
    id: int
    username: str
    password_hash: str
    empresa_id: UUID

    # Campos opcionales
    email: Optional[str] = None
    nombres: Optional[str] = None
    apellidos: Optional[str] = None
    tipo_documento: str = "1"  # 1=DNI por defecto
    numero_documento: Optional[str] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    foto_url: Optional[str] = None
    rol_id: Optional[int] = None

    # Campos de estado
    activo: bool = True
    verificado: bool = False
    requiere_cambio_password: bool = True
    intentos_fallidos: int = 0

    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = None
    ultimo_acceso: Optional[datetime] = None

    def __post_init__(self):
        """Validaciones de dominio."""
        self._validar_username()
        self._validar_email()
        self._validar_documento()

    def _validar_username(self):
        """Valida que el username tenga entre 3 y 50 caracteres."""
        if not self.username or len(self.username) < 3:
            raise ValueError("Username debe tener al menos 3 caracteres")
        if len(self.username) > 50:
            raise ValueError("Username no puede exceder 50 caracteres")

    def _validar_email(self):
        """Valida formato básico de email."""
        if self.email and "@" not in self.email:
            raise ValueError("Email debe contener @")
        if self.email and len(self.email) > 100:
            raise ValueError("Email no puede exceder 100 caracteres")

    def _validar_documento(self):
        """Valida tipo y número de documento."""
        if self.tipo_documento not in ["0", "1", "4", "6", "7"]:
            raise ValueError("Tipo de documento inválido")

        if self.tipo_documento == "6" and self.numero_documento:  # RUC
            if len(self.numero_documento) != 11:
                raise ValueError("RUC debe tener 11 dígitos")

        if self.tipo_documento == "1" and self.numero_documento:  # DNI
            if len(self.numero_documento) != 8:
                raise ValueError("DNI debe tener 8 dígitos")

    def esta_bloqueado(self) -> bool:
        """Verifica si el usuario está bloqueado por intentos fallidos."""
        return self.intentos_fallidos >= 5

    def puede_autenticar(self) -> bool:
        """Verifica si el usuario puede autenticarse."""
        return self.activo and not self.esta_bloqueado()

    def nombre_completo(self) -> str:
        """Retorna el nombre completo del usuario."""
        if self.nombres and self.apellidos:
            return f"{self.nombres} {self.apellidos}"
        return self.username

    def registrar_intento_fallido(self):
        """Incrementa el contador de intentos fallidos."""
        self.intentos_fallidos += 1

    def resetear_intentos(self):
        """Resetea los intentos fallidos tras login exitoso."""
        self.intentos_fallidos = 0
        self.ultimo_acceso = datetime.now()
