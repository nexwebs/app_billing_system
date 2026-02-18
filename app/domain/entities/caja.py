"""
Entidad de Dominio: Caja
Basado en tabla 'cajas' de query-user.sql
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID


class EstadoCaja(str, Enum):
    """Estados posibles de una caja."""

    ABIERTA = "ABIERTA"
    CERRADA = "CERRADA"


class TipoMovimiento(str, Enum):
    """Tipos de movimiento de caja."""

    INGRESO = "INGRESO"
    EGRESO = "EGRESO"


@dataclass
class MovimientoCaja:
    """Movimiento individual de caja."""

    tipo: TipoMovimiento
    concepto: str
    monto: Decimal
    medio_pago_id: Optional[int] = None
    referencia: Optional[str] = None
    categoria_movimiento: Optional[str] = None
    observaciones: Optional[str] = None
    usuario_id: Optional[int] = None
    fecha: datetime = field(default_factory=datetime.now)

    def __post_init__(self):
        if self.monto <= 0:
            raise ValueError("Monto debe ser mayor a 0")


@dataclass
class Caja:
    """
    Entidad de dominio Caja.

    Campos principales del SQL:
    - id SERIAL PRIMARY KEY
    - empresa_id UUID REFERENCES empresas(id)
    - sucursal_id INT REFERENCES sucursales(id)
    - codigo VARCHAR(20) NOT NULL
    - nombre VARCHAR(100) NOT NULL
    - tipo VARCHAR(50) DEFAULT 'PRINCIPAL'
    - moneda VARCHAR(3) DEFAULT 'PEN'
    - saldo_inicial NUMERIC(12,2) DEFAULT 0
    - saldo_actual NUMERIC(12,2) DEFAULT 0
    - total_ingresos NUMERIC(12,2) DEFAULT 0
    - total_egresos NUMERIC(12,2) DEFAULT 0
    - estado VARCHAR(20) DEFAULT 'CERRADA'
    - activo BOOLEAN DEFAULT TRUE
    """

    # Campos obligatorios
    empresa_id: UUID
    sucursal_id: int
    codigo: str
    nombre: str

    # Opcionales
    id: Optional[int] = None
    descripcion: Optional[str] = None
    tipo: str = "PRINCIPAL"
    moneda: str = "PEN"

    # Saldos
    saldo_inicial: Decimal = field(default_factory=lambda: Decimal("0"))
    saldo_actual: Decimal = field(default_factory=lambda: Decimal("0"))
    total_ingresos: Decimal = field(default_factory=lambda: Decimal("0"))
    total_egresos: Decimal = field(default_factory=lambda: Decimal("0"))

    # Estado
    estado: EstadoCaja = EstadoCaja.CERRADA

    # Apertura
    fecha_apertura: Optional[datetime] = None
    fecha_cierre: Optional[datetime] = None
    usuario_apertura_id: Optional[int] = None
    usuario_cierre_id: Optional[int] = None
    observaciones_apertura: Optional[str] = None
    observaciones_cierre: Optional[str] = None

    # Movimientos
    movimientos: List[MovimientoCaja] = field(default_factory=list)

    # Estado
    activo: bool = True

    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = None

    def __post_init__(self):
        """Validaciones de dominio."""
        self._validar_codigo()
        self._validar_moneda()

    def _validar_codigo(self):
        """Valida código de caja."""
        if not self.codigo or len(self.codigo.strip()) < 1:
            raise ValueError("Código es obligatorio")
        if len(self.codigo) > 20:
            raise ValueError("Código no puede exceder 20 caracteres")

    def _validar_moneda(self):
        """Valida moneda."""
        monedas_validas = ["PEN", "USD"]
        if self.moneda not in monedas_validas:
            raise ValueError(f"Moneda inválida. Use: {monedas_validas}")

    def esta_abierta(self) -> bool:
        """Verifica si la caja está abierta."""
        return self.estado == EstadoCaja.ABIERTA

    def esta_cerrada(self) -> bool:
        """Verifica si la caja está cerrada."""
        return self.estado == EstadoCaja.CERRADA

    def puede_abrir(self) -> bool:
        """Verifica si se puede abrir la caja."""
        return self.esta_cerrada() and self.activo

    def puede_cerrar(self) -> bool:
        """Verifica si se puede cerrar la caja."""
        return self.esta_abierta()

    def abrir(
        self, monto_apertura: Decimal, usuario_id: int, observaciones: str = None
    ):
        """Abre la caja."""
        if not self.puede_abrir():
            raise ValueError("No se puede abrir la caja")

        if monto_apertura < 0:
            raise ValueError("Monto de apertura no puede ser negativo")

        self.saldo_inicial = monto_apertura
        self.saldo_actual = monto_apertura
        self.total_ingresos = Decimal("0")
        self.total_egresos = Decimal("0")
        self.estado = EstadoCaja.ABIERTA
        self.fecha_apertura = datetime.now()
        self.usuario_apertura_id = usuario_id
        self.observaciones_apertura = observaciones
        self.fecha_cierre = None
        self.usuario_cierre_id = None
        self.observaciones_cierre = None

    def cerrar(self, monto_cierre: Decimal, usuario_id: int, observaciones: str = None):
        """Cierra la caja."""
        if not self.puede_cerrar():
            raise ValueError("La caja no está abierta")

        if monto_cierre < 0:
            raise ValueError("Monto de cierre no puede ser negativo")

        self.estado = EstadoCaja.CERRADA
        self.fecha_cierre = datetime.now()
        self.usuario_cierre_id = usuario_id
        self.observaciones_cierre = observaciones

    def registrar_ingreso(self, movimiento: MovimientoCaja):
        """Registra un ingreso en caja."""
        if not self.esta_abierta():
            raise ValueError("La caja debe estar abierta")

        if movimiento.tipo != TipoMovimiento.INGRESO:
            raise ValueError("Tipo de movimiento debe ser INGRESO")

        self.saldo_actual += movimiento.monto
        self.total_ingresos += movimiento.monto
        self.movimientos.append(movimiento)

    def registrar_egreso(self, movimiento: MovimientoCaja):
        """Registra un egreso en caja."""
        if not self.esta_abierta():
            raise ValueError("La caja debe estar abierta")

        if movimiento.tipo != TipoMovimiento.EGRESO:
            raise ValueError("Tipo de movimiento debe ser EGRESO")

        if movimiento.monto > self.saldo_actual:
            raise ValueError("Saldo insuficiente en caja")

        self.saldo_actual -= movimiento.monto
        self.total_egresos += movimiento.monto
        self.movimientos.append(movimiento)

    def calcular_diferencia(self, monto_cierre: Decimal) -> Decimal:
        """Calcula diferencia entre saldo sistema y saldo real."""
        return monto_cierre - self.saldo_actual

    def tiene_diferencia(
        self, monto_cierre: Decimal, tolerancia: Decimal = Decimal("0.50")
    ) -> bool:
        """Verifica si hay diferencia significativa."""
        diferencia = abs(self.calcular_diferencia(monto_cierre))
        return diferencia > tolerancia

    def total_movimientos(self) -> int:
        """Retorna total de movimientos del día."""
        return len(self.movimientos)

    def balance(self) -> Decimal:
        """Retorna balance (ingresos - egresos)."""
        return self.total_ingresos - self.total_egresos
