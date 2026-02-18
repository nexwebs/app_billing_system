"""
Entidad de Dominio: Producto
Basado en tabla 'productos' de query-user.sql
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional


@dataclass
class Producto:
    """
    Entidad de dominio Producto.

    Campos del SQL:
    - id SERIAL PRIMARY KEY
    - empresa_id UUID REFERENCES empresas(id)
    - codigo VARCHAR(50) NOT NULL
    - descripcion VARCHAR(500) NOT NULL
    - precio_venta NUMERIC(12,6) NOT NULL
    - stock_actual NUMERIC(12,4) DEFAULT 0
    - activo BOOLEAN DEFAULT TRUE
    """

    # Campos obligatorios
    codigo: str
    descripcion: str
    precio_venta: Decimal
    empresa_id: Any  # UUID

    # Campos opcionales
    id: Optional[int] = None
    codigo_barras: Optional[str] = None
    codigo_sunat: Optional[str] = None
    descripcion_corta: Optional[str] = None

    # Categorización
    categoria_id: Optional[int] = None
    marca_id: Optional[int] = None
    tipo_producto: str = "BIEN"  # BIEN o SERVICIO
    es_servicio: bool = False

    # Precios
    precio_compra: Decimal = field(default_factory=lambda: Decimal("0"))
    precio_venta_minimo: Optional[Decimal] = None
    precio_venta_mayorista: Optional[Decimal] = None
    precio_venta_especial: Optional[Decimal] = None
    margen_ganancia: Optional[Decimal] = None
    incluye_igv: bool = True

    # Stock
    stock_actual: Decimal = field(default_factory=lambda: Decimal("0"))
    stock_minimo: Decimal = field(default_factory=lambda: Decimal("0"))
    stock_maximo: Decimal = field(default_factory=lambda: Decimal("0"))
    stock_disponible: Decimal = field(default_factory=lambda: Decimal("0"))
    stock_reservado: Decimal = field(default_factory=lambda: Decimal("0"))

    # Costos
    costo_promedio: Decimal = field(default_factory=lambda: Decimal("0"))
    costo_ultima_compra: Decimal = field(default_factory=lambda: Decimal("0"))

    # Impuestos
    codigo_afectacion_igv: str = "10"  # 10=Gravado
    afecto_isc: bool = False
    tasa_isc: Decimal = field(default_factory=lambda: Decimal("0"))
    sistema_isc: Optional[str] = None
    afecto_icbper: bool = False

    # Unidad
    unidad_medida: str = "NIU"  # Unidad
    peso_kg: Optional[Decimal] = None
    volumen_m3: Optional[Decimal] = None

    # Control
    control_lotes: bool = False
    control_series: bool = False
    producto_vencible: bool = False
    dias_vencimiento_alerta: int = 30

    # Descuentos
    permite_descuento: bool = True
    descuento_maximo: Decimal = field(default_factory=lambda: Decimal("0"))

    # Atributos
    modelo: Optional[str] = None
    color: Optional[str] = None
    talla: Optional[str] = None
    material: Optional[str] = None

    # Multimedia
    imagen_principal: Optional[str] = None
    imagenes: List[str] = field(default_factory=list)
    especificaciones: Dict[str, Any] = field(default_factory=dict)

    # Estado
    favorito: bool = False
    es_servicio: bool = False
    activo: bool = True

    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = None

    def __post_init__(self):
        """Validaciones de dominio."""
        self._validar_codigo()
        self._validar_descripcion()
        self._validar_precios()
        self._validar_stock()
        self._validar_descuento()

    def _validar_codigo(self):
        """Valida el código del producto."""
        if not self.codigo or len(self.codigo.strip()) < 1:
            raise ValueError("Código es obligatorio")
        if len(self.codigo) > 50:
            raise ValueError("Código no puede exceder 50 caracteres")

    def _validar_descripcion(self):
        """Valida la descripción."""
        if not self.descripcion or len(self.descripcion.strip()) < 2:
            raise ValueError("Descripción debe tener al menos 2 caracteres")
        if len(self.descripcion) > 500:
            raise ValueError("Descripción no puede exceder 500 caracteres")

    def _validar_precios(self):
        """Valida precios."""
        if self.precio_venta <= 0:
            raise ValueError("Precio de venta debe ser mayor a 0")
        if self.precio_compra < 0:
            raise ValueError("Precio de compra no puede ser negativo")

        if self.precio_venta_minimo and self.precio_venta_minimo > self.precio_venta:
            raise ValueError("Precio mínimo no puede ser mayor al precio de venta")

    def _validar_stock(self):
        """Valida niveles de stock."""
        if self.stock_actual < 0:
            raise ValueError("Stock actual no puede ser negativo")
        if self.stock_minimo < 0:
            raise ValueError("Stock mínimo no puede ser negativo")
        if self.stock_maximo < 0:
            raise ValueError("Stock máximo no puede ser negativo")
        if self.stock_maximo > 0 and self.stock_maximo < self.stock_minimo:
            raise ValueError("Stock máximo debe ser mayor o igual al mínimo")

    def _validar_descuento(self):
        """Valida descuento máximo."""
        if not (0 <= self.descuento_maximo <= 100):
            raise ValueError("Descuento máximo debe estar entre 0 y 100")

    def stock_bajo(self) -> bool:
        """Verifica si el stock está por debajo del mínimo."""
        if self.stock_minimo <= 0:
            return False
        return self.stock_actual <= self.stock_minimo

    def hay_stock_disponible(self, cantidad: Decimal = Decimal("1")) -> bool:
        """Verifica si hay suficiente stock disponible."""
        return self.stock_disponible >= cantidad

    def calcular_precio_sin_igv(self) -> Decimal:
        """Calcula el precio sin IGV (18%)."""
        if self.incluye_igv:
            return self.precio_venta / Decimal("1.18")
        return self.precio_venta

    def calcular_igv(self) -> Decimal:
        """Calcula el monto de IGV."""
        if self.incluye_igv:
            precio_sin_igv = self.calcular_precio_sin_igv()
            return self.precio_venta - precio_sin_igv
        return self.precio_venta * Decimal("0.18")

    def calcular_margen(self) -> Decimal:
        """Calcula el margen de ganancia."""
        if self.costo_promedio <= 0:
            return Decimal("0")
        return ((self.precio_venta - self.costo_promedio) / self.costo_promedio) * 100

    def reservar_stock(self, cantidad: Decimal):
        """Reserva stock para una venta."""
        if cantidad > self.stock_disponible:
            raise ValueError("Stock insuficiente")
        self.stock_reservado += cantidad
        self.stock_disponible -= cantidad

    def liberar_stock(self, cantidad: Decimal):
        """Libera stock reservado."""
        self.stock_reservado -= cantidad
        self.stock_disponible += cantidad

    def descontar_stock(self, cantidad: Decimal):
        """Descuenta stock de una venta confirmada."""
        self.stock_actual -= cantidad
        self.stock_reservado -= cantidad

    def agregar_stock(self, cantidad: Decimal, costo_unitario: Decimal):
        """Agrega stock y actualiza costo promedio."""
        if self.stock_actual > 0:
            # Fórmula de costo promedio ponderado
            valor_actual = self.stock_actual * self.costo_promedio
            valor_nuevo = cantidad * costo_unitario
            self.costo_promedio = (valor_actual + valor_nuevo) / (
                self.stock_actual + cantidad
            )
        else:
            self.costo_promedio = costo_unitario

        self.stock_actual += cantidad
        self.stock_disponible += cantidad
        self.costo_ultima_compra = costo_unitario
