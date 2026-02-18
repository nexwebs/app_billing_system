"""
Entidad de Dominio: Cliente
Basado en tabla 'clientes' de query-user.sql
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
import re


@dataclass
class Cliente:
    """
    Entidad de dominio Cliente.

    Campos del SQL:
    - id SERIAL PRIMARY KEY
    - empresa_id UUID REFERENCES empresas(id)
    - tipo_documento VARCHAR(2) NOT NULL
    - numero_documento VARCHAR(15) NOT NULL
    - razon_social VARCHAR(300) NOT NULL
    - direccion VARCHAR(500)
    - email VARCHAR(100)
    - telefono VARCHAR(20)
    - limite_credito NUMERIC(12,2) DEFAULT 0
    - activo BOOLEAN DEFAULT TRUE
    """

    # Campos obligatorios
    tipo_documento: str
    numero_documento: str
    razon_social: str
    empresa_id: Any  # UUID

    # Campos opcionales
    id: Optional[int] = None
    codigo: Optional[str] = None
    nombre_comercial: Optional[str] = None
    nombres: Optional[str] = None
    apellido_paterno: Optional[str] = None
    apellido_materno: Optional[str] = None
    direccion: Optional[str] = None
    direccion_completa: Optional[str] = None
    ubigeo: Optional[str] = None
    departamento: Optional[str] = None
    provincia: Optional[str] = None
    distrito: Optional[str] = None
    referencia: Optional[str] = None
    telefono: Optional[str] = None
    celular: Optional[str] = None
    email: Optional[str] = None
    fecha_nacimiento: Optional[date] = None
    sexo: Optional[str] = None
    estado_civil: Optional[str] = None
    profesion: Optional[str] = None
    segmento: Optional[str] = None
    clasificacion: Optional[str] = None
    vendedor_asignado_id: Optional[int] = None

    # Límites de crédito
    limite_credito: Decimal = field(default_factory=lambda: Decimal("0"))
    credito_disponible: Decimal = field(default_factory=lambda: Decimal("0"))
    credito_utilizado: Decimal = field(default_factory=lambda: Decimal("0"))
    dias_credito: int = 0
    descuento_permitido: Decimal = field(default_factory=lambda: Decimal("0"))
    lista_precio: str = "REGULAR"
    tipo_cliente: str = "REGULAR"

    # Estadísticas
    fecha_primera_compra: Optional[date] = None
    fecha_ultima_compra: Optional[date] = None
    total_compras: Decimal = field(default_factory=lambda: Decimal("0"))
    cantidad_compras: int = 0
    promedio_compra: Decimal = field(default_factory=lambda: Decimal("0"))

    # Contactos y tags
    contactos: List[Dict[str, Any]] = field(default_factory=list)
    observaciones: Optional[str] = None
    tags: List[str] = field(default_factory=list)

    # Estado
    activo: bool = True

    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = None

    def __post_init__(self):
        """Validaciones de dominio."""
        self._validar_documento()
        self._validar_razon_social()
        self._validar_email()
        self._validar_credito()

    def _validar_documento(self):
        """Valida tipo y número de documento según SUNAT."""
        tipos_validos = ["0", "1", "4", "6", "7"]
        # 0=No domiciliado, 1=DNI, 4=Carnet extranjería, 6=RUC, 7=Pasaporte

        if self.tipo_documento not in tipos_validos:
            raise ValueError(f"Tipo de documento inválido. Use: {tipos_validos}")

        if not self.numero_documento:
            raise ValueError("Número de documento es obligatorio")

        if self.tipo_documento == "6":  # RUC
            if not re.match(r"^\d{11}$", self.numero_documento):
                raise ValueError("RUC debe tener 11 dígitos")
        elif self.tipo_documento == "1":  # DNI
            if not re.match(r"^\d{8}$", self.numero_documento):
                raise ValueError("DNI debe tener 8 dígitos")

    def _validar_razon_social(self):
        """Valida razón social."""
        if not self.razon_social or len(self.razon_social.strip()) < 2:
            raise ValueError("Razón social debe tener al menos 2 caracteres")
        if len(self.razon_social) > 300:
            raise ValueError("Razón social no puede exceder 300 caracteres")

    def _validar_email(self):
        """Valida email."""
        if self.email:
            if "@" not in self.email:
                raise ValueError("Email inválido")
            if len(self.email) > 100:
                raise ValueError("Email no puede exceder 100 caracteres")

    def _validar_credito(self):
        """Valida límites de crédito."""
        if self.limite_credito < 0:
            raise ValueError("Límite de crédito no puede ser negativo")
        if self.dias_credito < 0:
            raise ValueError("Días de crédito no pueden ser negativos")
        if not (0 <= self.descuento_permitido <= 100):
            raise ValueError("Descuento permitido debe estar entre 0 y 100")

    def documento_completo(self) -> str:
        """Retorna el documento formateado."""
        tipo_nombre = {
            "0": "ND",
            "1": "DNI",
            "4": "CE",
            "6": "RUC",
            "7": "PAS",
        }.get(self.tipo_documento, "DOC")
        return f"{tipo_nombre}: {self.numero_documento}"

    def nombre_completo(self) -> str:
        """Retorna nombre completo para persona natural."""
        if self.nombres:
            parts = [self.nombres]
            if self.apellido_paterno:
                parts.append(self.apellido_paterno)
            if self.apellido_materno:
                parts.append(self.apellido_materno)
            return " ".join(parts)
        return self.razon_social

    def puede_comprar_a_credito(self, monto: Decimal) -> bool:
        """Verifica si puede realizar una compra a crédito."""
        if self.limite_credito <= 0:
            return False
        return (self.credito_utilizado + monto) <= self.limite_credito

    def credito_restante(self) -> Decimal:
        """Calcula el crédito disponible."""
        return max(Decimal("0"), self.limite_credito - self.credito_utilizado)

    def es_cliente_frecuente(self) -> bool:
        """Determina si es cliente frecuente (>5 compras o >S/1000)."""
        return self.cantidad_compras >= 5 or self.total_compras >= 1000

    def agregar_compra(self, monto: Decimal):
        """Registra una nueva compra en las estadísticas."""
        self.total_compras += monto
        self.cantidad_compras += 1
        self.promedio_compra = self.total_compras / self.cantidad_compras
        self.fecha_ultima_compra = date.today()

        if not self.fecha_primera_compra:
            self.fecha_primera_compra = date.today()

    def actualizar_credito_utilizado(self, monto: Decimal):
        """Actualiza el crédito utilizado."""
        self.credito_utilizado += monto
        self.credito_disponible = self.credito_restante()
