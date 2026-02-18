"""
SQLAlchemy Models for Billing System - SIMPLIFIED VERSION
Generated from db/schema_reengineered.sql
Compatible with async SQLAlchemy
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    Date,
    DateTime,
    Time,
    Text,
    Numeric,
    ForeignKey,
    Index,
    UniqueConstraint,
    CheckConstraint,
    LargeBinary,
    FetchedValue,
    func,
    text,
    Sequence,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.orm import relationship, declarative_base
import uuid

Base = declarative_base()


# =============================================================================
# 1. CATÁLOGOS Y TABLAS PARAMÉTRICAS
# =============================================================================


class TipoDocumento(Base):
    """Tipos de documento de identidad (SUNAT)"""

    __tablename__ = "tipos_documento"

    codigo = Column(String(2), primary_key=True)
    descripcion = Column(String(100), nullable=False)
    longitud = Column(Integer)
    tipo_persona = Column(String(20))  # 'NATURAL', 'JURIDICA', 'AMBOS'
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class UnidadMedida(Base):
    """Unidades de medida (SUNAT)"""

    __tablename__ = "unidades_medida"

    codigo = Column(String(10), primary_key=True)
    descripcion = Column(String(100), nullable=False)
    simbolo = Column(String(10))
    tipo = Column(String(50))
    codigo_sunat = Column(String(5))


class TipoAfectacionIGV(Base):
    """Tipos de afectación al IGV (SUNAT)"""

    __tablename__ = "tipo_afectacion_igv"

    codigo = Column(String(2), primary_key=True)
    descripcion = Column(String(300), nullable=False)
    tipo = Column(String(20), nullable=False)  # GRAVADO, EXONERADO, INAFECTO
    letra_tributo = Column(String(10))
    codigo_tributo = Column(String(10))
    nombre_tributo = Column(String(100))
    tipo_tributo = Column(String(10))
    gravado = Column(Boolean, nullable=False)
    oneroso = Column(Boolean)
    tasa_igv = Column(Numeric(5, 2), default=Decimal("18.00"))
    cuenta_contable_venta = Column(String(20))
    cuenta_contable_compra = Column(String(20))
    activo = Column(Boolean, default=True)


class SunatTabla(Base):
    """Catálogos SUNAT - Tablas"""

    __tablename__ = "sunat_tablas"

    codigo_tabla = Column(String(5), primary_key=True)
    descripcion = Column(String(200), nullable=False)
    observaciones = Column(Text)

    # Relationships - Solo FK explícita
    catalogos = relationship("SunatCatalogo", back_populates="tabla")


class SunatCatalogo(Base):
    """Catálogos SUNAT - Items"""

    __tablename__ = "sunat_catalogos"

    id = Column(Integer, primary_key=True)
    codigo_tabla = Column(String(5), ForeignKey("sunat_tablas.codigo_tabla"))
    codigo_item = Column(String(10), nullable=False)
    descripcion = Column(String(300), nullable=False)
    descripcion_corta = Column(String(100))
    valor_auxiliar = Column(String(100))
    valor_adicional = Column(String(100))
    orden = Column(Integer)
    estado = Column(Boolean, default=True)

    __table_args__ = (UniqueConstraint("codigo_tabla", "codigo_item"),)

    # Relationships - Solo FK explícita
    tabla = relationship("SunatTabla", back_populates="catalogos")


class Moneda(Base):
    """Monedas"""

    __tablename__ = "monedas"

    codigo = Column(String(3), primary_key=True)
    descripcion = Column(String(100), nullable=False)
    simbolo = Column(String(10))
    decimales = Column(Integer, default=2)
    es_nacional = Column(Boolean, default=False)
    activo = Column(Boolean, default=True)


class MedioPago(Base):
    """Medios de pago con cuentas contables"""

    __tablename__ = "medios_pago"

    id = Column(Integer, primary_key=True)
    codigo = Column(String(3), nullable=False, unique=True)
    descripcion = Column(String(100), nullable=False)
    tipo = Column(String(50))  # EFECTIVO, TARJETA, TRANSFERENCIA, DEPOSITO, etc
    tipo_cuenta = Column(String(50))  # CAJA, BANCO, POR_COBRAR
    cuenta_contable = Column(String(20), nullable=False)
    cuenta_contrapartida = Column(String(20))
    requiere_referencia = Column(Boolean, default=False)
    requiere_banco = Column(Boolean, default=False)
    comision_porcentaje = Column(Numeric(5, 2), default=0)
    comision_fija = Column(Numeric(12, 2), default=0)
    dias_acreditacion = Column(Integer, default=0)
    orden = Column(Integer, default=0)
    activo = Column(Boolean, default=True)


class TasaCambio(Base):
    """Tasas de cambio con historial"""

    __tablename__ = "tasas_cambio"

    id = Column(Integer, primary_key=True)
    fecha = Column(Date, nullable=False)
    moneda_origen = Column(String(3), ForeignKey("monedas.codigo"), nullable=False)
    moneda_destino = Column(String(3), ForeignKey("monedas.codigo"), nullable=False)
    tipo_cambio_compra = Column(Numeric(10, 6), nullable=False)
    tipo_cambio_venta = Column(Numeric(10, 6), nullable=False)
    tipo_cambio_promedio = Column(Numeric(10, 6))
    fuente = Column(String(100))
    observaciones = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("fecha", "moneda_origen", "moneda_destino"),)


# =============================================================================
# 2. ESTRUCTURA ORGANIZATIVA
# =============================================================================


class Empresa(Base):
    """Empresas del sistema"""

    __tablename__ = "empresas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ruc = Column(String(11), nullable=False, unique=True)
    razon_social = Column(String(300), nullable=False)
    nombre_comercial = Column(String(300))
    direccion_fiscal = Column(String(500))
    ubigeo = Column(String(6))
    departamento = Column(String(100))
    provincia = Column(String(100))
    distrito = Column(String(100))
    urbanizacion = Column(String(200))
    telefono = Column(String(20))
    email = Column(String(100))
    web = Column(String(200))
    logo_url = Column(String(500))

    # Configuración SUNAT
    usuario_sol = Column(String(50))
    clave_sol_encrypted = Column(Text)
    certificado_digital = Column(LargeBinary)
    password_certificado_encrypted = Column(Text)
    ruta_certificado = Column(String(500))

    # Información tributaria
    regimen_tributario = Column(String(50), default="GENERAL")
    regimen_sunat = Column(String(50), default="GENERAL")  # Régimen SUNAT
    tipo_contribuyente = Column(String(50))
    estado_contribuyente = Column(String(50))
    condicion_contribuyente = Column(String(50))
    sistema_emision = Column(String(20), default="ONLINE")

    # Flags especiales
    agente_retencion = Column(Boolean, default=False)
    agente_percepcion = Column(Boolean, default=False)
    agente_detraccion = Column(Boolean, default=False)
    buen_contribuyente = Column(Boolean, default=False)

    # Datos del representante legal
    representante_legal = Column(String(300))
    tipo_doc_representante = Column(String(2))
    numero_doc_representante = Column(String(15))

    # Configuración contable
    moneda_funcional = Column(String(3), default="PEN")
    periodo_inicio = Column(Date)
    fecha_inicio_actividades = Column(Date)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class Sucursal(Base):
    """Sucursales / Establecimientos"""

    __tablename__ = "sucursales"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    codigo = Column(String(20), nullable=False)
    nombre = Column(String(200), nullable=False)
    direccion = Column(String(500))
    ubigeo = Column(String(6))
    departamento = Column(String(100))
    provincia = Column(String(100))
    distrito = Column(String(100))
    telefono = Column(String(20))
    email = Column(String(100))
    responsable_id = Column(Integer)  # INTEGER sin REFERENCES en SQL
    es_principal = Column(Boolean, default=False)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("empresa_id", "codigo"),)


class Almacen(Base):
    """Almacenes"""

    __tablename__ = "almacenes"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    sucursal_id = Column(Integer, ForeignKey("sucursales.id"))
    codigo = Column(String(20), nullable=False)
    nombre = Column(String(200), nullable=False)
    direccion = Column(String(500))
    ubigeo = Column(String(6))
    responsable_id = Column(Integer)  # INTEGER sin REFERENCES en SQL
    tipo = Column(String(50))  # PRINCIPAL, SECUNDARIO, TRANSITO, CONSIGNACION
    capacidad_m3 = Column(Numeric(12, 2))
    es_principal = Column(Boolean, default=False)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("empresa_id", "codigo"),)


# =============================================================================
# 3. PLAN DE CUENTAS CONTABLES (PCGR/NIIF)
# =============================================================================


class PlanCuenta(Base):
    """Plan de cuentas jerárquico conforme NIIF/PCGR"""

    __tablename__ = "plan_cuentas"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    codigo = Column(String(20), nullable=False)
    codigo_padre = Column(String(20))
    nivel = Column(Integer, nullable=False, default=1)
    nombre = Column(String(300), nullable=False)
    descripcion = Column(Text)

    # Clasificación NIIF/PCGR
    tipo_cuenta = Column(
        String(20), nullable=False
    )  # ACTIVO, PASIVO, PATRIMONIO, INGRESO, GASTO, COSTO
    naturaleza = Column(String(1), nullable=False)  # D=Deudor, A=Acreedor

    # Subclasificaciones
    grupo = Column(String(50))  # CORRIENTE, NO_CORRIENTE
    rubro = Column(String(50))  # EFECTIVO, CLIENTES, INVENTARIO, etc

    # Flags funcionales
    es_transaccional = Column(Boolean, default=False)
    es_banco = Column(Boolean, default=False)
    es_efectivo = Column(Boolean, default=False)
    es_cliente = Column(Boolean, default=False)
    es_proveedor = Column(Boolean, default=False)
    es_impuesto = Column(Boolean, default=False)
    es_patrimonio = Column(Boolean, default=False)
    requiere_auxiliar = Column(
        String(20)
    )  # CLIENTE, PROVEEDOR, BANCO, CENTRO_COSTO, etc

    # Configuración de moneda
    moneda = Column(String(3), default="PEN")
    acepta_moneda_extranjera = Column(Boolean, default=False)

    # Cuentas relacionadas para automatización
    cuenta_contrapartida = Column(String(20))
    cuenta_correccion = Column(String(20))

    # Estado
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("empresa_id", "codigo"),
        Index("idx_plan_cuentas_empresa", "empresa_id"),
        Index("idx_plan_cuentas_codigo_padre", "codigo_padre"),
        Index("idx_plan_cuentas_tipo", "tipo_cuenta"),
        Index("idx_plan_cuentas_transaccional", "es_transaccional"),
    )

    # Relationships
    cajas = relationship("Caja", back_populates="plan_cuenta")


class CuentaDefecto(Base):
    """Cuentas por defecto para automatización"""

    __tablename__ = "cuentas_defecto"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Ventas
    ventas_gravadas = Column(String(20))
    ventas_exoneradas = Column(String(20))
    ventas_inafectas = Column(String(20))
    ventas_exportacion = Column(String(20))

    # Impuestos
    igv_ventas = Column(String(20))
    igv_compras = Column(String(20))
    isc = Column(String(20))
    icbper = Column(String(20))
    detracciones = Column(String(20))
    percepciones = Column(String(20))
    retenciones = Column(String(20))

    # Cuentas por cobrar/pagar
    clientes = Column(String(20))
    clientes_documentos = Column(String(20))
    proveedores = Column(String(20))
    proveedores_documentos = Column(String(20))

    # Efectivo y equivalentes
    caja_general = Column(String(20))
    caja_chica = Column(String(20))
    bancos = Column(String(20))

    # Inventarios
    inventarios = Column(String(20))
    costo_ventas = Column(String(20))
    variacion_inventarios = Column(String(20))

    # Gastos operativos
    gastos_administrativos = Column(String(20))
    gastos_ventas = Column(String(20))
    gastos_financieros = Column(String(20))

    # Otros
    descuentos_otorgados = Column(String(20))
    descuentos_obtenidos = Column(String(20))
    diferencia_cambio = Column(String(20))
    redondeo = Column(String(20))

    __table_args__ = (UniqueConstraint("empresa_id"),)


# =============================================================================
# 4. PERÍODOS CONTABLES Y EJERCICIOS
# =============================================================================


class EjercicioFiscal(Base):
    """Ejercicios fiscales"""

    __tablename__ = "ejercicios_fiscales"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    anio = Column(Integer, nullable=False)
    fecha_inicio = Column(Date, nullable=False)
    fecha_fin = Column(Date, nullable=False)
    estado = Column(String(20), default="ABIERTO")  # ABIERTO, CERRADO, EN_CIERRE
    resultado_ejercicio = Column(Numeric(15, 2))
    utilidad_perdida = Column(String(20))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("empresa_id", "anio"),)


class PeriodoContable(Base):
    """Períodos contables (mensuales)"""

    __tablename__ = "periodos_contables"

    id = Column(Integer, primary_key=True)
    ejercicio_id = Column(
        Integer,
        ForeignKey("ejercicios_fiscales.id", ondelete="CASCADE"),
        nullable=False,
    )
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    anio = Column(Integer, nullable=False)
    mes = Column(Integer, nullable=False)
    fecha_inicio = Column(Date, nullable=False)
    fecha_fin = Column(Date, nullable=False)
    estado = Column(String(20), default="ABIERTO")  # ABIERTO, CERRADO, EN_CIERRE
    cerrado_por = Column(Integer)  # INTEGER sin REFERENCES en SQL
    fecha_cierre = Column(DateTime(timezone=True))

    # Control de movimientos
    permitir_movimientos = Column(Boolean, default=True)
    permitir_asientos_ajuste = Column(Boolean, default=False)

    # Totales del período
    total_debe = Column(Numeric(15, 2), default=0)
    total_haber = Column(Numeric(15, 2), default=0)

    __table_args__ = (
        UniqueConstraint("empresa_id", "anio", "mes"),
        CheckConstraint("mes BETWEEN 1 AND 12"),
        Index("idx_periodos_ejercicio", "ejercicio_id"),
        Index("idx_periodos_estado", "estado"),
    )


# =============================================================================
# 5. ASIENTOS CONTABLES (Libro Diario)
# =============================================================================


class AsientoContable(Base):
    """Asientos contables"""

    __tablename__ = "asientos_contables"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    periodo_id = Column(Integer, ForeignKey("periodos_contables.id"), nullable=False)

    # Identificación
    numero_asiento = Column(String(20), nullable=False)
    tipo_asiento = Column(
        String(20), nullable=False
    )  # APERTURA, OPERATIVO, AJUSTE, CIERRE, APERTURA_MES

    # Fechas
    fecha_contable = Column(Date, nullable=False)
    fecha_emision = Column(DateTime(timezone=True), server_default=func.now())

    # Descripción
    glosa = Column(String(500), nullable=False)
    glosa_detallada = Column(Text)

    # Origen del asiento
    origen = Column(String(50))  # VENTA, COMPRA, PAGO, COBRO, MANUAL, AJUSTE, etc
    documento_origen_type = Column(String(50))
    documento_origen_id = Column(Integer)

    # Sucursal/Centro de costo
    sucursal_id = Column(Integer, ForeignKey("sucursales.id"))
    centro_costo = Column(String(20))

    # Totales
    total_debe = Column(Numeric(15, 2), nullable=False, default=0)
    total_haber = Column(Numeric(15, 2), nullable=False, default=0)
    diferencia = Column(Numeric(15, 2), server_default=FetchedValue())

    # Estado
    estado = Column(
        String(20), default="BORRADOR"
    )  # BORRADOR, PENDIENTE, APROBADO, ANULADO
    es_automatico = Column(Boolean, default=False)
    es_ajuste = Column(Boolean, default=False)

    # Referencias SUNAT
    codigo_libro = Column(String(10))
    codigo_plan_contable = Column(String(2), default="01")

    # Auditoría
    created_by = Column(Integer, nullable=False)  # INTEGER sin REFERENCES en SQL
    approved_by = Column(Integer)  # INTEGER sin REFERENCES en SQL
    fecha_aprobacion = Column(DateTime(timezone=True))
    anulado = Column(Boolean, default=False)
    anulado_por = Column(Integer)  # INTEGER sin REFERENCES en SQL
    fecha_anulacion = Column(DateTime(timezone=True))
    motivo_anulacion = Column(Text)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("empresa_id", "numero_asiento"),
        Index("idx_asientos_empresa", "empresa_id"),
        Index("idx_asientos_periodo", "periodo_id"),
        Index("idx_asientos_fecha", "fecha_contable"),
        Index("idx_asientos_origen", "origen"),
        Index("idx_asientos_documento", "documento_origen_type", "documento_origen_id"),
        Index("idx_asientos_estado", "estado"),
    )


class AsientoLinea(Base):
    """Líneas de asiento (movimientos del libro diario)"""

    __tablename__ = "asiento_lineas"

    id = Column(Integer, primary_key=True)
    asiento_id = Column(
        Integer, ForeignKey("asientos_contables.id", ondelete="CASCADE"), nullable=False
    )
    linea = Column(Integer, nullable=False)

    # Cuenta contable
    cuenta_codigo = Column(String(20), nullable=False)
    cuenta_nombre = Column(String(300))

    # Importes
    debe = Column(Numeric(15, 2), default=0)
    haber = Column(Numeric(15, 2), default=0)

    # Moneda
    moneda = Column(String(3), default="PEN")
    importe_moneda_extranjera = Column(Numeric(15, 2))
    tipo_cambio = Column(Numeric(10, 6), default=1)

    # Dimensiones analíticas
    sucursal_id = Column(Integer)
    centro_costo = Column(String(20))
    proyecto = Column(String(100))

    # Auxiliares
    auxiliar_tipo = Column(String(20))  # CLIENTE, PROVEEDOR, BANCO, etc
    auxiliar_id = Column(Integer)
    auxiliar_codigo = Column(String(20))
    auxiliar_nombre = Column(String(300))

    # Documento auxiliar
    documento_tipo = Column(String(2))
    documento_serie = Column(String(4))
    documento_numero = Column(String(20))
    documento_fecha = Column(Date)

    # Referencia
    glosa_linea = Column(String(500))
    referencia = Column(String(100))

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("asiento_id", "linea"),
        Index("idx_lineas_asiento", "asiento_id"),
        Index("idx_lineas_cuenta", "cuenta_codigo"),
        Index("idx_lineas_auxiliar", "auxiliar_tipo", "auxiliar_id"),
    )


# =============================================================================
# 6. ENTIDADES COMERCIALES
# =============================================================================


class Cliente(Base):
    """Clientes mejorados"""

    __tablename__ = "clientes"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    codigo = Column(String(20))

    # Datos de identidad
    tipo_documento = Column(String(2), nullable=False)
    numero_documento = Column(String(15), nullable=False)
    razon_social = Column(String(300), nullable=False)
    nombre_comercial = Column(String(300))

    # Datos personales
    nombres = Column(String(200))
    apellido_paterno = Column(String(100))
    apellido_materno = Column(String(100))

    # Dirección
    direccion = Column(String(500))
    direccion_completa = Column(Text)
    ubigeo = Column(String(6))
    departamento = Column(String(100))
    provincia = Column(String(100))
    distrito = Column(String(100))
    referencia = Column(String(300))

    # Contacto
    telefono = Column(String(20))
    celular = Column(String(20))
    email = Column(String(100))
    email_facturacion = Column(String(100))

    # Datos adicionales
    fecha_nacimiento = Column(Date)
    sexo = Column(String(1))
    estado_civil = Column(String(20))
    profesion = Column(String(100))

    # Clasificación comercial
    segmento = Column(String(50))
    clasificacion = Column(String(50))  # A, B, C
    tipo_cliente = Column(String(50))  # FINAL, DISTRIBUIDOR, MAYORISTA
    canal = Column(String(50))
    lista_precio = Column(String(50))

    # Vendedor asignado - INTEGER sin REFERENCES en SQL
    vendedor_asignado_id = Column(Integer)

    # Línea de crédito
    limite_credito = Column(Numeric(12, 2), default=0)
    credito_disponible = Column(Numeric(12, 2), default=0)
    credito_utilizado = Column(Numeric(12, 2), default=0)
    dias_credito = Column(Integer, default=0)
    moneda_credito = Column(String(3), default="PEN")

    # Descuentos
    descuento_permitido = Column(Numeric(5, 2), default=0)
    descuento_maximo = Column(Numeric(5, 2), default=0)

    # Historial
    fecha_primera_compra = Column(Date)
    fecha_ultima_compra = Column(Date)
    total_compras = Column(Numeric(12, 2), default=0)
    cantidad_compras = Column(Integer, default=0)
    promedio_compra = Column(Numeric(12, 2), default=0)

    # Saldo contable
    saldo_actual = Column(Numeric(15, 2), default=0)

    # Datos adicionales JSON
    contactos = Column(JSONB, default=list)
    direcciones_alternativas = Column(JSONB, default=list)
    tags = Column(ARRAY(String))
    observaciones = Column(Text)
    metadata_json = Column("metadata", JSONB, default=dict)

    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("empresa_id", "tipo_documento", "numero_documento"),
        Index("idx_clientes_empresa", "empresa_id"),
        Index("idx_clientes_documento", "numero_documento"),
        Index("idx_clientes_razon_social", "razon_social"),
    )


class Proveedor(Base):
    """Proveedores mejorados"""

    __tablename__ = "proveedores"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    codigo = Column(String(20))

    # Datos de identidad
    tipo_documento = Column(String(2), nullable=False, default="6")
    numero_documento = Column(String(11), nullable=False)
    razon_social = Column(String(300), nullable=False)
    nombre_comercial = Column(String(300))

    # Alias para compatibilidad (ruc = numero_documento)
    @property
    def ruc(self):
        return self.numero_documento

    # Dirección
    direccion = Column(String(500))
    ubigeo = Column(String(6))

    # Contacto
    telefono = Column(String(20))
    email = Column(String(100))

    # Contacto principal
    contacto_nombre = Column(String(200))
    contacto_cargo = Column(String(100))
    contacto_telefono = Column(String(20))
    contacto_email = Column(String(100))

    # Datos bancarios
    banco_principal = Column(String(100))
    cuenta_bancaria = Column(String(50))
    cuenta_interbancaria = Column(String(50))
    moneda_cuenta = Column(String(3), default="PEN")

    # Condiciones comerciales
    dias_credito = Column(Integer, default=0)
    limite_credito = Column(Numeric(12, 2), default=0)

    # Clasificación
    tipo_proveedor = Column(String(50))  # NACIONAL, IMPORTACION, SERVICIOS, etc
    calificacion = Column(Integer)  # 1-5 estrellas

    # Saldo contable
    saldo_actual = Column(Numeric(15, 2), default=0)

    observaciones = Column(Text)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("empresa_id", "numero_documento"),)

    compras = relationship("Compra", back_populates="proveedor")


# =============================================================================
# 7. CATÁLOGO DE PRODUCTOS Y SERVICIOS
# =============================================================================


class Categoria(Base):
    """Categorías de productos"""

    __tablename__ = "categorias"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    categoria_padre_id = Column(Integer, ForeignKey("categorias.id"))
    codigo = Column(String(20), nullable=False)
    nombre = Column(String(200), nullable=False)
    descripcion = Column(Text)
    nivel = Column(Integer, default=1)
    ruta = Column(String(500))
    imagen_url = Column(String(500))
    orden = Column(Integer)
    cuenta_venta = Column(String(20))
    cuenta_costo = Column(String(20))
    cuenta_inventario = Column(String(20))
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("empresa_id", "codigo"),)


class Marca(Base):
    """Marcas de productos"""

    __tablename__ = "marcas"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    codigo = Column(String(20), nullable=False)
    nombre = Column(String(200), nullable=False)
    descripcion = Column(Text)
    logo_url = Column(String(500))
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("empresa_id", "codigo"),)


class Producto(Base):
    """Productos mejorados con información contable"""

    __tablename__ = "productos"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Identificación
    codigo = Column(String(50), nullable=False)
    codigo_barras = Column(String(50))
    codigo_sunat = Column(String(20))
    sku = Column(String(50))

    # Descripción
    descripcion = Column(String(500), nullable=False)
    descripcion_corta = Column(String(200))
    descripcion_venta = Column(Text)

    # Clasificación
    tipo_producto = Column(String(20), default="BIEN")  # BIEN, SERVICIO, KIT, COMBO
    categoria_id = Column(Integer, ForeignKey("categorias.id"))
    marca_id = Column(Integer, ForeignKey("marcas.id"))
    linea = Column(String(100))
    sublinea = Column(String(100))

    # Precios
    precio_venta = Column(Numeric(12, 6), nullable=False, default=0)
    precio_venta_minimo = Column(Numeric(12, 6))
    precio_venta_mayorista = Column(Numeric(12, 6))
    precio_venta_especial = Column(Numeric(12, 6))
    margen_ganancia = Column(Numeric(5, 2))
    incluye_igv = Column(Boolean, default=True)

    # Costos
    costo_promedio = Column(Numeric(12, 6), default=0)
    costo_ultima_compra = Column(Numeric(12, 6), default=0)
    costo_estandar = Column(Numeric(12, 6))

    # Inventario
    control_stock = Column(Boolean, default=True)
    stock_actual = Column(Numeric(12, 4), default=0)
    stock_minimo = Column(Numeric(12, 4), default=0)
    stock_maximo = Column(Numeric(12, 4), default=0)
    stock_disponible = Column(Numeric(12, 4), default=0)
    stock_reservado = Column(Numeric(12, 4), default=0)
    stock_transito = Column(Numeric(12, 4), default=0)

    # Unidad de medida
    unidad_medida = Column(String(10), ForeignKey("unidades_medida.codigo"))
    unidad_medida_compra = Column(String(10), ForeignKey("unidades_medida.codigo"))
    factor_conversion = Column(Numeric(12, 4), default=1)

    # Impuestos
    codigo_afectacion_igv = Column(String(2), ForeignKey("tipo_afectacion_igv.codigo"))
    afecto_isc = Column(Boolean, default=False)
    tasa_isc = Column(Numeric(5, 2), default=0)
    sistema_isc = Column(String(10))
    afecto_icbper = Column(Boolean, default=False)

    # Control de lotes y series
    control_lotes = Column(Boolean, default=False)
    control_series = Column(Boolean, default=False)
    producto_vencible = Column(Boolean, default=False)
    dias_vencimiento_alerta = Column(Integer, default=30)

    # Descuentos
    permite_descuento = Column(Boolean, default=True)
    descuento_maximo = Column(Numeric(5, 2), default=0)

    # Especificaciones físicas
    peso_kg = Column(Numeric(10, 4))
    volumen_m3 = Column(Numeric(10, 4))
    modelo = Column(String(100))
    color = Column(String(50))
    talla = Column(String(20))
    material = Column(String(100))

    # Cuentas contables específicas
    cuenta_venta = Column(String(20))
    cuenta_costo_venta = Column(String(20))
    cuenta_inventario = Column(String(20))
    cuenta_compra = Column(String(20))
    cuenta_variacion = Column(String(20))

    # Imágenes y archivos
    imagen_principal = Column(String(500))
    imagenes = Column(JSONB, default=list)
    especificaciones = Column(JSONB, default=dict)

    # Estado
    favorito = Column(Boolean, default=False)
    es_servicio = Column(Boolean, default=False)
    venta_libre = Column(Boolean, default=True)
    activo = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("empresa_id", "codigo"),
        Index("idx_productos_empresa", "empresa_id"),
        Index("idx_productos_categoria", "categoria_id"),
        Index("idx_productos_codigo_barras", "codigo_barras"),
        Index("idx_productos_descripcion", "descripcion"),
    )


class ItemGasto(Base):
    """Items de Gasto - Separados de productos según NIIF"""

    __tablename__ = "items_gasto"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Identificación
    codigo = Column(String(50), nullable=False)
    descripcion = Column(String(500), nullable=False)
    descripcion_corta = Column(String(200))

    # Clasificación NIIF
    categoria_gasto = Column(
        String(50), nullable=False, default="GASTOS_ADMINISTRATIVOS"
    )  # GASTOS_ADMINISTRATIVOS, GASTOS_VENTAS, GASTOS_OPERACION, OTROS_GASTOS

    # Contabilidad
    cuenta_contable = Column(String(20))
    centro_costo = Column(String(50))

    # Precio estimado para presupuestos
    precio_estimado = Column(Numeric(12, 2), default=0)

    # Impuestos
    codigo_afectacion_igv = Column(String(2), default="10")
    unidad_medida = Column(String(10), default="NIU")

    # Observaciones
    observaciones = Column(Text)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("empresa_id", "codigo"),
        Index("idx_items_gasto_empresa", "empresa_id"),
        Index("idx_items_gasto_categoria", "categoria_gasto"),
    )


# =============================================================================
# 8. GESTIÓN DE LOTES Y SERIES
# =============================================================================


class Lote(Base):
    """Lotes de productos"""

    __tablename__ = "lotes"

    id = Column(Integer, primary_key=True)
    producto_id = Column(
        Integer, ForeignKey("productos.id", ondelete="CASCADE"), nullable=False
    )
    almacen_id = Column(Integer, ForeignKey("almacenes.id"), nullable=False)
    numero_lote = Column(String(50), nullable=False)
    fecha_produccion = Column(Date)
    fecha_vencimiento = Column(Date)
    stock_inicial = Column(Numeric(12, 4), default=0)
    stock_actual = Column(Numeric(12, 4), default=0)
    costo_unitario = Column(Numeric(12, 6))
    proveedor_id = Column(Integer, ForeignKey("proveedores.id"))
    documento_compra = Column(String(50))
    estado = Column(String(20), default="ACTIVO")  # ACTIVO, VENCIDO, AGOTADO
    observaciones = Column(Text)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("producto_id", "almacen_id", "numero_lote"),
        Index("idx_lotes_producto", "producto_id"),
        Index("idx_lotes_vencimiento", "fecha_vencimiento"),
        Index("idx_lotes_estado", "estado"),
    )


class SerieProducto(Base):
    """Series de productos"""

    __tablename__ = "series_producto"

    id = Column(Integer, primary_key=True)
    producto_id = Column(
        Integer, ForeignKey("productos.id", ondelete="CASCADE"), nullable=False
    )
    almacen_id = Column(Integer, ForeignKey("almacenes.id"), nullable=False)
    lote_id = Column(Integer, ForeignKey("lotes.id"))
    numero_serie = Column(String(100), nullable=False)
    fecha_ingreso = Column(Date)
    estado = Column(String(20), default="DISPONIBLE")  # DISPONIBLE, VENDIDO, DANADO
    venta_id = Column(Integer)  # INTEGER sin REFERENCES en SQL
    fecha_venta = Column(Date)
    cliente_id = Column(Integer, ForeignKey("clientes.id"))
    observaciones = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("producto_id", "numero_serie"),)


# =============================================================================
# 9. KARDEX (Movimientos de inventario)
# =============================================================================


class Kardex(Base):
    """Kardex - Movimientos de inventario"""

    __tablename__ = "kardex"

    id = Column(Integer, primary_key=True)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    almacen_id = Column(Integer, ForeignKey("almacenes.id"), nullable=False)
    lote_id = Column(Integer, ForeignKey("lotes.id"))

    fecha = Column(DateTime, nullable=False)
    tipo_movimiento = Column(
        String(20), nullable=False
    )  # ENTRADA, SALIDA, AJUSTE, TRASLADO
    tipo_documento = Column(String(20))  # COMPRA, VENTA, AJUSTE, etc
    numero_documento = Column(String(50))

    # Cantidades
    cantidad_entrada = Column(Numeric(12, 4), default=0)
    cantidad_salida = Column(Numeric(12, 4), default=0)
    cantidad_saldo = Column(Numeric(12, 4), nullable=False)

    # Costos
    costo_unitario = Column(Numeric(12, 6))
    costo_total_entrada = Column(Numeric(15, 2), default=0)
    costo_total_salida = Column(Numeric(15, 2), default=0)
    costo_saldo = Column(Numeric(15, 2))

    # Referencias
    documento_referencia = Column(String(50))
    observaciones = Column(Text)

    # Asiento contable relacionado
    asiento_id = Column(Integer, ForeignKey("asientos_contables.id"))

    usuario_id = Column(Integer)  # INTEGER sin REFERENCES en SQL
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("idx_kardex_producto", "producto_id", "almacen_id"),
        Index("idx_kardex_fecha", "fecha"),
        Index("idx_kardex_documento", "tipo_documento", "numero_documento"),
    )


# =============================================================================
# 10. VENTAS Y DOCUMENTOS EMITIDOS
# =============================================================================


class SerieComprobante(Base):
    """Series de comprobantes"""

    __tablename__ = "series_comprobantes"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    sucursal_id = Column(Integer, ForeignKey("sucursales.id"), nullable=False)
    tipo_comprobante = Column(String(2), nullable=False)  # 01=Factura, 03=Boleta, etc
    serie = Column(String(4), nullable=False)
    numero_actual = Column(Integer, default=1)
    numero_inicio = Column(Integer, default=1)
    numero_fin = Column(Integer, default=99999999)
    descripcion = Column(String(200))
    por_defecto = Column(Boolean, default=False)
    es_contingencia = Column(Boolean, default=False)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("empresa_id", "sucursal_id", "serie"),
        Index(
            "idx_series_por_defecto", "sucursal_id", "tipo_comprobante", "por_defecto"
        ),
    )


class Venta(Base):
    """Ventas mejoradas con integración contable"""

    __tablename__ = "ventas"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(UUID(as_uuid=True), ForeignKey("empresas.id"), nullable=False)
    sucursal_id = Column(Integer, ForeignKey("sucursales.id"), nullable=False)

    # Documento
    tipo_comprobante = Column(String(2), nullable=False)
    serie = Column(String(4), nullable=False)
    numero = Column(String(8), nullable=False)
    numero_correlativo_interno = Column(Integer)

    # Fechas
    fecha_emision = Column(DateTime, nullable=False)
    hora_emision = Column(Time)
    fecha_vencimiento = Column(Date)
    fecha_entrega = Column(Date)

    # Cliente
    cliente_id = Column(Integer, ForeignKey("clientes.id"))
    tipo_documento_cliente = Column(String(2))
    numero_documento_cliente = Column(String(15))
    nombre_cliente = Column(String(300))
    direccion_cliente = Column(String(500))
    email_cliente = Column(String(100))
    telefono_cliente = Column(String(20))

    # Vendedor y punto de venta - INTEGER sin REFERENCES en SQL
    vendedor_id = Column(Integer)
    cajero_id = Column(Integer)
    almacen_id = Column(Integer, ForeignKey("almacenes.id"))
    caja_id = Column(Integer)

    # Totales por tipo de afectación
    subtotal_gravado = Column(Numeric(15, 2), default=0)
    subtotal_exonerado = Column(Numeric(15, 2), default=0)
    subtotal_inafecto = Column(Numeric(15, 2), default=0)
    subtotal_gratuito = Column(Numeric(15, 2), default=0)
    subtotal_exportacion = Column(Numeric(15, 2), default=0)

    # Impuestos
    igv_gravado = Column(Numeric(15, 2), default=0)
    isc = Column(Numeric(15, 2), default=0)
    icbper = Column(Numeric(15, 2), default=0)
    otros_tributos = Column(Numeric(15, 2), default=0)

    # Descuentos y cargos
    descuento_global = Column(Numeric(15, 2), default=0)
    descuento_porcentaje = Column(Numeric(5, 2), default=0)
    total_descuentos = Column(Numeric(15, 2), default=0)
    total_cargos = Column(Numeric(15, 2), default=0)
    total_otros_cargos = Column(Numeric(15, 2), default=0)
    redondeo = Column(Numeric(15, 2), default=0)

    # Total
    importe_total = Column(Numeric(15, 2), nullable=False)
    total_letras = Column(String(500))

    # Moneda
    moneda = Column(String(3), default="PEN")
    tipo_cambio = Column(Numeric(10, 6), default=1)

    # Condiciones de pago
    forma_pago = Column(String(2), default="01")  # 01=Contado, 02=Crédito
    tipo_pago = Column(String(20), default="CONTADO")  # CONTADO, CREDITO
    plazo_dias = Column(Integer, default=0)
    condiciones_pago = Column(Text)

    # Retenciones y detracciones
    detraccion_aplicable = Column(Boolean, default=False)
    codigo_detraccion = Column(String(3))
    porcentaje_detraccion = Column(Numeric(5, 2))
    monto_detraccion = Column(Numeric(15, 2))
    numero_cuenta_detraccion = Column(String(50))
    percepcion_aplicable = Column(Boolean, default=False)
    tipo_percepcion = Column(String(2))
    monto_percepcion = Column(Numeric(15, 2))
    total_con_percepcion = Column(Numeric(15, 2))
    retencion_aplicable = Column(Boolean, default=False)
    monto_retencion = Column(Numeric(15, 2))

    # Documentos relacionados
    orden_compra = Column(String(50))
    guia_remision = Column(String(50))

    # SUNAT/Estado
    estado = Column(
        String(20), default="BORRADOR"
    )  # BORRADOR, EMITIDO, ENVIADO, ACEPTADO, RECHAZADO, ANULADO
    estado_sunat = Column(String(50))
    codigo_respuesta_sunat = Column(String(10))
    mensaje_respuesta_sunat = Column(Text)
    hash_cpe = Column(String(100))
    hash_cdr = Column(String(100))

    # XML y firmas
    xml_generado = Column(Text)
    xml_firmado = Column(Text)
    cdr_xml = Column(Text)
    pdf_url = Column(String(500))
    codigo_qr = Column(Text)

    # Fechas SUNAT
    fecha_envio_sunat = Column(DateTime)
    fecha_aceptacion_sunat = Column(DateTime)
    ticket_sunat = Column(String(50))

    # Anulación
    anulado = Column(Boolean, default=False)
    motivo_anulacion = Column(Text)
    fecha_anulacion = Column(DateTime)
    usuario_anulacion_id = Column(Integer)  # INTEGER sin REFERENCES en SQL

    # Contabilidad
    asiento_id = Column(Integer, ForeignKey("asientos_contables.id"))

    # Observaciones
    observaciones = Column(Text)
    notas_internas = Column(Text)
    metadata_json = Column(JSONB, default=dict)

    # Auditoría
    usuario_id = Column(Integer, nullable=False)  # INTEGER sin REFERENCES en SQL
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("empresa_id", "tipo_comprobante", "serie", "numero"),
        Index("idx_ventas_empresa", "empresa_id"),
        Index("idx_ventas_fecha", "fecha_emision"),
        Index("idx_ventas_cliente", "cliente_id"),
        Index("idx_ventas_estado", "estado"),
        Index("idx_ventas_sucursal", "sucursal_id"),
        Index("idx_ventas_asiento", "asiento_id"),
    )

    # Relationships SIMPLIFICADAS - solo las esenciales
    credito = relationship(
        "Credito", back_populates="venta", uselist=False, cascade="all, delete-orphan"
    )


class DetalleVenta(Base):
    """Detalle de ventas"""

    __tablename__ = "detalle_ventas"

    id = Column(Integer, primary_key=True)
    venta_id = Column(
        Integer, ForeignKey("ventas.id", ondelete="CASCADE"), nullable=False
    )
    linea = Column(Integer, nullable=False)

    # Producto
    producto_id = Column(Integer, ForeignKey("productos.id"))
    codigo_producto = Column(String(50))
    codigo_producto_sunat = Column(String(20))
    descripcion = Column(String(500), nullable=False)

    # Cantidad y unidad
    cantidad = Column(Numeric(12, 4), nullable=False)
    unidad_medida = Column(String(10), default="NIU")

    # Precios
    precio_unitario = Column(Numeric(15, 4), nullable=False)
    precio_original = Column(Numeric(15, 4))
    valor_unitario = Column(Numeric(15, 4), nullable=False)

    # Impuestos
    codigo_afectacion_igv = Column(String(2), default="10")
    porcentaje_igv = Column(Numeric(5, 2), default=18)
    total_igv = Column(Numeric(15, 2), default=0)
    total_isc = Column(Numeric(15, 2), default=0)
    total_icbper = Column(Numeric(15, 2), default=0)

    # Descuentos y cargos
    descuento_item = Column(Numeric(15, 2), default=0)
    descuento_porcentaje = Column(Numeric(5, 2), default=0)
    cargo_item = Column(Numeric(15, 2), default=0)

    # Totales
    subtotal = Column(Numeric(15, 2), nullable=False)
    total_linea = Column(Numeric(15, 2), nullable=False)

    # Referencial
    precio_referencial = Column(Numeric(15, 4))

    # Lote (opcional)
    lote_id = Column(Integer, ForeignKey("lotes.id"))
    numero_lote = Column(String(50))
    fecha_vencimiento = Column(Date)

    # Series
    series_vendidas = Column(Text)

    # Almacén
    almacen_id = Column(Integer, ForeignKey("almacenes.id"))

    # Costos y márgenes
    costo_unitario = Column(Numeric(15, 4))
    costo_total = Column(Numeric(15, 2))
    margen_unitario = Column(Numeric(15, 4))
    margen_total = Column(Numeric(15, 2))
    porcentaje_margen = Column(Numeric(5, 2))

    # Flags
    es_gratuito = Column(Boolean, default=False)

    # Observaciones
    observaciones = Column(Text)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("venta_id", "linea"),
        Index("idx_detalle_venta_venta", "venta_id"),
        Index("idx_detalle_venta_producto", "producto_id"),
    )


class PagoVenta(Base):
    """Pagos de ventas"""

    __tablename__ = "pagos_ventas"

    id = Column(Integer, primary_key=True)
    venta_id = Column(Integer, ForeignKey("ventas.id"), nullable=False)
    medio_pago_id = Column(Integer, ForeignKey("medios_pago.id"))

    monto = Column(Numeric(15, 2), nullable=False)
    vuelto = Column(Numeric(15, 2), default=0)

    # Referencias
    referencia = Column(String(100))
    banco = Column(String(100))
    numero_operacion = Column(String(50))
    fecha_operacion = Column(Date)

    # Estado
    estado = Column(String(20), default="PENDIENTE")  # PENDIENTE, PROCESADO, ANULADO

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (Index("idx_pagos_venta", "venta_id"),)


# =============================================================================
# 11. COMPRAS Y DOCUMENTOS RECIBIDOS
# =============================================================================


class Compra(Base):
    """Compras mejoradas con integración contable"""

    __tablename__ = "compras"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    sucursal_id = Column(Integer, ForeignKey("sucursales.id"), nullable=False)
    proveedor_id = Column(Integer, ForeignKey("proveedores.id"), nullable=False)
    almacen_destino_id = Column(Integer, ForeignKey("almacenes.id"))

    # Documento
    tipo_comprobante = Column(String(2), nullable=False)
    serie = Column(String(4), nullable=False)
    numero = Column(String(8), nullable=False)

    # Fechas
    fecha_emision = Column(Date, nullable=False)
    fecha_recepcion = Column(Date)
    fecha_vencimiento = Column(Date)

    # Referencias
    orden_compra = Column(String(50))
    guia_remision = Column(String(50))

    # Totales
    total_gravado = Column(Numeric(15, 2), default=0)
    total_exonerado = Column(Numeric(15, 2), default=0)
    total_inafecto = Column(Numeric(15, 2), default=0)
    total_igv = Column(Numeric(15, 2), default=0)
    total_isc = Column(Numeric(15, 2), default=0)
    total_icbper = Column(Numeric(15, 2), default=0)
    total_otros_cargos = Column(Numeric(15, 2), default=0)
    descuento_global = Column(Numeric(15, 2), default=0)
    total_descuentos = Column(Numeric(15, 2), default=0)
    importe_total = Column(Numeric(15, 2), nullable=False)

    # Moneda
    moneda = Column(String(3), default="PEN")
    tipo_cambio = Column(Numeric(10, 6), default=1)

    # Forma de pago
    forma_pago = Column(String(20), default="CONTADO")
    estado_pago = Column(String(20), default="PENDIENTE")

    # Detracciones y Retenciones
    detraccion_aplicable = Column(Boolean, default=False)
    monto_detraccion = Column(Numeric(15, 2))
    retencion_aplicable = Column(Boolean, default=False)
    monto_retencion = Column(Numeric(15, 2))

    # Estado
    estado = Column(String(20), default="REGISTRADO")
    anulado = Column(Boolean, default=False)
    fecha_anulacion = Column(DateTime(timezone=True))

    # Contabilidad
    asiento_id = Column(Integer, ForeignKey("asientos_contables.id"))

    # Auditoria
    observaciones = Column(Text)
    usuario_id = Column(Integer)

    # Caja (para pagos en efectivo/contado)
    caja_id = Column(Integer, ForeignKey("cajas.id"))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint(
            "empresa_id", "tipo_comprobante", "serie", "numero", "proveedor_id"
        ),
        Index("idx_compras_empresa", "empresa_id"),
        Index("idx_compras_proveedor", "proveedor_id"),
        Index("idx_compras_fecha", "fecha_emision"),
    )

    detalle_compras = relationship(
        "DetalleCompra", back_populates="compra", cascade="all, delete-orphan"
    )
    proveedor = relationship("Proveedor", back_populates="compras")


class DetalleCompra(Base):
    """Detalle de compras"""

    __tablename__ = "detalle_compras"

    id = Column(Integer, primary_key=True)
    compra_id = Column(
        Integer, ForeignKey("compras.id", ondelete="CASCADE"), nullable=False
    )
    numero_item = Column(Integer, nullable=False)

    compra = relationship("Compra", back_populates="detalle_compras")

    # Producto o Gasto
    tipo_item = Column(String(20), default="PRODUCTO")
    referencia_id = Column(Integer)
    producto_id = Column(Integer, ForeignKey("productos.id"))

    codigo_producto = Column(String(50))
    descripcion = Column(String(500), nullable=False)

    # Cantidad
    cantidad = Column(Numeric(12, 4), nullable=False)
    cantidad_recibida = Column(Numeric(12, 4), default=0)
    unidad_medida = Column(String(10), default="NIU")

    # Precios
    precio_unitario = Column(Numeric(15, 4), nullable=False)
    valor_unitario = Column(Numeric(15, 4), nullable=False)
    descuento = Column(Numeric(15, 2), default=0)

    # Impuestos
    codigo_afectacion_igv = Column(String(2), default="10")

    # Totales
    subtotal = Column(Numeric(15, 2), nullable=False)
    igv = Column(Numeric(15, 2), default=0)
    isc = Column(Numeric(15, 2), default=0)
    total = Column(Numeric(15, 2), nullable=False)

    # Contabilidad (para gastos)
    cuenta_contable = Column(String(20))
    centro_costo = Column(String(50))

    # Lote
    lote_id = Column(Integer, ForeignKey("lotes.id"))
    almacen_id = Column(Integer, ForeignKey("almacenes.id"))

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("compra_id", "numero_item"),
        Index("idx_detalle_compra_compra", "compra_id"),
    )


# =============================================================================
# 12. CUENTAS POR COBRAR/PAGAR
# =============================================================================


class CuentaCobrar(Base):
    """Cuentas por cobrar (CXC)"""

    __tablename__ = "cuentas_cobrar"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False)
    venta_id = Column(Integer, ForeignKey("ventas.id"))

    # Documento
    tipo_comprobante = Column(String(2), nullable=False)
    serie = Column(String(4), nullable=False)
    numero = Column(String(8), nullable=False)

    # Montos
    monto_total = Column(Numeric(15, 2), nullable=False)
    monto_pagado = Column(Numeric(15, 2), default=0)
    monto_pendiente = Column(Numeric(15, 2), nullable=False)
    monto_mora = Column(Numeric(15, 2), default=0)

    # Fechas
    fecha_emision = Column(Date, nullable=False)
    fecha_vencimiento = Column(Date, nullable=False)
    dias_credito = Column(Integer, default=0)

    # Estado
    estado = Column(String(20), default="PENDIENTE")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("empresa_id", "tipo_comprobante", "serie", "numero"),
        Index("idx_cxc_empresa", "empresa_id"),
        Index("idx_cxc_cliente", "cliente_id"),
        Index("idx_cxc_vencimiento", "fecha_vencimiento"),
    )


class CuotaCobrar(Base):
    """Cuotas de cuentas por cobrar"""

    __tablename__ = "cuotas_cobrar"

    id = Column(Integer, primary_key=True)
    cuenta_cobrar_id = Column(
        Integer, ForeignKey("cuentas_cobrar.id", ondelete="CASCADE"), nullable=False
    )

    numero_cuota = Column(Integer, nullable=False)
    monto_cuota = Column(Numeric(15, 2), nullable=False)

    fecha_vencimiento = Column(Date, nullable=False)

    # Estado
    monto_pagado = Column(Numeric(15, 2), default=0)
    monto_pendiente = Column(Numeric(15, 2), nullable=False)
    estado = Column(String(20), default="PENDIENTE")

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class PagoCuentaCobrar(Base):
    """Pagos de cuentas por cobrar"""

    __tablename__ = "pagos_cuentas_cobrar"

    id = Column(Integer, primary_key=True)
    cuenta_cobrar_id = Column(Integer, ForeignKey("cuentas_cobrar.id"), nullable=False)
    medio_pago_id = Column(Integer, ForeignKey("medios_pago.id"))

    monto = Column(Numeric(15, 2), nullable=False)
    referencia = Column(String(100))

    created_at = Column(DateTime(timezone=True), server_default=func.now())


# =============================================================================
# 13. CAJA Y BANCOS
# =============================================================================


class Caja(Base):
    """Cajas"""

    __tablename__ = "cajas"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    sucursal_id = Column(Integer, ForeignKey("sucursales.id"), nullable=False)

    codigo = Column(String(20), nullable=False)
    nombre = Column(String(100), nullable=False)
    descripcion = Column(Text)

    # Cuenta contable asociada del plan de cuentas
    cuenta_contable = Column(String(20), ForeignKey("plan_cuentas.codigo"))

    # Moneda
    moneda = Column(String(3), default="PEN")

    # Saldos
    saldo_inicial = Column(Numeric(15, 2), default=0)
    saldo_actual = Column(Numeric(15, 2), default=0)
    total_ingresos = Column(Numeric(15, 2), default=0)
    total_egresos = Column(Numeric(15, 2), default=0)

    # Estado
    estado = Column(String(20), default="CERRADA")  # ABIERTA, CERRADA
    fecha_apertura = Column(DateTime(timezone=True))
    fecha_cierre = Column(DateTime(timezone=True))

    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("empresa_id", "codigo"),)

    # Relationships
    plan_cuenta = relationship("PlanCuenta", back_populates="cajas")


class MovimientoCaja(Base):
    """Movimientos de caja"""

    __tablename__ = "movimientos_caja"

    id = Column(Integer, primary_key=True)
    caja_id = Column(Integer, ForeignKey("cajas.id"), nullable=False)
    asiento_id = Column(Integer, ForeignKey("asientos_contables.id"))

    tipo_movimiento = Column(
        String(20), nullable=False
    )  # INGRESO, EGRESO, APERTURA, CIERRE
    concepto = Column(String(200), nullable=False)
    monto = Column(Numeric(15, 2), nullable=False)

    saldo_anterior = Column(Numeric(15, 2), nullable=False)
    saldo_actual = Column(Numeric(15, 2), nullable=False)

    fecha_hora = Column(DateTime(timezone=True), nullable=False)

    # Campos adicionales para categorización y referencias
    categoria_movimiento = Column(
        String(50)
    )  # COMPRA_PRODUCTO, GASTO_SERVICIO, VENTA, etc.
    compra_id = Column(Integer, ForeignKey("compras.id"))
    venta_id = Column(Integer, ForeignKey("ventas.id"))
    medio_pago_id = Column(Integer, ForeignKey("medios_pago.id"))
    referencia = Column(String(100))
    observaciones = Column(Text)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ArqueoCaja(Base):
    """Arqueos de caja"""

    __tablename__ = "arqueos_caja"

    id = Column(Integer, primary_key=True)
    caja_id = Column(Integer, ForeignKey("cajas.id"), nullable=False)

    fecha_arqueo = Column(DateTime(timezone=True), nullable=False)
    saldo_sistema = Column(Numeric(15, 2), nullable=False)
    saldo_fisico = Column(Numeric(15, 2), nullable=False)
    diferencia = Column(Numeric(15, 2), nullable=False)

    estado = Column(String(20), default="PENDIENTE")
    observaciones = Column(Text)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class CuentaBancaria(Base):
    """Cuentas bancarias"""

    __tablename__ = "cuentas_bancarias"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )

    banco = Column(String(100), nullable=False)
    numero_cuenta = Column(String(50), nullable=False)
    cci = Column(String(50))
    tipo_cuenta = Column(String(50))  # AHORRO, CORRIENTE
    moneda = Column(String(3), default="PEN")

    saldo = Column(Numeric(15, 2), default=0)

    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("empresa_id", "numero_cuenta"),)


class MovimientoBancario(Base):
    """Movimientos bancarios"""

    __tablename__ = "movimientos_bancarios"

    id = Column(Integer, primary_key=True)
    cuenta_bancaria_id = Column(
        Integer, ForeignKey("cuentas_bancarias.id"), nullable=False
    )
    asiento_id = Column(Integer, ForeignKey("asientos_contables.id"))

    tipo_movimiento = Column(String(20), nullable=False)  # INGRESO, EGRESO
    concepto = Column(String(200), nullable=False)
    monto = Column(Numeric(15, 2), nullable=False)

    fecha = Column(Date, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


# =============================================================================
# 14. NOTAS DE CRÉDITO/DÉBITO
# =============================================================================


class NotaCredito(Base):
    """Notas de crédito"""

    __tablename__ = "notas_credito"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    sucursal_id = Column(Integer, ForeignKey("sucursales.id"), nullable=False)
    venta_id = Column(Integer, ForeignKey("ventas.id"), nullable=False)

    # Documento
    tipo_comprobante = Column(String(2), default="07")  # 07=Nota de Crédito
    serie = Column(String(4), nullable=False)
    numero = Column(String(8), nullable=False)

    fecha_emision = Column(DateTime, nullable=False)

    # Motivo
    tipo_nota_credito = Column(String(2), nullable=False)
    descripcion_motivo = Column(String(200))

    # Totales
    total = Column(Numeric(15, 2), nullable=False)

    # SUNAT
    estado = Column(String(20), default="BORRADOR")
    estado_sunat = Column(String(50))

    # Contabilidad
    asiento_id = Column(Integer, ForeignKey("asientos_contables.id"))

    anulado = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class DetalleNotaCredito(Base):
    """Detalle de notas de crédito"""

    __tablename__ = "detalle_notas_credito"

    id = Column(Integer, primary_key=True)
    nota_credito_id = Column(
        Integer, ForeignKey("notas_credito.id", ondelete="CASCADE"), nullable=False
    )

    producto_id = Column(Integer, ForeignKey("productos.id"))
    descripcion = Column(String(500), nullable=False)
    cantidad = Column(Numeric(12, 4), nullable=False)
    precio_unitario = Column(Numeric(15, 4), nullable=False)
    total = Column(Numeric(15, 2), nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class NotaDebito(Base):
    """Notas de débito"""

    __tablename__ = "notas_debito"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    sucursal_id = Column(Integer, ForeignKey("sucursales.id"), nullable=False)
    venta_id = Column(Integer, ForeignKey("ventas.id"), nullable=False)

    tipo_comprobante = Column(String(2), default="08")  # 08=Nota de Débito
    serie = Column(String(4), nullable=False)
    numero = Column(String(8), nullable=False)

    fecha_emision = Column(DateTime, nullable=False)

    tipo_nota_debito = Column(String(2), nullable=False)
    descripcion_motivo = Column(String(200))

    total = Column(Numeric(15, 2), nullable=False)

    estado = Column(String(20), default="BORRADOR")
    estado_sunat = Column(String(50))

    asiento_id = Column(Integer, ForeignKey("asientos_contables.id"))

    anulado = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


# =============================================================================
# 15. GUÍAS DE REMISIÓN
# =============================================================================


class GuiaRemision(Base):
    """Guías de remisión"""

    __tablename__ = "guias_remision"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    sucursal_id = Column(Integer, ForeignKey("sucursales.id"), nullable=False)
    venta_id = Column(Integer, ForeignKey("ventas.id"))
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False)

    # Documento
    serie = Column(String(4), nullable=False)
    numero = Column(String(8), nullable=False)

    fecha_emision = Column(DateTime, nullable=False)
    fecha_traslado = Column(DateTime, nullable=False)

    # Motivo
    motivo_traslado = Column(String(2), nullable=False)
    descripcion_traslado = Column(String(200))

    # Transporte
    modalidad_transporte = Column(String(2))  # 01=Transporte público, 02=Privado
    ruc_transportista = Column(String(11))
    razon_social_transportista = Column(String(300))
    placa_vehiculo = Column(String(10))

    # Destinatario
    direccion_llegada = Column(String(500), nullable=False)

    # SUNAT
    estado = Column(String(20), default="BORRADOR")
    estado_sunat = Column(String(50))

    anulado = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class DetalleGuiaRemision(Base):
    """Detalle de guías de remisión"""

    __tablename__ = "detalle_guias_remision"

    id = Column(Integer, primary_key=True)
    guia_remision_id = Column(
        Integer, ForeignKey("guias_remision.id", ondelete="CASCADE"), nullable=False
    )
    producto_id = Column(Integer, ForeignKey("productos.id"))

    descripcion = Column(String(500), nullable=False)
    cantidad = Column(Numeric(12, 4), nullable=False)
    unidad_medida = Column(String(10), default="NIU")

    peso_total = Column(Numeric(12, 4))

    created_at = Column(DateTime(timezone=True), server_default=func.now())


# =============================================================================
# 16. MOVIMIENTOS DE ALMACÉN
# =============================================================================


class MovimientoAlmacen(Base):
    """Movimientos de almacén"""

    __tablename__ = "movimientos_almacen"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    sucursal_id = Column(Integer, ForeignKey("sucursales.id"), nullable=False)

    tipo_movimiento = Column(String(20), nullable=False)
    numero_documento = Column(String(20), nullable=False)

    almacen_origen_id = Column(Integer, ForeignKey("almacenes.id"))
    almacen_destino_id = Column(Integer, ForeignKey("almacenes.id"))

    fecha_movimiento = Column(DateTime, nullable=False)

    motivo = Column(String(200))

    estado = Column(String(20), default="BORRADOR")

    asiento_id = Column(Integer, ForeignKey("asientos_contables.id"))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class DetalleMovimientoAlmacen(Base):
    """Detalle de movimientos de almacén"""

    __tablename__ = "detalle_movimientos_almacen"

    id = Column(Integer, primary_key=True)
    movimiento_almacen_id = Column(
        Integer,
        ForeignKey("movimientos_almacen.id", ondelete="CASCADE"),
        nullable=False,
    )
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)

    cantidad = Column(Numeric(12, 4), nullable=False)
    costo_unitario = Column(Numeric(12, 6))

    created_at = Column(DateTime(timezone=True), server_default=func.now())


# =============================================================================
# 17. DEVOLUCIONES
# =============================================================================


class Devolucion(Base):
    """Devoluciones"""

    __tablename__ = "devoluciones"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    venta_id = Column(Integer, ForeignKey("ventas.id"), nullable=False)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False)

    numero_documento = Column(String(20), nullable=False)
    fecha_devolucion = Column(DateTime, nullable=False)

    motivo = Column(Text, nullable=False)

    estado = Column(String(20), default="PENDIENTE")

    asiento_id = Column(Integer, ForeignKey("asientos_contables.id"))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class DetalleDevolucion(Base):
    """Detalle de devoluciones"""

    __tablename__ = "detalle_devoluciones"

    id = Column(Integer, primary_key=True)
    devolucion_id = Column(
        Integer, ForeignKey("devoluciones.id", ondelete="CASCADE"), nullable=False
    )
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)

    cantidad = Column(Numeric(12, 4), nullable=False)
    motivo = Column(Text)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


# =============================================================================
# 18. ROLES Y USUARIOS
# =============================================================================


class Rol(Base):
    """Roles del sistema"""

    __tablename__ = "roles"

    id = Column(Integer, primary_key=True)
    codigo = Column(String(20), nullable=False, unique=True)
    nombre = Column(String(50), nullable=False)
    descripcion = Column(String(200))

    permisos = Column(JSONB, default=dict)

    nivel_acceso = Column(Integer, default=1)

    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class Usuario(Base):
    """Usuarios del sistema"""

    __tablename__ = "usuarios"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, Sequence("usuarios_id_seq"), primary_key=True)
    empresa_id = Column(
        UUID(as_uuid=True),
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
    )
    sucursal_id = Column(Integer, ForeignKey("sucursales.id"))
    almacen_id = Column(Integer, ForeignKey("almacenes.id"))
    caja_asignada_id = Column(Integer, ForeignKey("cajas.id"))
    rol_id = Column(Integer, ForeignKey("roles.id"))

    # Datos de login
    username = Column(String(50), nullable=False, unique=True)
    email = Column(String(100))
    password_hash = Column(String(255), nullable=False)

    # Datos personales
    nombres = Column(String(100))
    apellidos = Column(String(100))
    tipo_documento = Column(String(2), default="1")
    numero_documento = Column(String(15))
    telefono = Column(String(20))
    direccion = Column(String(500))
    foto_url = Column(String(500))

    # Seguridad
    activo = Column(Boolean, default=True)
    verificado = Column(Boolean, default=False)
    requiere_cambio_password = Column(Boolean, default=False)
    intentos_fallidos = Column(Integer, default=0)
    bloqueado_hasta = Column(DateTime(timezone=True))

    # Auditoría
    ultimo_acceso = Column(DateTime(timezone=True))
    ultimo_cambio_password = Column(DateTime(timezone=True))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("idx_usuarios_empresa", "empresa_id"),
        Index("idx_usuarios_username", "username"),
    )


class Sesion(Base):
    """Sesiones de usuarios"""

    __tablename__ = "sesiones"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id = Column(
        Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False
    )

    token = Column(String(500))
    ip_address = Column(String(45))
    dispositivo = Column(String(200))
    ubicacion = Column(String(200))

    inicio_sesion = Column(DateTime(timezone=True), server_default=func.now())
    ultima_actividad = Column(DateTime(timezone=True), server_default=func.now())
    expira_en = Column(DateTime(timezone=True), nullable=False)

    activo = Column(Boolean, default=True)


class AuditoriaCambio(Base):
    """Auditoría de cambios"""

    __tablename__ = "auditoria_cambios"

    id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))

    tabla_afectada = Column(String(50), nullable=False)
    registro_id = Column(String(50), nullable=False)
    tipo_operacion = Column(String(20), nullable=False)  # INSERT, UPDATE, DELETE

    valores_anteriores = Column(JSONB)
    valores_nuevos = Column(JSONB)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


# =============================================================================
# 19. DOCUMENTOS SUNAT
# =============================================================================


class RegistroPLE(Base):
    """Registros PLE"""

    __tablename__ = "registros_ple"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(UUID(as_uuid=True), ForeignKey("empresas.id"), nullable=False)

    periodo = Column(String(6), nullable=False)  # YYYYMM
    codigo_libro = Column(String(10), nullable=False)
    codigo_estado = Column(String(2))

    correlativo = Column(Integer)
    cuenta_contable = Column(String(20))

    fecha_operacion = Column(Date)
    glosa = Column(String(500))

    debe = Column(Numeric(15, 2), default=0)
    haber = Column(Numeric(15, 2), default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ResumenDiario(Base):
    """Resúmenes diarios"""

    __tablename__ = "resumenes_diarios"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(UUID(as_uuid=True), ForeignKey("empresas.id"), nullable=False)

    fecha_generacion = Column(Date, nullable=False)
    fecha_referencia = Column(Date, nullable=False)
    numero_envio = Column(Integer, nullable=False)
    identificador = Column(String(50), nullable=False, unique=True)

    estado = Column(String(20), default="GENERADO")

    ticket_sunat = Column(String(50))

    fecha_envio = Column(DateTime)
    fecha_aceptacion = Column(DateTime)

    usuario_id = Column(Integer)
    observaciones = Column(Text)
    created_at = Column(DateTime)


class ComunicacionBaja(Base):
    """Comunicaciones de baja"""

    __tablename__ = "comunicaciones_baja"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(UUID(as_uuid=True), ForeignKey("empresas.id"), nullable=False)

    fecha_generacion = Column(Date, nullable=False)
    fecha_referencia = Column(Date, nullable=False)
    numero_envio = Column(Integer, nullable=False)
    identificador = Column(String(50), nullable=False, unique=True)

    motivo_baja = Column(Text, nullable=False)

    cantidad_documentos = Column(Integer)
    estado = Column(String(20), default="GENERADO")

    ticket_sunat = Column(String(50))
    xml_firmado = Column(Text)
    cdr_xml = Column(Text)

    fecha_envio = Column(DateTime)
    fecha_aceptacion = Column(DateTime)

    usuario_id = Column(Integer)
    created_at = Column(DateTime)


# =============================================================================
# 19b. CRÉDITO Y CUENTAS POR COBRAR
# =============================================================================


class Credito(Base):
    """Créditos de ventas"""

    __tablename__ = "creditos"

    id = Column(Integer, primary_key=True)
    venta_id = Column(Integer, ForeignKey("ventas.id"), nullable=False)
    cliente_id = Column(Integer, ForeignKey("clientes.id"))

    # Montos
    monto_total = Column(Numeric(15, 2), nullable=False)
    monto_pagado = Column(Numeric(15, 2), default=0)
    monto_pendiente = Column(Numeric(15, 2), nullable=False)
    monto_mora = Column(Numeric(15, 2), default=0)

    # Fechas
    fecha_credito = Column(Date, nullable=False)
    fecha_vencimiento = Column(Date, nullable=False)
    dias_credito = Column(Integer, default=30)

    # Estado
    estado = Column(
        String(20), default="PENDIENTE"
    )  # PENDIENTE, PARCIAL, PAGADO, VENCIDO
    calificacion = Column(String(10))  # A, B, C, D

    # Relaciones
    venta = relationship("Venta", back_populates="credito")

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class CuotaCredito(Base):
    """Cuotas de créditos"""

    __tablename__ = "cuotas_credito"

    id = Column(Integer, primary_key=True)
    credito_id = Column(
        Integer, ForeignKey("creditos.id", ondelete="CASCADE"), nullable=False
    )

    numero_cuota = Column(Integer, nullable=False)
    monto_cuota = Column(Numeric(15, 2), nullable=False)
    monto_capital = Column(Numeric(15, 2), nullable=False)
    monto_interes = Column(Numeric(15, 2), default=0)
    monto_mora = Column(Numeric(15, 2), default=0)

    fecha_vencimiento = Column(Date, nullable=False)

    # Estado
    monto_pagado = Column(Numeric(15, 2), default=0)
    monto_pendiente = Column(Numeric(15, 2), nullable=False)
    estado = Column(String(20), default="PENDIENTE")  # PENDIENTE, PAGADO, VENCIDO
    fecha_pago = Column(DateTime(timezone=True))

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class PagoCredito(Base):
    """Pagos de créditos"""

    __tablename__ = "pagos_credito"

    id = Column(Integer, primary_key=True)
    credito_id = Column(Integer, ForeignKey("creditos.id"), nullable=False)
    cuota_id = Column(Integer, ForeignKey("cuotas_credito.id"))
    medio_pago_id = Column(Integer, ForeignKey("medios_pago.id"))

    monto = Column(Numeric(15, 2), nullable=False)
    monto_capital = Column(Numeric(15, 2), nullable=False)
    monto_interes = Column(Numeric(15, 2), default=0)
    monto_mora = Column(Numeric(15, 2), default=0)

    # Referencias
    referencia = Column(String(100))
    banco = Column(String(100))
    numero_operacion = Column(String(50))
    fecha_operacion = Column(Date)

    # Usuario y caja
    usuario_id = Column(Integer)
    caja_id = Column(Integer)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


# =============================================================================
# 20. CONFIGURACIÓN Y PARÁMETROS
# =============================================================================


class ConfiguracionSistema(Base):
    """Configuración del sistema"""

    __tablename__ = "configuracion_sistema"

    id = Column(Integer, primary_key=True)
    empresa_id = Column(UUID(as_uuid=True), ForeignKey("empresas.id"))

    modulo = Column(String(50), nullable=False)
    parametro = Column(String(100), nullable=False)
    valor = Column(Text)
    descripcion = Column(Text)
    tipo_dato = Column(String(20))  # STRING, NUMBER, BOOLEAN, JSON
    editable = Column(Boolean, default=True)

    __table_args__ = (UniqueConstraint("empresa_id", "modulo", "parametro"),)
