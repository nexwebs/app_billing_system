"""
Entidad de Dominio: Proveedor
Basado en tabla 'proveedores' de query-user.sql
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID
import re


@dataclass
class Proveedor:
    """
    Entidad de dominio Proveedor.

    Campos principales del SQL:
    - id SERIAL PRIMARY KEY
    - empresa_id UUID REFERENCES empresas(id)
    - ruc VARCHAR(11) NOT NULL
    - razon_social VARCHAR(300) NOT NULL
    - direccion VARCHAR(500)
    - telefono VARCHAR(20)
    - email VARCHAR(100)
    - dias_credito INT DEFAULT 0
    - limite_credito NUMERIC(12,2) DEFAULT 0
    - activo BOOLEAN DEFAULT TRUE
    """

    # Campos obligatorios
    ruc: str
    razon_social: str
    empresa_id: UUID

    # Opcionales
    id: Optional[int] = None
    codigo: Optional[str] = None
    nombre_comercial: Optional[str] = None
    direccion: Optional[str] = None
    ubigeo: Optional[str] = None
    telefono: Optional[str] = None
    email: Optional[str] = None

    # Contacto
    contacto_nombre: Optional[str] = None
    contacto_cargo: Optional[str] = None
    contacto_telefono: Optional[str] = None
    contacto_email: Optional[str] = None

    # Bancario
    banco: Optional[str] = None
    cuenta_bancaria: Optional[str] = None
    cuenta_interbancaria: Optional[str] = None
    moneda_preferida: str = "PEN"

    # Crédito
    dias_credito: int = 0
    limite_credito: Decimal = field(default_factory=lambda: Decimal("0"))

    # Clasificación
    calificacion: int = 0  # 0-5 estrellas
    tipo_proveedor: Optional[str] = None

    # Observaciones
    observaciones: Optional[str] = None

    # Estado
    activo: bool = True

    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = None

    def __post_init__(self):
        """Validaciones de dominio."""
        self._validar_ruc()
        self._validar_razon_social()
        self._validar_email()
        self._validar_calificacion()
        self._validar_credito()

    def _validar_ruc(self):
        """Valida RUC (11 dígitos)."""
        if not self.ruc:
            raise ValueError("RUC es obligatorio")

        if not re.match(r"^\d{11}$", self.ruc):
            raise ValueError("RUC debe tener exactamente 11 dígitos numéricos")

        if self.ruc[0] not in ["1", "2"]:
            raise ValueError("RUC inválido: primer dígito debe ser 1 o 2")

    def _validar_razon_social(self):
        """Valida razón social."""
        if not self.razon_social or len(self.razon_social.strip()) < 3:
            raise ValueError("Razón social debe tener al menos 3 caracteres")
        if len(self.razon_social) > 300:
            raise ValueError("Razón social no puede exceder 300 caracteres")

    def _validar_email(self):
        """Valida email."""
        if self.email:
            if "@" not in self.email:
                raise ValueError("Email inválido")
            if len(self.email) > 100:
                raise ValueError("Email no puede exceder 100 caracteres")

        if self.contacto_email:
            if "@" not in self.contacto_email:
                raise ValueError("Email de contacto inválido")

    def _validar_calificacion(self):
        """Valida calificación (0-5)."""
        if not (0 <= self.calificacion <= 5):
            raise ValueError("Calificación debe estar entre 0 y 5")

    def _validar_credito(self):
        """Valida límites de crédito."""
        if self.limite_credito < 0:
            raise ValueError("Límite de crédito no puede ser negativo")
        if self.dias_credito < 0:
            raise ValueError("Días de crédito no pueden ser negativos")

    def es_preferencial(self) -> bool:
        """Verifica si es proveedor preferencial (calificación >= 4)."""
        return self.calificacion >= 4

    def tiene_credito(self) -> bool:
        """Verifica si tiene línea de crédito."""
        return self.limite_credito > 0 and self.dias_credito > 0

    def cuenta_bancaria_completa(self) -> str:
        """Retorna cuenta bancaria formateada."""
        if self.cuenta_interbancaria:
            return f"CCI: {self.cuenta_interbancaria}"
        elif self.cuenta_bancaria:
            return f"Cta: {self.cuenta_bancaria}"
        return "No registrada"
