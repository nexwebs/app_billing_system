"""
Entidad de Dominio: Venta
Basado en tabla 'ventas' de query-user.sql
"""

from dataclasses import dataclass, field
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID


@dataclass
class DetalleVentaItem:
    """Item individual de una venta (línea del comprobante)."""

    producto_id: int
    cantidad: Decimal
    precio_unitario: Decimal
    valor_unitario: Decimal
    codigo_afectacion_igv: str = "10"
    porcentaje_igv: Decimal = field(default_factory=lambda: Decimal("18.00"))
    descuento_item: Decimal = field(default_factory=lambda: Decimal("0"))
    descuento_porcentaje: Decimal = field(default_factory=lambda: Decimal("0"))
    es_gratuito: bool = False
    lote_id: Optional[int] = None
    descripcion: Optional[str] = None

    # Calculados
    subtotal: Decimal = field(default_factory=lambda: Decimal("0"))
    igv: Decimal = field(default_factory=lambda: Decimal("0"))
    total: Decimal = field(default_factory=lambda: Decimal("0"))

    def __post_init__(self):
        self._calcular_totales()

    def _calcular_totales(self):
        """Calcula subtotal, IGV y total del ítem."""
        cantidad = self.cantidad
        valor_unitario = self.valor_unitario

        # Subtotal (valor sin IGV)
        subtotal_sin_descuento = cantidad * valor_unitario

        # Aplicar descuento
        if self.descuento_porcentaje > 0:
            self.descuento_item = subtotal_sin_descuento * (
                self.descuento_porcentaje / 100
            )

        self.subtotal = subtotal_sin_descuento - self.descuento_item

        # Calcular IGV según afectación
        if self.codigo_afectacion_igv == "10":  # Gravado
            self.igv = self.subtotal * (self.porcentaje_igv / 100)
        else:
            self.igv = Decimal("0")

        self.total = self.subtotal + self.igv


