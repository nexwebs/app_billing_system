"""
Schemas Pydantic para Entidades Contables
Basado en el schema reengineerizado con PCGR/NIIF
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict


# =============================================================================
# SCHEMAS BASE
# =============================================================================


class ContableBase(BaseModel):
    """Schema base para entidades contables"""

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# PLAN DE CUENTAS
# =============================================================================


class PlanCuentaBase(ContableBase):
    """Schema base para Plan de Cuentas"""

    codigo: str = Field(
        ..., min_length=1, max_length=20, description="Código de cuenta contable"
    )
    codigo_padre: Optional[str] = Field(
        None, max_length=20, description="Código cuenta padre"
    )
    nivel: int = Field(default=1, ge=1, le=9, description="Nivel en la jerarquía")
    nombre: str = Field(
        ..., min_length=1, max_length=300, description="Nombre de la cuenta"
    )
    descripcion: Optional[str] = Field(None, description="Descripción detallada")
    tipo_cuenta: str = Field(
        ..., description="ACTIVO, PASIVO, PATRIMONIO, INGRESO, GASTO, COSTO"
    )
    naturaleza: str = Field(..., pattern="^[DA]$", description="D=Deudor, A=Acreedor")
    grupo: Optional[str] = Field(
        None, max_length=50, description="CORRIENTE, NO_CORRIENTE"
    )
    rubro: Optional[str] = Field(
        None, max_length=50, description="EFECTIVO, CLIENTES, etc"
    )
    es_transaccional: bool = Field(
        default=False, description="Permite movimientos (último nivel)"
    )
    es_banco: bool = Field(default=False)
    es_efectivo: bool = Field(default=False)
    es_cliente: bool = Field(default=False)
    es_proveedor: bool = Field(default=False)
    es_impuesto: bool = Field(default=False)
    es_patrimonio: bool = Field(default=False)
    requiere_auxiliar: Optional[str] = Field(
        None, max_length=20, description="CLIENTE, PROVEEDOR, BANCO, etc"
    )
    moneda: str = Field(default="PEN", max_length=3)
    acepta_moneda_extranjera: bool = Field(default=False)
    cuenta_contrapartida: Optional[str] = Field(None, max_length=20)
    cuenta_correccion: Optional[str] = Field(None, max_length=20)
    activo: bool = Field(default=True)


class PlanCuentaCreate(PlanCuentaBase):
    """Schema para crear cuenta contable"""

    empresa_id: UUID


class PlanCuentaUpdate(BaseModel):
    """Schema para actualizar cuenta contable"""

    codigo_padre: Optional[str] = None
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    grupo: Optional[str] = None
    rubro: Optional[str] = None
    es_transaccional: Optional[bool] = None
    es_banco: Optional[bool] = None
    es_efectivo: Optional[bool] = None
    es_cliente: Optional[bool] = None
    es_proveedor: Optional[bool] = None
    es_impuesto: Optional[bool] = None
    es_patrimonio: Optional[bool] = None
    requiere_auxiliar: Optional[str] = None
    acepta_moneda_extranjera: Optional[bool] = None
    cuenta_contrapartida: Optional[str] = None
    cuenta_correccion: Optional[str] = None
    activo: Optional[bool] = None


class PlanCuentaResponse(PlanCuentaBase):
    """Schema de respuesta para Plan de Cuentas"""

    id: int
    empresa_id: UUID
    created_at: datetime
    updated_at: datetime


class PlanCuentaTreeItem(PlanCuentaResponse):
    """Schema para árbol jerárquico de cuentas"""

    hijos: List["PlanCuentaTreeItem"] = []
    saldo_debe: Optional[Decimal] = None
    saldo_haber: Optional[Decimal] = None


# =============================================================================
# CUENTAS POR DEFECTO
# =============================================================================


class CuentaDefectoBase(ContableBase):
    """Cuentas por defecto para automatización"""

    # Ventas
    ventas_gravadas: Optional[str] = Field(None, max_length=20)
    ventas_exoneradas: Optional[str] = Field(None, max_length=20)
    ventas_inafectas: Optional[str] = Field(None, max_length=20)
    ventas_exportacion: Optional[str] = Field(None, max_length=20)

    # Impuestos
    igv_ventas: Optional[str] = Field(None, max_length=20)
    igv_compras: Optional[str] = Field(None, max_length=20)
    isc: Optional[str] = Field(None, max_length=20)
    icbper: Optional[str] = Field(None, max_length=20)
    detracciones: Optional[str] = Field(None, max_length=20)
    percepciones: Optional[str] = Field(None, max_length=20)
    retenciones: Optional[str] = Field(None, max_length=20)

    # Cuentas por cobrar/pagar
    clientes: Optional[str] = Field(None, max_length=20)
    clientes_documentos: Optional[str] = Field(None, max_length=20)
    proveedores: Optional[str] = Field(None, max_length=20)
    proveedores_documentos: Optional[str] = Field(None, max_length=20)

    # Efectivo
    caja_general: Optional[str] = Field(None, max_length=20)
    caja_chica: Optional[str] = Field(None, max_length=20)
    bancos: Optional[str] = Field(None, max_length=20)

    # Inventarios
    inventarios: Optional[str] = Field(None, max_length=20)
    costo_ventas: Optional[str] = Field(None, max_length=20)
    variacion_inventarios: Optional[str] = Field(None, max_length=20)

    # Gastos
    gastos_administrativos: Optional[str] = Field(None, max_length=20)
    gastos_ventas: Optional[str] = Field(None, max_length=20)
    gastos_financieros: Optional[str] = Field(None, max_length=20)

    # Otros
    descuentos_otorgados: Optional[str] = Field(None, max_length=20)
    descuentos_obtenidos: Optional[str] = Field(None, max_length=20)
    diferencia_cambio: Optional[str] = Field(None, max_length=20)
    redondeo: Optional[str] = Field(None, max_length=20)


class CuentaDefectoCreate(CuentaDefectoBase):
    empresa_id: UUID


class CuentaDefectoUpdate(BaseModel):
    """Schema para actualizar cuentas por defecto"""

    ventas_gravadas: Optional[str] = None
    ventas_exoneradas: Optional[str] = None
    ventas_inafectas: Optional[str] = None
    ventas_exportacion: Optional[str] = None
    igv_ventas: Optional[str] = None
    igv_compras: Optional[str] = None
    clientes: Optional[str] = None
    proveedores: Optional[str] = None
    caja_general: Optional[str] = None
    bancos: Optional[str] = None
    # ... otros campos según necesidad


class CuentaDefectoResponse(CuentaDefectoBase):
    id: int
    empresa_id: UUID


# =============================================================================
# EJERCICIOS FISCALES
# =============================================================================


class EjercicioFiscalBase(ContableBase):
    anio: int = Field(..., ge=2000, le=2100)
    fecha_inicio: date
    fecha_fin: date
    estado: str = Field(default="ABIERTO", description="ABIERTO, CERRADO, EN_CIERRE")
    resultado_ejercicio: Optional[Decimal] = Field(
        None, max_digits=15, decimal_places=2
    )
    utilidad_perdida: Optional[str] = Field(None, max_length=20)


class EjercicioFiscalCreate(EjercicioFiscalBase):
    empresa_id: UUID


class EjercicioFiscalUpdate(BaseModel):
    estado: Optional[str] = None
    resultado_ejercicio: Optional[Decimal] = None
    utilidad_perdida: Optional[str] = None


class EjercicioFiscalResponse(EjercicioFiscalBase):
    id: int
    empresa_id: UUID
    created_at: datetime


# =============================================================================
# PERÍODOS CONTABLES
# =============================================================================


class PeriodoContableBase(ContableBase):
    anio: int = Field(..., ge=2000, le=2100)
    mes: int = Field(..., ge=1, le=12)
    fecha_inicio: date
    fecha_fin: date
    estado: str = Field(default="ABIERTO")
    cerrado_por: Optional[int] = None
    fecha_cierre: Optional[datetime] = None
    permitir_movimientos: bool = Field(default=True)
    permitir_asientos_ajuste: bool = Field(default=False)
    total_debe: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)
    total_haber: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)


class PeriodoContableCreate(PeriodoContableBase):
    ejercicio_id: int
    empresa_id: UUID


class PeriodoContableUpdate(BaseModel):
    estado: Optional[str] = None
    cerrado_por: Optional[int] = None
    fecha_cierre: Optional[datetime] = None
    permitir_movimientos: Optional[bool] = None
    permitir_asientos_ajuste: Optional[bool] = None


class PeriodoContableResponse(PeriodoContableBase):
    id: int
    ejercicio_id: int
    empresa_id: UUID


class PeriodoContableWithEjercicio(PeriodoContableResponse):
    ejercicio: Optional[EjercicioFiscalResponse] = None


# =============================================================================
# ASIENTOS CONTABLES
# =============================================================================


class AsientoLineaBase(ContableBase):
    """Línea/movimiento de asiento contable"""

    linea: int = Field(..., ge=1)
    cuenta_contable_id: int
    cuenta_codigo: str = Field(..., max_length=20)
    cuenta_nombre: Optional[str] = Field(None, max_length=300)

    # Auxiliares
    auxiliar_tipo: Optional[str] = Field(None, max_length=20)
    auxiliar_id: Optional[int] = None
    auxiliar_nombre: Optional[str] = None

    # Centro de costo
    centro_costo: Optional[str] = Field(None, max_length=20)

    # Montos
    debe: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)
    haber: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)

    # Moneda extranjera
    moneda: str = Field(default="PEN", max_length=3)
    monto_moneda_extranjera: Optional[Decimal] = Field(
        None, max_digits=15, decimal_places=2
    )
    tipo_cambio: Optional[Decimal] = Field(None, max_digits=10, decimal_places=6)

    # Descripción
    glosa: Optional[str] = Field(None, max_length=500)

    # Referencias documento
    documento_tipo: Optional[str] = Field(None, max_length=20)
    documento_serie: Optional[str] = Field(None, max_length=20)
    documento_numero: Optional[str] = Field(None, max_length=20)


class AsientoLineaCreate(AsientoLineaBase):
    pass


class AsientoLineaResponse(AsientoLineaBase):
    id: int
    asiento_id: int


class AsientoContableBase(ContableBase):
    """Asiento contable (Libro Diario)"""

    numero_asiento: str = Field(..., max_length=20)
    tipo_asiento: str = Field(..., description="APERTURA, OPERATIVO, AJUSTE, CIERRE")
    fecha_contable: date
    fecha_emision: datetime = Field(default_factory=datetime.now)
    glosa: str = Field(..., max_length=500)
    glosa_detallada: Optional[str] = None

    # Origen
    origen: Optional[str] = Field(
        None, max_length=50, description="VENTA, COMPRA, PAGO, MANUAL"
    )
    documento_origen_type: Optional[str] = Field(None, max_length=50)
    documento_origen_id: Optional[int] = None

    # Ubicación
    sucursal_id: Optional[int] = None
    centro_costo: Optional[str] = Field(None, max_length=20)

    # Totales
    total_debe: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)
    total_haber: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)
    diferencia: Optional[Decimal] = None

    # Estado
    estado: str = Field(
        default="BORRADOR", description="BORRADOR, PENDIENTE, APROBADO, ANULADO"
    )
    es_automatico: bool = Field(default=False)
    es_ajuste: bool = Field(default=False)

    # SUNAT
    codigo_libro: Optional[str] = Field(None, max_length=10)
    codigo_plan_contable: str = Field(default="01", max_length=2)

    # Auditoría
    approved_by: Optional[int] = None
    fecha_aprobacion: Optional[datetime] = None
    anulado: bool = Field(default=False)
    anulado_por: Optional[int] = None
    fecha_anulacion: Optional[datetime] = None
    motivo_anulacion: Optional[str] = None


class AsientoContableCreate(AsientoContableBase):
    empresa_id: UUID
    periodo_id: int
    created_by: int
    lineas: List[AsientoLineaCreate]


class AsientoContableUpdate(BaseModel):
    glosa: Optional[str] = None
    glosa_detallada: Optional[str] = None
    estado: Optional[str] = None


class AsientoContableResponse(AsientoContableBase):
    id: int
    empresa_id: UUID
    periodo_id: int
    created_by: int
    created_at: datetime
    updated_at: datetime


class AsientoContableWithLineas(AsientoContableResponse):
    lineas: List[AsientoLineaResponse] = []
    periodo: Optional[PeriodoContableResponse] = None
    creador: Optional[dict] = None  # Datos del usuario creador
    aprobador: Optional[dict] = None  # Datos del usuario aprobador


# =============================================================================
# AUDITORÍA
# =============================================================================


class AuditoriaCambioBase(ContableBase):
    tabla: str = Field(..., max_length=100)
    registro_id: str = Field(..., max_length=100)
    operacion: str = Field(..., pattern="^(INSERT|UPDATE|DELETE)$")
    datos_anteriores: Optional[dict] = None
    datos_nuevos: Optional[dict] = None
    ip_address: Optional[str] = Field(None, max_length=45)
    user_agent: Optional[str] = Field(None, max_length=500)


class AuditoriaCambioCreate(AuditoriaCambioBase):
    usuario_id: int
    empresa_id: UUID


class AuditoriaCambioResponse(AuditoriaCambioBase):
    id: int
    usuario_id: int
    empresa_id: UUID
    fecha_hora: datetime


class AuditoriaCambioWithUsuario(AuditoriaCambioResponse):
    usuario_nombre: Optional[str] = None
    usuario_username: Optional[str] = None


# =============================================================================
# REGISTROS PLE
# =============================================================================


class RegistroPLEBase(ContableBase):
    ejercicio_id: int
    periodo_mes: int = Field(..., ge=1, le=12)
    codigo_libro: str = Field(..., max_length=10)
    nombre_libro: str = Field(..., max_length=200)
    nombre_archivo: str = Field(..., max_length=100)
    contenido: str = Field(...)
    hash_md5: str = Field(..., max_length=32)
    estado: str = Field(default="GENERADO")


class RegistroPLECreate(RegistroPLEBase):
    empresa_id: UUID
    generado_por: int


class RegistroPLEResponse(RegistroPLEBase):
    id: int
    empresa_id: UUID
    generado_por: int
    fecha_generacion: datetime


# =============================================================================
# RESPUESTAS DE LISTADO (PAGINADAS)
# =============================================================================


class PaginatedResponse(BaseModel):
    """Respuesta paginada estándar"""

    items: List[dict]
    total: int
    page: int
    page_size: int
    pages: int


class PlanCuentaListResponse(PaginatedResponse):
    items: List[PlanCuentaResponse]


class AsientoContableListResponse(PaginatedResponse):
    items: List[AsientoContableResponse]


class PeriodoContableListResponse(PaginatedResponse):
    items: List[PeriodoContableResponse]


# =============================================================================
# REQUESTS ESPECIALES
# =============================================================================


class AsientoAprobarRequest(BaseModel):
    """Request para aprobar asiento contable"""

    aprobado_por: int


class AsientoAnularRequest(BaseModel):
    """Request para anular asiento contable"""

    anulado_por: int
    motivo: str = Field(..., min_length=5)


class CierrePeriodoRequest(BaseModel):
    """Request para cerrar período contable"""

    cerrado_por: int
    observaciones: Optional[str] = None


class GenerarAsientoAutomaticoRequest(BaseModel):
    """Request para generar asiento automático desde documento"""

    origen: str = Field(..., description="VENTA, COMPRA, PAGO, COBRO")
    documento_id: int
    fecha_contable: Optional[date] = None
    glosa: Optional[str] = None


class ReporteMayorRequest(BaseModel):
    """Request para reporte de mayor"""

    cuenta_desde: str
    cuenta_hasta: str
    fecha_desde: date
    fecha_hasta: date
    incluir_cuentas_sin_saldo: bool = False


class ReporteBalanceRequest(BaseModel):
    """Request para reporte de balance"""

    fecha_corte: date
    nivel: int = Field(default=5, ge=1, le=9)
    incluir_cuentas_sin_saldo: bool = False
