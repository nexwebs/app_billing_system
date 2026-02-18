"""
Entidad de Dominio: Compra
Basado en tabla 'compras' de query-user.sql
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID


@dataclass
class DetalleCompraItem:
    """Item individual de una compra.

    Soporta tanto productos (inventario) como items de gasto (servicios/operativos).
    Según NIIF:
    - PRODUCTOS: Van al inventario (Activo)
    - GASTOS: Van directo a resultados (Gasto)
    """

    # Identificación del item
    tipo_item: str = "PRODUCTO"  # PRODUCTO o GASTO
    referencia_id: Optional[int] = None  # ID del producto o item de gasto
    producto_id: Optional[int] = None  # Legacy support

    # Datos del item
    descripcion: str = ""
    cantidad: Decimal = field(default_factory=lambda: Decimal("1"))
    precio_unitario: Decimal = field(default_factory=lambda: Decimal("0"))
    valor_unitario: Decimal = field(default_factory=lambda: Decimal("0"))

    # Impuestos y descuentos
    codigo_afectacion_igv: str = "10"  # 10=Gravado, 20=Exonerado, 30=Inafecto
    descuento: Decimal = field(default_factory=lambda: Decimal("0"))

    # Control de inventario (solo para PRODUCTOS)
    almacen_id: Optional[int] = None
    numero_lote: Optional[str] = None
    fecha_produccion: Optional[date] = None
    fecha_vencimiento: Optional[date] = None

    # Contabilidad (especialmente para GASTOS - NIIF)
    cuenta_contable: Optional[str] = None  # Cuenta del PCGE (ej: 60111, 63411)
    centro_costo: Optional[str] = None

    # Calculados
    subtotal: Decimal = field(default_factory=lambda: Decimal("0"))
    igv: Decimal = field(default_factory=lambda: Decimal("0"))
    isc: Decimal = field(default_factory=lambda: Decimal("0"))
    total: Decimal = field(default_factory=lambda: Decimal("0"))

    def __post_init__(self):
        self._calcular_totales()

    def _calcular_totales(self):
        """Calcula subtotal, IGV y total del ítem."""
        cantidad = self.cantidad
        valor_unitario = self.valor_unitario

        # Subtotal
        self.subtotal = (cantidad * valor_unitario) - self.descuento

        # IGV según afectación
        if self.codigo_afectacion_igv == "10":  # Gravado
            self.igv = self.subtotal * Decimal("0.18")
        else:
            self.igv = Decimal("0")

        self.total = self.subtotal + self.igv + self.isc


@dataclass
class Compra:
    """
    Entidad de dominio Compra.

    Campos principales del SQL:
    - id SERIAL PRIMARY KEY
    - empresa_id UUID REFERENCES empresas(id)
    - sucursal_id INT REFERENCES sucursales(id)
    - proveedor_id INT REFERENCES proveedores(id)
    - tipo_comprobante VARCHAR(2) NOT NULL
    - serie VARCHAR(4) NOT NULL
    - numero VARCHAR(8) NOT NULL
    - fecha_emision DATE NOT NULL
    - total NUMERIC(12,2) NOT NULL
    - estado VARCHAR(20) DEFAULT 'REGISTRADO'
    - estado_pago VARCHAR(20) DEFAULT 'PENDIENTE'
    - anulado BOOLEAN DEFAULT FALSE
    """

    # Campos obligatorios
    empresa_id: UUID
    sucursal_id: int
    proveedor_id: int
    tipo_comprobante: str  # 01=Factura, 03=Boleta, etc.
    serie: str
    numero: str
    fecha_emision: date
    importe_total: Decimal

    # Opcionales
    id: Optional[int] = None
    fecha_recepcion: Optional[date] = None
    fecha_vencimiento: Optional[date] = None

    # Referencias
    orden_compra: Optional[str] = None
    guia_remision: Optional[str] = None

    # Moneda
    moneda: str = "PEN"
    tipo_cambio: Decimal = field(default_factory=lambda: Decimal("1.0000"))

    # Forma de pago
    forma_pago: str = "CONTADO"

    # Totales
    subtotal_gravado: Decimal = field(default_factory=lambda: Decimal("0"))
    subtotal_exonerado: Decimal = field(default_factory=lambda: Decimal("0"))
    subtotal_inafecto: Decimal = field(default_factory=lambda: Decimal("0"))
    igv: Decimal = field(default_factory=lambda: Decimal("0"))
    isc: Decimal = field(default_factory=lambda: Decimal("0"))
    icbper: Decimal = field(default_factory=lambda: Decimal("0"))
    otros_cargos: Decimal = field(default_factory=lambda: Decimal("0"))
    descuento: Decimal = field(default_factory=lambda: Decimal("0"))

    # Almacén destino
    almacen_destino_id: Optional[int] = None

    # Items de la compra
    detalles: List[DetalleCompraItem] = field(default_factory=list)

    # Detracción/Retención
    detraccion_aplicable: bool = False
    monto_detraccion: Optional[Decimal] = None
    retencion_aplicable: bool = False
    monto_retencion: Optional[Decimal] = None

    # Estado
    estado: str = "REGISTRADO"  # REGISTRADO, EN_PROCESO, COMPLETADO
    estado_pago: str = "PENDIENTE"  # PENDIENTE, PARCIAL, PAGADO

    # Anulación
    anulado: bool = False
    fecha_anulacion: Optional[datetime] = None

    # Observaciones
    observaciones: Optional[str] = None
    usuario_id: Optional[int] = None
    caja_id: Optional[int] = None  # Caja para pagos en efectivo/contado

    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = None

    def __post_init__(self):
        """Validaciones de dominio."""
        self._validar_tipo_comprobante()
        self._validar_fechas()
        self._validar_totales()

    def _validar_tipo_comprobante(self):
        """Valida tipo de comprobante."""
        tipos_validos = ["01", "03", "07", "08"]
        if self.tipo_comprobante not in tipos_validos:
            raise ValueError(f"Tipo de comprobante inválido. Use: {tipos_validos}")

    def _validar_fechas(self):
        """Valida coherencia de fechas."""
        if self.fecha_recepcion and self.fecha_recepcion < self.fecha_emision:
            raise ValueError("Fecha de recepción no puede ser anterior a emisión")

        if self.fecha_vencimiento and self.fecha_vencimiento < self.fecha_emision:
            raise ValueError("Fecha de vencimiento no puede ser anterior a emisión")

    def _validar_totales(self):
        """Valida totales."""
        if self.importe_total < 0:
            raise ValueError("Total no puede ser negativo")

    def calcular_totales(self):
        """Recalcula totales de la compra."""
        self.subtotal_gravado = Decimal("0")
        self.subtotal_exonerado = Decimal("0")
        self.subtotal_inafecto = Decimal("0")
        self.igv = Decimal("0")
        self.isc = Decimal("0")

        for item in self.detalles:
            if item.codigo_afectacion_igv == "10":  # Gravado
                self.subtotal_gravado += item.subtotal
                self.igv += item.igv
            elif item.codigo_afectacion_igv.startswith("20"):  # Exonerado
                self.subtotal_exonerado += item.subtotal
            elif item.codigo_afectacion_igv.startswith("30"):  # Inafecto
                self.subtotal_inafecto += item.subtotal

            self.isc += item.isc

        # Verificar total calculado
        total_calculado = (
            self.subtotal_gravado
            + self.subtotal_exonerado
            + self.subtotal_inafecto
            + self.igv
            + self.isc
            + self.icbper
            + self.otros_cargos
            - self.descuento
        )

        if total_calculado != self.importe_total:
            # En producción, podría ser un warning o ajustar
            pass

    def agregar_item(self, item: DetalleCompraItem):
        """Agrega un ítem a la compra."""
        self.detalles.append(item)
        self.calcular_totales()

    def esta_pagada(self) -> bool:
        """Verifica si la compra está totalmente pagada."""
        return self.estado_pago == "PAGADO"

    def esta_vencida(self) -> bool:
        """Verifica si la compra está vencida."""
        if not self.fecha_vencimiento:
            return False
        return date.today() > self.fecha_vencimiento and not self.esta_pagada()

    def dias_para_vencer(self) -> Optional[int]:
        """Calcula días para vencimiento."""
        if not self.fecha_vencimiento:
            return None
        return (self.fecha_vencimiento - date.today()).days

    def puede_anular(self) -> bool:
        """Verifica si se puede anular."""
        return not self.anulado and self.estado in ["REGISTRADO", "EN_PROCESO"]

    def anular(self):
        """Anula la compra."""
        if not self.puede_anular():
            raise ValueError("No se puede anular esta compra")

        self.anulado = True
        self.fecha_anulacion = datetime.now()
        self.estado = "ANULADO"

    def numero_completo(self) -> str:
        """Retorna serie-número formateado."""
        return f"{self.serie}-{self.numero}"
