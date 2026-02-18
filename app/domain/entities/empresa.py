"""
Entidad de Dominio: Empresa
Basado en tabla 'empresas' de query-user.sql
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional
from uuid import UUID, uuid4
import re


@dataclass
class Empresa:
    """
    Entidad de dominio Empresa.

    Campos del SQL:
    - id UUID PRIMARY KEY DEFAULT uuid_generate_v4()
    - ruc VARCHAR(11) UNIQUE NOT NULL
    - razon_social VARCHAR(300) NOT NULL
    - nombre_comercial VARCHAR(300)
    - direccion_fiscal VARCHAR(500)
    - ubigeo VARCHAR(6)
    - activo BOOLEAN DEFAULT TRUE
    """

    # Campos obligatorios
    ruc: str
    razon_social: str

    # ID autogenerado si no se provee
    id: UUID = field(default_factory=uuid4)

    # Campos opcionales
    nombre_comercial: Optional[str] = None
    direccion_fiscal: Optional[str] = None
    ubigeo: Optional[str] = None
    departamento: Optional[str] = None
    provincia: Optional[str] = None
    distrito: Optional[str] = None
    urbanizacion: Optional[str] = None
    telefono: Optional[str] = None
    email: Optional[str] = None
    web: Optional[str] = None
    logo_url: Optional[str] = None

    # Configuración SUNAT
    usuario_sol: Optional[str] = None
    regimen_sunat: str = "GENERAL"
    sistema_emision: str = "ONLINE"
    representante_legal: Optional[str] = None
    tipo_contribuyente: Optional[str] = None
    estado_contribuyente: Optional[str] = None
    condicion_contribuyente: Optional[str] = None
    agente_retencion: bool = False
    agente_percepcion: bool = False
    buen_contribuyente: bool = False
    fecha_inicio_actividades: Optional[date] = None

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
        self._validar_ubigeo()

    def _validar_ruc(self):
        """Valida que el RUC tenga exactamente 11 dígitos numéricos."""
        if not self.ruc:
            raise ValueError("RUC es obligatorio")

        if not re.match(r"^\d{11}$", self.ruc):
            raise ValueError("RUC debe tener exactamente 11 dígitos numéricos")

        # Validación adicional: dígito verificador (simplificada)
        # En producción, implementar algoritmo completo de validación RUC
        if self.ruc[0] not in ["1", "2"]:  # 1=persona, 2=empresa
            raise ValueError("RUC inválido: primer dígito debe ser 1 o 2")

    def _validar_razon_social(self):
        """Valida la razón social."""
        if not self.razon_social or len(self.razon_social.strip()) < 3:
            raise ValueError("Razón social debe tener al menos 3 caracteres")
        if len(self.razon_social) > 300:
            raise ValueError("Razón social no puede exceder 300 caracteres")

    def _validar_email(self):
        """Valida el email si se proporciona."""
        if self.email:
            if "@" not in self.email:
                raise ValueError("Email inválido")
            if len(self.email) > 100:
                raise ValueError("Email no puede exceder 100 caracteres")

    def _validar_ubigeo(self):
        """Valida el código ubigeo (6 dígitos)."""
        if self.ubigeo and not re.match(r"^\d{6}$", self.ubigeo):
            raise ValueError("Ubigeo debe tener 6 dígitos")

    def es_contribuyente_activo(self) -> bool:
        """Verifica si la empresa está activa y es contribuyente."""
        return self.activo and self.estado_contribuyente == "ACTIVO"

    def puede_emitir_comprobantes(self) -> bool:
        """Verifica si puede emitir comprobantes electrónicos."""
        return (
            self.activo
            and self.sistema_emision == "ONLINE"
            and self.usuario_sol is not None
        )

    def nombre_para_comprobante(self) -> str:
        """Retorna el nombre a usar en comprobantes."""
        return self.nombre_comercial or self.razon_social

    def direccion_completa(self) -> str:
        """Retorna la dirección completa formateada."""
        parts = []
        if self.direccion_fiscal:
            parts.append(self.direccion_fiscal)
        if self.urbanizacion:
            parts.append(self.urbanizacion)
        if self.distrito:
            parts.append(self.distrito)
        if self.provincia:
            parts.append(self.provincia)
        if self.departamento:
            parts.append(self.departamento)

        return ", ".join(parts) if parts else "Dirección no registrada"