@dataclass
class Venta:
    """
    Entidad de dominio Venta (Comprobante de Venta).

    Campos principales del SQL:
    - id SERIAL PRIMARY KEY
    - empresa_id UUID REFERENCES empresas(id)
    - sucursal_id INT REFERENCES sucursales(id)
    - tipo_comprobante VARCHAR(2) NOT NULL (01=Factura, 03=Boleta, etc.)
    - serie VARCHAR(4) NOT NULL
    - numero VARCHAR(8) NOT NULL
    - cliente_id INT REFERENCES clientes(id)
    - importe_total NUMERIC(12,2) NOT NULL
    - estado VARCHAR(20) DEFAULT 'REGISTRADO'
    - anulado BOOLEAN DEFAULT FALSE
    """

    # ============================================
    # CAMPOS OBLIGATORIOS (sin valores por defecto)
    # ============================================
    empresa_id: UUID
    sucursal_id: int
    tipo_comprobante: str  # 01=Factura, 03=Boleta, 07=Nota Crédito, 08=Nota Débito
    serie: str
    numero: str
    cliente_id: int

    # Datos del cliente (snapshot) - obligatorios
    tipo_documento_cliente: str
    numero_documento_cliente: str
    nombre_cliente: str

    # Importe total - obligatorio pero se calcula
    importe_total: Decimal

    # ============================================
    # CAMPOS OPCIONALES (con valores por defecto)
    # ============================================

    # Datos del cliente opcionales
    direccion_cliente: Optional[str] = None
    email_cliente: Optional[str] = None
    telefono_cliente: Optional[str] = None

    # Identificadores
    id: Optional[int] = None
    numero_correlativo_interno: Optional[int] = None
    usuario_id: Optional[int] = None  # Usuario que crea la venta

    # Fechas
    fecha_emision: datetime = field(default_factory=datetime.now)
    hora_emision: time = field(default_factory=lambda: datetime.now().time())
    fecha_vencimiento: Optional[date] = None

    # Moneda
    moneda: str = "PEN"  # PEN=Soles, USD=Dólares
    tipo_cambio: Decimal = field(default_factory=lambda: Decimal("1.0000"))

    # Tipo de pago
    forma_pago: str = "01"  # 01=Contado, 02=Crédito
    tipo_pago: str = "CONTADO"

    # Totales por tipo de operación
    subtotal_gravado: Decimal = field(default_factory=lambda: Decimal("0"))
    igv_gravado: Decimal = field(default_factory=lambda: Decimal("0"))
    subtotal_exonerado: Decimal = field(default_factory=lambda: Decimal("0"))
    subtotal_inafecto: Decimal = field(default_factory=lambda: Decimal("0"))
    subtotal_gratuito: Decimal = field(default_factory=lambda: Decimal("0"))
    isc: Decimal = field(default_factory=lambda: Decimal("0"))
    icbper: Decimal = field(default_factory=lambda: Decimal("0"))
    descuento_global: Decimal = field(default_factory=lambda: Decimal("0"))
    descuento_porcentaje: Decimal = field(default_factory=lambda: Decimal("0"))
    total_otros_cargos: Decimal = field(default_factory=lambda: Decimal("0"))
    redondeo: Decimal = field(default_factory=lambda: Decimal("0"))
    total_letras: Optional[str] = None

    # Operación
    tipo_operacion: str = "0101"  # 0101=Venta interna

    # Referencias
    placa_vehiculo: Optional[str] = None
    orden_compra: Optional[str] = None
    guia_remision: Optional[str] = None
    condiciones_pago: Optional[str] = None

    # Crédito y pagos
    dias_credito: int = 0
    fecha_vencimiento_pago: Optional[date] = None
    estado_pago: str = "PAGADO"  # PAGADO, PENDIENTE, PARCIAL, VENCIDO
    monto_pagado: Decimal = field(default_factory=lambda: Decimal("0"))
    monto_pendiente: Decimal = field(default_factory=lambda: Decimal("0"))

    # Detracción/Percepción
    detraccion_aplicable: bool = False
    codigo_detraccion: Optional[str] = None
    monto_detraccion: Optional[Decimal] = None
    porcentaje_detraccion: Optional[Decimal] = None
    percepcion_aplicable: bool = False
    monto_percepcion: Optional[Decimal] = None

    # Almacén y vendedor
    almacen_id: Optional[int] = None
    vendedor_id: Optional[int] = None
    cajero_id: Optional[int] = None
    usuario_id: Optional[int] = None
    caja_id: Optional[int] = None

    # Items de la venta
    detalles: List[DetalleVentaItem] = field(default_factory=list)

    # Estado SUNAT
    estado: str = "REGISTRADO"  # REGISTRADO, ENVIADO, ACEPTADO, RECHAZADO
    estado_sunat: Optional[str] = None
    codigo_respuesta_sunat: Optional[str] = None
    mensaje_respuesta_sunat: Optional[str] = None
    ticket_sunat: Optional[str] = None

    # XML y Firma Digital
    xml_generado: Optional[str] = None
    xml_firmado: Optional[str] = None
    cdr_xml: Optional[str] = None
    hash_cpe: Optional[str] = None
    hash_cdr: Optional[str] = None
    codigo_qr: Optional[str] = None
    pdf_url: Optional[str] = None

    # Anulación
    anulado: bool = False
    motivo_anulacion: Optional[str] = None
    fecha_anulacion: Optional[datetime] = None
    usuario_anulacion_id: Optional[int] = None

    # Observaciones
    observaciones: Optional[str] = None
    notas_internas: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = None

    def _procesar_condiciones_pago(self):
        """Procesa condiciones_pago para extraer días de crédito."""
        if self.condiciones_pago:
            import re

            # Buscar patrones como "30 días", "60 dias", "15 d"
            match = re.search(
                r"(\d+)\s*(d[ií]a|d)", self.condiciones_pago, re.IGNORECASE
            )
            if match:
                self.dias_credito = int(match.group(1))

        # Si forma_pago es crédito (02) pero no hay días, usar valor por defecto
        if self.forma_pago == "02" and self.dias_credito == 0:
            self.dias_credito = 30  # Valor por defecto

        # Si hay días de crédito, calcular fecha de vencimiento
        if self.dias_credito > 0:
            from datetime import timedelta

            if isinstance(self.fecha_emision, datetime):
                self.fecha_vencimiento_pago = self.fecha_emision.date() + timedelta(
                    days=self.dias_credito
                )
            else:
                self.fecha_vencimiento_pago = self.fecha_emision + timedelta(
                    days=self.dias_credito
                )

    def _calcular_estado_pago(self):
        """Determina estado de pago basado en tipo de pago y montos."""
        if self.tipo_pago.upper() == "CONTADO" or self.forma_pago == "01":
            self.estado_pago = "PAGADO"
            self.monto_pagado = self.importe_total
            self.monto_pendiente = Decimal("0")
        else:
            # Crédito: inicialmente pendiente
            self.estado_pago = "PENDIENTE"
            self.monto_pagado = Decimal("0")
            self.monto_pendiente = self.importe_total

        # Si ya hay montos pagados, ajustar estado
        if self.monto_pagado > 0:
            if self.monto_pagado >= self.importe_total:
                self.estado_pago = "PAGADO"
                self.monto_pendiente = Decimal("0")
            elif self.monto_pagado < self.importe_total:
                self.estado_pago = "PARCIAL"
                self.monto_pendiente = self.importe_total - self.monto_pagado

        # Verificar si está vencido
        if self.fecha_vencimiento_pago and self.estado_pago in ["PENDIENTE", "PARCIAL"]:
            from datetime import date

            if self.fecha_vencimiento_pago < date.today():
                self.estado_pago = "VENCIDO"

    def __post_init__(self):
        """Validaciones de dominio."""
        self._validar_tipo_comprobante()
        self._validar_serie_numero()
        self._validar_moneda()
        self._procesar_condiciones_pago()
        self._calcular_estado_pago()

    def _validar_tipo_comprobante(self):
        """Valida tipo de comprobante según SUNAT."""
        tipos_validos = [
            "01",
            "03",
            "07",
            "08",
            "09",
            "20",
            "31",
            "40",
            "71",
            "72",
            "80",
        ]
        # 01=Factura, 03=Boleta, 07=Nota Crédito, 08=Nota Débito, etc.
        if self.tipo_comprobante not in tipos_validos:
            raise ValueError(f"Tipo de comprobante inválido. Use: {tipos_validos}")

    def _validar_serie_numero(self):
        """Valida formato de serie y número."""
        if not self.serie or len(self.serie) < 3:
            raise ValueError("La serie debe tener al menos 3 caracteres")
        if not self.numero or len(self.numero) < 1:
            raise ValueError("El número es obligatorio")

    def _validar_moneda(self):
        """Valida código de moneda."""
        monedas_validas = ["PEN", "USD", "EUR"]
        if self.moneda not in monedas_validas:
            raise ValueError(f"Moneda inválida. Use: {monedas_validas}")

    def calcular_totales(self):
        """
        Calcula todos los totales de la venta basándose en los detalles.
        Este método debe llamarse después de agregar todos los items.
        """
        # Reiniciar totales
        self.subtotal_gravado = Decimal("0")
        self.igv_gravado = Decimal("0")
        self.subtotal_exonerado = Decimal("0")
        self.subtotal_inafecto = Decimal("0")
        self.subtotal_gratuito = Decimal("0")
        self.isc = Decimal("0")
        self.icbper = Decimal("0")

        # Sumar por tipo de afectación
        for detalle in self.detalles:
            if detalle.es_gratuito:
                self.subtotal_gratuito += detalle.subtotal
            elif detalle.codigo_afectacion_igv == "10":  # Gravado
                self.subtotal_gravado += detalle.subtotal
                self.igv_gravado += detalle.igv
            elif detalle.codigo_afectacion_igv.startswith("2"):  # Exonerado
                self.subtotal_exonerado += detalle.subtotal
            elif detalle.codigo_afectacion_igv.startswith("3"):  # Inafecto
                self.subtotal_inafecto += detalle.subtotal

        # Calcular total
        base_imponible = (
            self.subtotal_gravado + self.subtotal_exonerado + self.subtotal_inafecto
        )

        # Aplicar descuento global si existe
        if self.descuento_porcentaje > 0:
            self.descuento_global = base_imponible * (self.descuento_porcentaje / 100)

        self.importe_total = (
            base_imponible
            + self.igv_gravado
            + self.isc
            + self.icbper
            - self.descuento_global
            + self.total_otros_cargos
            + self.redondeo
        )

    def agregar_detalle(self, detalle: DetalleVentaItem):
        """Agrega un item a la venta y recalcula totales."""
        self.detalles.append(detalle)
        self.calcular_totales()

    def generar_total_letras(self):
        """Genera el total en letras (para el comprobante)."""
        # TODO: Implementar conversión a letras
        pass

    def puede_anularse(self) -> bool:
        """Verifica si la venta puede anularse."""
        if self.anulado:
            return False
        if self.estado_sunat in ["ACEPTADO", "ANULADO"]:
            return True
        return True

    def anular(self, motivo: str, usuario_id: int):
        """Marca la venta como anulada."""
        if not self.puede_anularse():
            raise ValueError("La venta no puede anularse en su estado actual")

        self.anulado = True
        self.motivo_anulacion = motivo
        self.fecha_anulacion = datetime.now()
        self.usuario_anulacion_id = usuario_id
        self.estado = "ANULADO"

    def esta_firmado(self) -> bool:
        """Verifica si el comprobante está firmado digitalmente."""
        return self.xml_firmado is not None and len(self.xml_firmado) > 0

    def puede_enviarse_sunat(self) -> bool:
        """Verifica si puede enviarse a SUNAT."""
        return self.esta_firmado() and self.estado in ["REGISTRADO", "GENERADO"]

    def marcar_como_enviado(self, respuesta_sunat: dict):
        """Marca el comprobante como enviado a SUNAT."""
        self.estado = "ENVIADO"
        self.estado_sunat = respuesta_sunat.get("estado", "PENDIENTE")
        self.codigo_respuesta_sunat = respuesta_sunat.get("codigo")
        self.mensaje_respuesta_sunat = respuesta_sunat.get("mensaje")
        self.fecha_envio_sunat = datetime.now()
        self.ticket_sunat = respuesta_sunat.get("ticket")
