"""
Schemas Pydantic para toda la aplicación.
Basado en los modelos SQLAlchemy de app/infrastructure/database/models.py
"""

from datetime import date, datetime, time
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


# SCHEMAS COMUNES


class PaginationParams(BaseModel):
    """Parámetros de paginación para listados."""

    page: int = Field(1, ge=1, description="Número de página")
    limit: int = Field(20, ge=1, le=100, description="Registros por página")


class PaginatedResponse(BaseModel):
    """Respuesta paginada genérica."""

    total: int = Field(..., description="Total de registros")
    page: int = Field(..., description="Página actual")
    pages: int = Field(..., description="Total de páginas")
    limit: int = Field(..., description="Registros por página")


class MessageResponse(BaseModel):
    """Respuesta simple con mensaje."""

    message: str
    success: bool = True


# SCHEMAS DE EMPRESA


class EmpresaBase(BaseModel):
    """Schema base para Empresa."""

    model_config = ConfigDict(from_attributes=True)

    ruc: str = Field(..., max_length=11, pattern=r"^\d{11}$")
    razon_social: str = Field(..., max_length=300)
    nombre_comercial: Optional[str] = Field(None, max_length=300)
    direccion_fiscal: Optional[str] = Field(None, max_length=500)
    ubigeo: Optional[str] = Field(None, max_length=6)
    departamento: Optional[str] = Field(None, max_length=100)
    provincia: Optional[str] = Field(None, max_length=100)
    distrito: Optional[str] = Field(None, max_length=100)
    urbanizacion: Optional[str] = Field(None, max_length=200)
    telefono: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    web: Optional[str] = Field(None, max_length=200)
    logo_url: Optional[str] = Field(None, max_length=500)
    usuario_sol: Optional[str] = Field(None, max_length=50)
    regimen_sunat: str = Field(default="GENERAL", max_length=50)
    representante_legal: Optional[str] = Field(None, max_length=300)
    tipo_contribuyente: Optional[str] = Field(None, max_length=50)
    estado_contribuyente: Optional[str] = Field(None, max_length=50)
    condicion_contribuyente: Optional[str] = Field(None, max_length=50)
    sistema_emision: str = Field(default="ONLINE", max_length=20)
    agente_retencion: bool = False
    agente_percepcion: bool = False
    buen_contribuyente: bool = False
    fecha_inicio_actividades: Optional[date] = None
    activo: bool = True


class EmpresaCreate(EmpresaBase):
    """Schema para crear Empresa."""

    clave_sol: Optional[str] = None
    password_certificado: Optional[str] = None


class EmpresaUpdate(BaseModel):
    """Schema para actualizar Empresa."""

    model_config = ConfigDict(from_attributes=True)

    razon_social: Optional[str] = Field(None, max_length=300)
    nombre_comercial: Optional[str] = Field(None, max_length=300)
    direccion_fiscal: Optional[str] = Field(None, max_length=500)
    telefono: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    web: Optional[str] = Field(None, max_length=200)
    logo_url: Optional[str] = Field(None, max_length=500)
    usuario_sol: Optional[str] = Field(None, max_length=50)
    clave_sol: Optional[str] = None
    password_certificado: Optional[str] = None
    regimen_sunat: Optional[str] = Field(None, max_length=50)
    representante_legal: Optional[str] = Field(None, max_length=300)
    activo: Optional[bool] = None


class EmpresaResponse(EmpresaBase):
    """Schema de respuesta para Empresa."""

    id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None


class EmpresaListResponse(BaseModel):
    """Schema para listado de Empresas."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    ruc: str
    razon_social: str
    nombre_comercial: Optional[str] = None
    activo: bool


# SCHEMAS DE ROL


class RolBase(BaseModel):
    """Schema base para Rol."""

    model_config = ConfigDict(from_attributes=True)

    codigo: str = Field(..., max_length=20)
    nombre: str = Field(..., max_length=50)
    descripcion: Optional[str] = Field(None, max_length=200)
    permisos: Dict[str, Any] = Field(default_factory=dict)
    nivel_acceso: int = Field(default=1, ge=1, le=10)
    activo: bool = True


class RolCreate(RolBase):
    """Schema para crear Rol."""

    pass


class RolUpdate(BaseModel):
    """Schema para actualizar Rol."""

    model_config = ConfigDict(from_attributes=True)

    nombre: Optional[str] = Field(None, max_length=50)
    descripcion: Optional[str] = Field(None, max_length=200)
    permisos: Optional[Dict[str, Any]] = None
    nivel_acceso: Optional[int] = Field(None, ge=1, le=10)
    activo: Optional[bool] = None


class RolResponse(RolBase):
    """Schema de respuesta para Rol."""

    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None


# SCHEMAS DE USUARIO


class UsuarioBase(BaseModel):
    """Schema base para Usuario."""

    model_config = ConfigDict(from_attributes=True)

    username: str = Field(..., max_length=50)
    email: Optional[str] = Field(None, max_length=100)
    nombres: Optional[str] = Field(None, max_length=100)
    apellidos: Optional[str] = Field(None, max_length=100)
    tipo_documento: str = Field(default="1", max_length=2)
    numero_documento: Optional[str] = Field(None, max_length=15)
    telefono: Optional[str] = Field(None, max_length=20)
    direccion: Optional[str] = Field(None, max_length=500)
    foto_url: Optional[str] = Field(None, max_length=500)
    rol_id: Optional[int] = None
    sucursal_id: Optional[int] = None
    almacen_id: Optional[int] = None
    caja_asignada_id: Optional[int] = None
    activo: bool = True
    verificado: bool = False


class UsuarioCreate(UsuarioBase):
    """Schema para crear Usuario.

    Para asignar un rol, se puede usar:
    - rol_id: ID numérico del rol (ej: 1, 2, 3)
    - rol_codigo: Código del rol (ej: 'SUPERADMIN', 'ADMIN', 'USER', 'VENDEDOR')

    Si se proporcionan ambos, se usa rol_id.
    """

    password: str = Field(..., min_length=6)
    empresa_id: UUID
    rol_codigo: Optional[str] = Field(
        None,
        max_length=20,
        description="Código del rol ej: 'ADMIN', 'USER', 'VENDEDOR'",
    )


class UsuarioUpdate(BaseModel):
    """Schema para actualizar Usuario.

    Para cambiar el rol, se puede usar:
    - rol_id: ID numérico del rol (ej: 1, 2, 3)
    - rol_codigo: Código del rol (ej: 'SUPERADMIN', 'ADMIN', 'USER', 'VENDEDOR')

    Si se proporcionan ambos, se usa rol_id.
    """

    model_config = ConfigDict(from_attributes=True)

    email: Optional[str] = Field(None, max_length=100)
    nombres: Optional[str] = Field(None, max_length=100)
    apellidos: Optional[str] = Field(None, max_length=100)
    telefono: Optional[str] = Field(None, max_length=20)
    direccion: Optional[str] = Field(None, max_length=500)
    foto_url: Optional[str] = Field(None, max_length=500)
    rol_id: Optional[int] = None
    rol_codigo: Optional[str] = Field(
        None,
        max_length=20,
        description="Código del rol ej: 'ADMIN', 'USER', 'VENDEDOR'",
    )
    sucursal_id: Optional[int] = None
    almacen_id: Optional[int] = None
    caja_asignada_id: Optional[int] = None
    activo: Optional[bool] = None


class UsuarioPasswordUpdate(BaseModel):
    """Schema para actualizar contraseña."""

    current_password: str
    new_password: str = Field(..., min_length=6)


class UsuarioResetPassword(BaseModel):
    """Schema para resetear contraseña."""

    token: str
    new_password: str = Field(..., min_length=6)


class UsuarioResponse(UsuarioBase):
    """Schema de respuesta para Usuario."""

    id: int
    empresa_id: Optional[UUID] = None
    requiere_cambio_password: Optional[bool] = None
    intentos_fallidos: Optional[int] = None
    bloqueado_hasta: Optional[datetime] = None
    ultimo_acceso: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


class UsuarioLogin(BaseModel):
    """Schema para login de usuario."""

    username: str
    password: str


class UsuarioLoginResponse(BaseModel):
    """Schema de respuesta para login."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    usuario: UsuarioResponse


class UsuarioListResponse(BaseModel):
    """Schema para listado básico de Usuarios."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: Optional[str] = None
    nombres: Optional[str] = None
    apellidos: Optional[str] = None
    rol_id: Optional[int] = None
    activo: bool


class UsuarioCompletoResponse(BaseModel):
    """Schema completo para listado de Usuarios (SUPERADMIN only).

    Incluye todos los campos del usuario para gestión completa.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: Optional[str] = None
    nombres: Optional[str] = None
    apellidos: Optional[str] = None
    tipo_documento: Optional[str] = None
    numero_documento: Optional[str] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    foto_url: Optional[str] = None
    empresa_id: Optional[UUID] = None
    rol_id: Optional[int] = None
    sucursal_id: Optional[int] = None
    almacen_id: Optional[int] = None
    caja_asignada_id: Optional[int] = None
    activo: bool
    verificado: bool
    requiere_cambio_password: Optional[bool] = None
    intentos_fallidos: Optional[int] = None
    bloqueado_hasta: Optional[datetime] = None
    ultimo_acceso: Optional[datetime] = None
    ultimo_cambio_password: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


# SCHEMAS DE SESIÓN


class SesionResponse(BaseModel):
    """Schema de respuesta para Sesión."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    usuario_id: int
    ip_address: Optional[str] = None
    dispositivo: Optional[str] = None
    ubicacion: Optional[str] = None
    inicio_sesion: datetime
    ultima_actividad: datetime
    expira_en: datetime
    activo: bool


# SCHEMAS DE SUCURSAL


class SucursalBase(BaseModel):
    """Schema base para Sucursal."""

    model_config = ConfigDict(from_attributes=True)

    codigo: str = Field(..., max_length=20)
    nombre: str = Field(..., max_length=200)
    direccion: Optional[str] = Field(None, max_length=500)
    ubigeo: Optional[str] = Field(None, max_length=6)
    telefono: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    responsable_id: Optional[int] = None
    es_principal: bool = False
    activo: bool = True


class SucursalCreate(SucursalBase):
    """Schema para crear Sucursal."""

    empresa_id: UUID


class SucursalUpdate(BaseModel):
    """Schema para actualizar Sucursal."""

    model_config = ConfigDict(from_attributes=True)

    codigo: Optional[str] = Field(None, max_length=20)
    nombre: Optional[str] = Field(None, max_length=200)
    direccion: Optional[str] = Field(None, max_length=500)
    telefono: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    responsable_id: Optional[int] = None
    es_principal: Optional[bool] = None
    activo: Optional[bool] = None


class SucursalResponse(SucursalBase):
    """Schema de respuesta para Sucursal."""

    id: int
    empresa_id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None


class SucursalListResponse(BaseModel):
    """Schema para listado de Sucursales."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo: str
    nombre: str
    es_principal: bool
    activo: bool


# SCHEMAS DE SERIE COMPROBANTE


class SerieComprobanteBase(BaseModel):
    """Schema base para Serie Comprobante."""

    model_config = ConfigDict(from_attributes=True)

    tipo_comprobante: str = Field(..., max_length=2)
    serie: str = Field(..., max_length=4)
    numero_actual: int = Field(default=0, ge=0)
    numero_inicio: int = Field(default=1, ge=1)
    numero_fin: int = Field(default=99999999)
    descripcion: Optional[str] = Field(None, max_length=200)
    por_defecto: bool = False
    contingencia: Optional[bool] = Field(False)
    activo: bool = True


class SerieComprobanteCreate(SerieComprobanteBase):
    """Schema para crear Serie Comprobante."""

    empresa_id: UUID
    sucursal_id: Optional[int] = None


class SerieComprobanteUpdate(BaseModel):
    """Schema para actualizar Serie Comprobante."""

    model_config = ConfigDict(from_attributes=True)

    numero_actual: Optional[int] = Field(None, ge=0)
    descripcion: Optional[str] = Field(None, max_length=200)
    por_defecto: Optional[bool] = None
    activo: Optional[bool] = None


class SerieComprobanteResponse(SerieComprobanteBase):
    """Schema de respuesta para Serie Comprobante."""

    id: int
    empresa_id: UUID
    sucursal_id: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


# SCHEMAS DE CATÁLOGOS SUNAT


class TipoAfectacionIGVResponse(BaseModel):
    """Schema de respuesta para Tipo de Afectación IGV."""

    model_config = ConfigDict(from_attributes=True)

    codigo: str
    descripcion: str
    tipo: str
    letra_tributo: Optional[str] = None
    codigo_tributo: Optional[str] = None
    nombre_tributo: Optional[str] = None
    tipo_tributo: Optional[str] = None
    gravado: bool
    oneroso: bool
    tasa_igv: Decimal
    activo: bool


class UnidadMedidaResponse(BaseModel):
    """Schema de respuesta para Unidad de Medida."""

    model_config = ConfigDict(from_attributes=True)

    codigo: str
    descripcion: str
    simbolo: Optional[str] = None
    tipo: Optional[str] = None


class MedioPagoBase(BaseModel):
    """Schema base para Medio de Pago."""

    model_config = ConfigDict(from_attributes=True)

    codigo: str = Field(..., max_length=3)
    descripcion: str = Field(..., max_length=100)
    tipo: Optional[str] = Field(None, max_length=50)
    requiere_referencia: bool = False
    requiere_banco: bool = False
    comision_porcentaje: Decimal = Field(default=Decimal("0"), ge=0)
    comision_fija: Decimal = Field(default=Decimal("0"), ge=0)
    cuenta_contable: Optional[str] = Field(None, max_length=20)
    activo: bool = True


class MedioPagoCreate(MedioPagoBase):
    """Schema para crear Medio de Pago."""

    pass


class MedioPagoUpdate(BaseModel):
    """Schema para actualizar Medio de Pago."""

    model_config = ConfigDict(from_attributes=True)

    descripcion: Optional[str] = Field(None, max_length=100)
    requiere_referencia: Optional[bool] = None
    requiere_banco: Optional[bool] = None
    comision_porcentaje: Optional[Decimal] = Field(None, ge=0)
    comision_fija: Optional[Decimal] = Field(None, ge=0)
    activo: Optional[bool] = None


class MedioPagoResponse(MedioPagoBase):
    """Schema de respuesta para Medio de Pago."""

    id: int


class SunatCatalogoResponse(BaseModel):
    """Schema de respuesta para Catálogo SUNAT."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo_tabla: str
    codigo_item: str
    descripcion: str
    descripcion_corta: Optional[str] = None
    valor_auxiliar: Optional[str] = None
    valor_adicional: Optional[str] = None
    orden: int
    estado: bool


# SCHEMAS DE CATEGORÍA


class CategoriaBase(BaseModel):
    """Schema base para Categoría."""

    model_config = ConfigDict(from_attributes=True)

    codigo: str = Field(..., max_length=20)
    nombre: str = Field(..., max_length=200)
    descripcion: Optional[str] = None
    nivel: int = Field(default=1, ge=1)
    ruta: Optional[str] = Field(None, max_length=500)
    imagen_url: Optional[str] = Field(None, max_length=500)
    orden: int = 0
    activo: bool = True


class CategoriaCreate(CategoriaBase):
    """Schema para crear Categoría."""

    empresa_id: UUID
    categoria_padre_id: Optional[int] = None


class CategoriaUpdate(BaseModel):
    """Schema para actualizar Categoría."""

    model_config = ConfigDict(from_attributes=True)

    codigo: Optional[str] = Field(None, max_length=20)
    nombre: Optional[str] = Field(None, max_length=200)
    descripcion: Optional[str] = None
    categoria_padre_id: Optional[int] = None
    imagen_url: Optional[str] = Field(None, max_length=500)
    orden: Optional[int] = None
    activo: Optional[bool] = None


class CategoriaResponse(CategoriaBase):
    """Schema de respuesta para Categoría."""

    id: int
    empresa_id: UUID
    categoria_padre_id: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    subcategorias: Optional[List["CategoriaResponse"]] = None


class CategoriaListResponse(BaseModel):
    """Schema para listado de Categorías."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo: str
    nombre: str
    nivel: int
    orden: int
    activo: bool


# SCHEMAS DE MARCA


class MarcaBase(BaseModel):
    """Schema base para Marca."""

    model_config = ConfigDict(from_attributes=True)

    codigo: str = Field(..., max_length=20)
    nombre: str = Field(..., max_length=200)
    descripcion: Optional[str] = None
    logo_url: Optional[str] = Field(None, max_length=500)
    activo: bool = True


class MarcaCreate(MarcaBase):
    """Schema para crear Marca."""

    empresa_id: UUID


class MarcaUpdate(BaseModel):
    """Schema para actualizar Marca."""

    model_config = ConfigDict(from_attributes=True)

    codigo: Optional[str] = Field(None, max_length=20)
    nombre: Optional[str] = Field(None, max_length=200)
    descripcion: Optional[str] = None
    logo_url: Optional[str] = Field(None, max_length=500)
    activo: Optional[bool] = None


class MarcaResponse(MarcaBase):
    """Schema de respuesta para Marca."""

    id: int
    empresa_id: UUID
    created_at: datetime


class MarcaListResponse(BaseModel):
    """Schema para listado de Marcas."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo: str
    nombre: str
    activo: bool


# SCHEMAS DE PRODUCTO


class ProductoBase(BaseModel):
    """Schema base para Producto."""

    model_config = ConfigDict(from_attributes=True)

    codigo: str = Field(..., max_length=50)
    codigo_barras: Optional[str] = Field(None, max_length=50)
    codigo_sunat: Optional[str] = Field(None, max_length=20)
    descripcion: str = Field(..., max_length=500)
    descripcion_corta: Optional[str] = Field(None, max_length=200)
    tipo_producto: str = Field(default="BIEN", max_length=20)
    es_servicio: bool = False
    precio_venta: Decimal = Field(..., gt=0)
    precio_compra: Optional[Decimal] = Field(None, ge=0)
    precio_venta_minimo: Optional[Decimal] = Field(None, ge=0)
    precio_venta_mayorista: Optional[Decimal] = Field(None, ge=0)
    precio_venta_especial: Optional[Decimal] = Field(None, ge=0)
    precio_especial: Optional[Decimal] = Field(None, ge=0)
    margen_ganancia: Optional[Decimal] = Field(None, ge=0)
    incluye_igv: bool = True
    stock_minimo: Decimal = Field(default=Decimal("0"), ge=0)
    stock_maximo: Decimal = Field(default=Decimal("0"), ge=0)
    codigo_afectacion_igv: str = Field(default="10", max_length=2)
    afecto_isc: bool = False
    tasa_isc: Decimal = Field(default=Decimal("0"), ge=0)
    sistema_isc: Optional[str] = Field(None, max_length=10)
    afecto_icbper: bool = False
    unidad_medida: str = Field(default="NIU", max_length=10)
    peso_kg: Optional[Decimal] = None
    volumen_m3: Optional[Decimal] = None
    control_lotes: bool = False
    control_series: bool = False
    producto_vencible: bool = False
    dias_vencimiento_alerta: int = 30
    permite_descuento: bool = True
    descuento_maximo: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    modelo: Optional[str] = Field(None, max_length=100)
    color: Optional[str] = Field(None, max_length=50)
    talla: Optional[str] = Field(None, max_length=20)
    material: Optional[str] = Field(None, max_length=100)
    imagen_principal: Optional[str] = Field(None, max_length=500)
    imagenes: List[str] = Field(default_factory=list)
    especificaciones: Dict[str, Any] = Field(default_factory=dict)
    favorito: bool = False
    activo: bool = True


class ProductoCreate(ProductoBase):
    """Schema para crear Producto."""

    empresa_id: UUID
    categoria_id: Optional[int] = None
    marca_id: Optional[int] = None


class ProductoUpdate(BaseModel):
    """Schema para actualizar Producto."""

    model_config = ConfigDict(from_attributes=True)

    codigo: Optional[str] = Field(None, max_length=50)
    codigo_barras: Optional[str] = Field(None, max_length=50)
    descripcion: Optional[str] = Field(None, max_length=500)
    descripcion_corta: Optional[str] = Field(None, max_length=200)
    categoria_id: Optional[int] = None
    marca_id: Optional[int] = None
    precio_venta: Optional[Decimal] = Field(None, gt=0)
    precio_minimo: Optional[Decimal] = Field(None, ge=0)
    precio_mayorista: Optional[Decimal] = Field(None, ge=0)
    precio_especial: Optional[Decimal] = Field(None, ge=0)
    margen_ganancia: Optional[Decimal] = Field(None, ge=0)
    incluye_igv: Optional[bool] = None
    stock_minimo: Optional[Decimal] = Field(None, ge=0)
    stock_maximo: Optional[Decimal] = Field(None, ge=0)
    codigo_afectacion_igv: Optional[str] = Field(None, max_length=2)
    afecto_isc: Optional[bool] = None
    afecto_icbper: Optional[bool] = None
    unidad_medida: Optional[str] = Field(None, max_length=10)
    control_lotes: Optional[bool] = None
    control_series: Optional[bool] = None
    producto_vencible: Optional[bool] = None
    permite_descuento: Optional[bool] = None
    descuento_maximo: Optional[Decimal] = Field(None, ge=0, le=100)
    imagen_principal: Optional[str] = Field(None, max_length=500)
    imagenes: Optional[List[str]] = None
    especificaciones: Optional[Dict[str, Any]] = None
    tags: Optional[List[str]] = None
    observaciones: Optional[str] = None
    favorito: Optional[bool] = None
    activo: Optional[bool] = None


class ProductoResponse(ProductoBase):
    """Schema de respuesta para Producto."""

    id: int
    empresa_id: UUID
    categoria_id: Optional[int] = None
    marca_id: Optional[int] = None
    stock_actual: Decimal
    stock_disponible: Decimal
    stock_reservado: Decimal
    costo_promedio: Decimal
    costo_ultima_compra: Decimal
    created_at: datetime
    updated_at: Optional[datetime] = None


class ProductoListResponse(BaseModel):
    """Schema para listado de Productos."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo: str
    descripcion: str
    precio_venta: Decimal
    stock_actual: Decimal
    tipo_producto: str
    es_servicio: bool
    activo: bool


# SCHEMAS DE ITEMS DE GASTO (NIIF - Separados de productos)


class ItemGastoBase(BaseModel):
    """Schema base para Items de Gasto."""

    model_config = ConfigDict(from_attributes=True)

    codigo: str = Field(
        ..., max_length=50, description="Codigo unico del item de gasto"
    )
    descripcion: str = Field(..., max_length=500, description="Descripcion completa")
    descripcion_corta: Optional[str] = Field(None, max_length=200)
    categoria_gasto: str = Field(
        default="GASTOS_ADMINISTRATIVOS",
        description="Categoria: GASTOS_ADMINISTRATIVOS, GASTOS_VENTAS, GASTOS_OPERACION, OTROS_GASTOS",
    )
    cuenta_contable: Optional[str] = Field(None, max_length=20)
    centro_costo: Optional[str] = Field(None, max_length=50)
    precio_estimado: Decimal = Field(default=Decimal("0"), ge=0)
    codigo_afectacion_igv: str = Field(default="10", max_length=2)
    unidad_medida: str = Field(default="NIU", max_length=10)
    observaciones: Optional[str] = None


class ItemGastoCreate(ItemGastoBase):
    """Schema para crear Item de Gasto."""

    empresa_id: Optional[UUID] = None


class ItemGastoUpdate(BaseModel):
    """Schema para actualizar Item de Gasto."""

    model_config = ConfigDict(from_attributes=True)

    descripcion: Optional[str] = Field(None, max_length=500)
    descripcion_corta: Optional[str] = Field(None, max_length=200)
    categoria_gasto: Optional[str] = None
    cuenta_contable: Optional[str] = Field(None, max_length=20)
    centro_costo: Optional[str] = Field(None, max_length=50)
    precio_estimado: Optional[Decimal] = Field(None, ge=0)
    codigo_afectacion_igv: Optional[str] = Field(None, max_length=2)
    unidad_medida: Optional[str] = Field(None, max_length=10)
    observaciones: Optional[str] = None
    activo: Optional[bool] = None


class ItemGastoResponse(ItemGastoBase):
    """Schema de respuesta para Item de Gasto."""

    id: int
    empresa_id: UUID
    activo: bool
    created_at: datetime
    updated_at: Optional[datetime] = None


class CategoriaGastoResponse(BaseModel):
    """Schema para categoria de gasto."""

    codigo: str
    nombre: str
    descripcion: str
    ejemplos: list[str]


# SCHEMAS DE ALMACÉN


class AlmacenBase(BaseModel):
    """Schema base para Almacén."""

    model_config = ConfigDict(from_attributes=True)

    codigo: str = Field(..., max_length=20)
    nombre: str = Field(..., max_length=200)
    direccion: Optional[str] = Field(None, max_length=500)
    ubigeo: Optional[str] = Field(None, max_length=6)
    responsable_id: Optional[int] = None
    tipo: str = Field(default="PRINCIPAL", max_length=50)
    capacidad_m3: Optional[Decimal] = None
    es_principal: bool = False
    activo: bool = True


class AlmacenCreate(AlmacenBase):
    """Schema para crear Almacén."""

    empresa_id: UUID
    sucursal_id: Optional[int] = None


class AlmacenUpdate(BaseModel):
    """Schema para actualizar Almacén."""

    model_config = ConfigDict(from_attributes=True)

    codigo: Optional[str] = Field(None, max_length=20)
    nombre: Optional[str] = Field(None, max_length=200)
    direccion: Optional[str] = Field(None, max_length=500)
    responsable_id: Optional[int] = None
    tipo: Optional[str] = Field(None, max_length=50)
    capacidad_m3: Optional[Decimal] = None
    es_principal: Optional[bool] = None
    activo: Optional[bool] = None


class AlmacenResponse(AlmacenBase):
    """Schema de respuesta para Almacén."""

    id: int
    empresa_id: UUID
    sucursal_id: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


class AlmacenListResponse(BaseModel):
    """Schema para listado de Almacenes."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo: str
    nombre: str
    es_principal: bool
    activo: bool


# SCHEMAS DE STOCK ALMACÉN


class StockAlmacenResponse(BaseModel):
    """Schema de respuesta para Stock por Almacén."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    producto_id: int
    almacen_id: int
    stock_actual: Decimal
    stock_minimo: Decimal
    stock_maximo: Decimal
    stock_disponible: Decimal
    stock_reservado: Decimal
    stock_transito: Decimal
    costo_promedio: Decimal
    ubicacion: Optional[str] = None
    pasillo: Optional[str] = None
    estante: Optional[str] = None
    nivel: Optional[str] = None


class StockAlmacenUpdate(BaseModel):
    """Schema para actualizar Stock de Almacén."""

    stock_minimo: Optional[Decimal] = Field(None, ge=0)
    stock_maximo: Optional[Decimal] = Field(None, ge=0)
    ubicacion: Optional[str] = Field(None, max_length=100)
    pasillo: Optional[str] = Field(None, max_length=20)
    estante: Optional[str] = Field(None, max_length=20)
    nivel: Optional[str] = Field(None, max_length=20)


# SCHEMAS DE LOTE


class LoteBase(BaseModel):
    """Schema base para Lote."""

    model_config = ConfigDict(from_attributes=True)

    numero_lote: str = Field(..., max_length=50)
    fecha_produccion: Optional[date] = None
    fecha_vencimiento: Optional[date] = None
    stock_inicial: Decimal = Field(default=Decimal("0"), ge=0)
    costo_unitario: Optional[Decimal] = None
    proveedor_id: Optional[int] = None
    estado: str = Field(default="ACTIVO", max_length=20)
    observaciones: Optional[str] = None
    activo: bool = True


class LoteCreate(LoteBase):
    """Schema para crear Lote."""

    producto_id: int
    almacen_id: int


class LoteUpdate(BaseModel):
    """Schema para actualizar Lote."""

    model_config = ConfigDict(from_attributes=True)

    fecha_vencimiento: Optional[date] = None
    estado: Optional[str] = Field(None, max_length=20)
    observaciones: Optional[str] = None
    activo: Optional[bool] = None


class LoteResponse(LoteBase):
    """Schema de respuesta para Lote."""

    id: int
    producto_id: int
    almacen_id: int
    stock_actual: Decimal
    compra_id: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


class LoteListResponse(BaseModel):
    """Schema para listado de Lotes."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    numero_lote: str
    fecha_vencimiento: Optional[date] = None
    stock_actual: Decimal
    estado: str


# SCHEMAS DE CLIENTE


class ClienteBase(BaseModel):
    """Schema base para Cliente."""

    model_config = ConfigDict(from_attributes=True)

    codigo: Optional[str] = Field(None, max_length=20)
    tipo_documento: str = Field(..., max_length=2)
    numero_documento: str = Field(..., max_length=15)
    razon_social: str = Field(..., max_length=300)
    nombre_comercial: Optional[str] = Field(None, max_length=300)
    nombres: Optional[str] = Field(None, max_length=200)
    apellido_paterno: Optional[str] = Field(None, max_length=100)
    apellido_materno: Optional[str] = Field(None, max_length=100)
    direccion: Optional[str] = Field(None, max_length=500)
    direccion_completa: Optional[str] = None
    ubigeo: Optional[str] = Field(None, max_length=6)
    departamento: Optional[str] = Field(None, max_length=100)
    provincia: Optional[str] = Field(None, max_length=100)
    distrito: Optional[str] = Field(None, max_length=100)
    referencia: Optional[str] = Field(None, max_length=300)
    telefono: Optional[str] = Field(None, max_length=20)
    celular: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    fecha_nacimiento: Optional[date] = None
    sexo: Optional[str] = Field(None, max_length=1)
    estado_civil: Optional[str] = Field(None, max_length=20)
    profesion: Optional[str] = Field(None, max_length=100)
    segmento: Optional[str] = Field(None, max_length=50)
    clasificacion: Optional[str] = Field(None, max_length=50)
    vendedor_asignado_id: Optional[int] = None
    limite_credito: Decimal = Field(default=Decimal("0"), ge=0)
    dias_credito: int = Field(default=0, ge=0)
    descuento_permitido: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    lista_precio: str = Field(default="REGULAR", max_length=50)
    tipo_cliente: str = Field(default="REGULAR", max_length=50)
    origen: Optional[str] = Field(None, max_length=50)
    contactos: List[Dict[str, Any]] = Field(default_factory=list)
    observaciones: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    activo: bool = True


class ClienteCreate(ClienteBase):
    """Schema para crear Cliente."""

    empresa_id: UUID


class ClienteUpdate(BaseModel):
    """Schema para actualizar Cliente."""

    model_config = ConfigDict(from_attributes=True)

    codigo: Optional[str] = Field(None, max_length=20)
    razon_social: Optional[str] = Field(None, max_length=300)
    nombre_comercial: Optional[str] = Field(None, max_length=300)
    direccion: Optional[str] = Field(None, max_length=500)
    telefono: Optional[str] = Field(None, max_length=20)
    celular: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    vendedor_asignado_id: Optional[int] = None
    limite_credito: Optional[Decimal] = Field(None, ge=0)
    dias_credito: Optional[int] = Field(None, ge=0)
    descuento_permitido: Optional[Decimal] = Field(None, ge=0, le=100)
    lista_precio: Optional[str] = Field(None, max_length=50)
    contactos: Optional[List[Dict[str, Any]]] = None
    observaciones: Optional[str] = None
    tags: Optional[List[str]] = None
    activo: Optional[bool] = None


class ClienteResponse(ClienteBase):
    """Schema de respuesta para Cliente."""

    id: int
    empresa_id: UUID
    credito_disponible: Decimal
    credito_utilizado: Decimal
    fecha_primera_compra: Optional[date] = None
    fecha_ultima_compra: Optional[date] = None
    total_compras: Decimal
    cantidad_compras: int
    promedio_compra: Decimal
    created_at: datetime
    updated_at: Optional[datetime] = None


class ClienteListResponse(BaseModel):
    """Schema para listado de Clientes."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    numero_documento: str
    razon_social: str
    telefono: Optional[str] = None
    email: Optional[str] = None
    activo: bool


# SCHEMAS DE PROVEEDOR


class ProveedorBase(BaseModel):
    """Schema base para Proveedor."""

    model_config = ConfigDict(from_attributes=True)

    codigo: Optional[str] = Field(None, max_length=20)
    numero_documento: str = Field(..., max_length=11, pattern=r"^\d{11}$", alias="ruc")
    razon_social: str = Field(..., max_length=300)
    nombre_comercial: Optional[str] = Field(None, max_length=300)
    direccion: Optional[str] = Field(None, max_length=500)
    ubigeo: Optional[str] = Field(None, max_length=6)
    telefono: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    contacto_nombre: Optional[str] = Field(None, max_length=200)
    contacto_cargo: Optional[str] = Field(None, max_length=100)
    contacto_telefono: Optional[str] = Field(None, max_length=20)
    contacto_email: Optional[str] = Field(None, max_length=100)
    banco: Optional[str] = Field(None, max_length=100)
    cuenta_bancaria: Optional[str] = Field(None, max_length=50)
    cuenta_interbancaria: Optional[str] = Field(None, max_length=50)
    moneda_preferida: str = Field(default="PEN", max_length=3)
    dias_credito: int = Field(default=0, ge=0)
    limite_credito: Decimal = Field(default=Decimal("0"), ge=0)
    calificacion: int = Field(default=0, ge=0, le=5)
    tipo_proveedor: Optional[str] = Field(None, max_length=50)
    observaciones: Optional[str] = None
    activo: bool = True


class ProveedorCreate(ProveedorBase):
    """Schema para crear Proveedor."""

    empresa_id: UUID


class ProveedorUpdate(BaseModel):
    """Schema para actualizar Proveedor."""

    model_config = ConfigDict(from_attributes=True)

    codigo: Optional[str] = Field(None, max_length=20)
    razon_social: Optional[str] = Field(None, max_length=300)
    nombre_comercial: Optional[str] = Field(None, max_length=300)
    direccion: Optional[str] = Field(None, max_length=500)
    telefono: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    contacto_nombre: Optional[str] = Field(None, max_length=200)
    contacto_cargo: Optional[str] = Field(None, max_length=100)
    contacto_telefono: Optional[str] = Field(None, max_length=20)
    contacto_email: Optional[str] = Field(None, max_length=100)
    banco: Optional[str] = Field(None, max_length=100)
    cuenta_bancaria: Optional[str] = Field(None, max_length=50)
    cuenta_interbancaria: Optional[str] = Field(None, max_length=50)
    dias_credito: Optional[int] = Field(None, ge=0)
    limite_credito: Optional[Decimal] = Field(None, ge=0)
    calificacion: Optional[int] = Field(None, ge=0, le=5)
    tipo_proveedor: Optional[str] = Field(None, max_length=50)
    observaciones: Optional[str] = None
    activo: Optional[bool] = None


class ProveedorResponse(ProveedorBase):
    """Schema de respuesta para Proveedor."""

    id: int
    empresa_id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None


class ProveedorListResponse(BaseModel):
    """Schema para listado de Proveedores."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    numero_documento: str = Field(alias="ruc")
    razon_social: str
    telefono: Optional[str] = None
    email: Optional[str] = None
    activo: bool


# Continúa en la siguiente parte...


# SCHEMAS DE VENTA


class DetalleVentaCreate(BaseModel):
    """Schema para crear Detalle de Venta."""

    producto_id: int
    cantidad: Decimal = Field(..., gt=0)
    precio_unitario: Decimal = Field(..., gt=0)
    descuento_porcentaje: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    codigo_afectacion_igv: str = Field(default="10", max_length=2)
    es_gratuito: bool = False
    lote_id: Optional[int] = None
    observaciones: Optional[str] = None


class DetalleVentaResponse(BaseModel):
    """Schema de respuesta para Detalle de Venta."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    numero_item: int
    producto_id: Optional[int] = None
    codigo_producto: Optional[str] = None
    descripcion: str
    cantidad: Decimal
    unidad_medida: str
    precio_unitario: Decimal
    valor_unitario: Decimal
    codigo_afectacion_igv: str
    porcentaje_igv: Decimal
    descuento_item: Decimal
    subtotal: Decimal
    igv: Decimal
    isc: Decimal
    icbper: Decimal
    total: Decimal
    es_gratuito: bool
    lote_id: Optional[int] = None


class VentaBase(BaseModel):
    """Schema base para Venta."""

    model_config = ConfigDict(from_attributes=True)

    tipo_comprobante: str = Field(..., max_length=2)
    serie: str = Field(..., max_length=4)
    numero: Optional[str] = Field(None, max_length=8)
    cliente_id: int
    tipo_documento_cliente: str = Field(..., max_length=2)
    numero_documento_cliente: str = Field(..., max_length=15)
    nombre_cliente: str = Field(..., max_length=300)
    direccion_cliente: Optional[str] = Field(None, max_length=500)
    email_cliente: Optional[str] = Field(None, max_length=100)
    telefono_cliente: Optional[str] = Field(None, max_length=20)
    moneda: str = Field(default="PEN", max_length=3)
    tipo_cambio: Decimal = Field(default=Decimal("1.0000"), gt=0)
    forma_pago: str = Field(default="01", max_length=2)
    tipo_pago: str = Field(default="CONTADO", max_length=20)
    descuento_global: Decimal = Field(default=Decimal("0"), ge=0)
    descuento_porcentaje: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    tipo_operacion: str = Field(default="0101", max_length=4)
    placa_vehiculo: Optional[str] = Field(None, max_length=10)
    orden_compra: Optional[str] = Field(None, max_length=50)
    guia_remision: Optional[str] = Field(None, max_length=50)
    condiciones_pago: Optional[str] = Field(None, max_length=200)
    observaciones: Optional[str] = None
    notas_internas: Optional[str] = None
    almacen_id: Optional[int] = None
    vendedor_id: Optional[int] = None


class VentaCreate(VentaBase):
    """Schema para crear Venta."""

    empresa_id: UUID
    sucursal_id: int
    detalles: List[DetalleVentaCreate] = Field(..., min_length=1)


class VentaUpdate(BaseModel):
    """Schema para actualizar Venta."""

    model_config = ConfigDict(from_attributes=True)

    estado: Optional[str] = Field(None, max_length=20)
    observaciones: Optional[str] = None
    notas_internas: Optional[str] = None


class VentaResponse(VentaBase):
    """Schema de respuesta para Venta."""

    id: int
    empresa_id: UUID
    sucursal_id: int
    fecha_emision: datetime
    hora_emision: time
    numero_correlativo_interno: Optional[int] = None
    subtotal_gravado: Decimal
    igv_gravado: Decimal
    subtotal_exonerado: Decimal
    subtotal_inafecto: Decimal
    subtotal_gratuito: Decimal
    isc: Decimal
    icbper: Decimal
    total_otros_cargos: Decimal
    redondeo: Decimal
    importe_total: Decimal
    total_letras: Optional[str] = None
    estado: str
    estado_sunat: Optional[str] = None
    pdf_url: Optional[str] = None
    codigo_qr: Optional[str] = None
    anulado: bool
    motivo_anulacion: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    detalles: List[DetalleVentaResponse]


class VentaListResponse(BaseModel):
    """Schema para listado de Ventas."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    serie: str
    numero: str
    fecha_emision: datetime
    nombre_cliente: str
    importe_total: Decimal
    estado: str
    anulado: bool


# SCHEMAS DE PAGO VENTA


class PagoVentaCreate(BaseModel):
    """Schema para crear Pago de Venta."""

    medio_pago_id: int
    monto: Decimal = Field(..., gt=0)
    monto_recibido: Optional[Decimal] = Field(None, gt=0)
    referencia: Optional[str] = Field(None, max_length=100)
    banco: Optional[str] = Field(None, max_length=100)
    numero_operacion: Optional[str] = Field(None, max_length=50)
    fecha_operacion: Optional[date] = None
    observaciones: Optional[str] = None


class PagoVentaResponse(BaseModel):
    """Schema de respuesta para Pago de Venta."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    venta_id: int
    medio_pago_id: int
    monto: Decimal
    vuelto: Decimal
    referencia: Optional[str] = None
    banco: Optional[str] = None
    numero_operacion: Optional[str] = None
    estado: str
    created_at: datetime


# SCHEMAS DE CAJA


class CajaBase(BaseModel):
    """Schema base para Caja."""

    model_config = ConfigDict(from_attributes=True)

    codigo: str = Field(..., max_length=20)
    nombre: str = Field(..., max_length=100)
    descripcion: Optional[str] = None
    tipo: str = Field(default="PRINCIPAL", max_length=50)
    moneda: str = Field(default="PEN", max_length=3)
    activo: bool = True


class CajaCreate(CajaBase):
    """Schema para crear Caja."""

    empresa_id: UUID
    sucursal_id: int


class CajaUpdate(BaseModel):
    """Schema para actualizar Caja."""

    model_config = ConfigDict(from_attributes=True)

    nombre: Optional[str] = Field(None, max_length=100)
    descripcion: Optional[str] = None
    activo: Optional[bool] = None


class CajaResponse(CajaBase):
    """Schema de respuesta para Caja."""

    id: int
    empresa_id: UUID
    sucursal_id: int
    saldo_inicial: Decimal
    saldo_actual: Decimal
    total_ingresos: Decimal
    total_egresos: Decimal
    estado: str
    fecha_apertura: Optional[datetime] = None
    fecha_cierre: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


class CajaListResponse(BaseModel):
    """Schema para listado de Cajas."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo: str
    nombre: str
    estado: str
    activo: bool


class CajaOperacion(BaseModel):
    """Schema para apertura de caja."""

    monto_apertura: Decimal = Field(..., ge=0)
    observaciones: Optional[str] = None


class CajaCierre(BaseModel):
    """Schema para cierre de caja."""

    monto_cierre: Decimal = Field(..., ge=0)
    observaciones: Optional[str] = None
    detalle_billetes: Optional[Dict[str, int]] = None
    detalle_monedas: Optional[Dict[str, int]] = None


# SCHEMAS DE MOVIMIENTO CAJA


class MovimientoCajaCreate(BaseModel):
    """Schema para crear Movimiento de Caja."""

    tipo_movimiento: str = Field(..., max_length=20)  # INGRESO, EGRESO
    concepto: str = Field(..., max_length=200)
    monto: Decimal = Field(..., gt=0)
    medio_pago_id: Optional[int] = None
    referencia: Optional[str] = Field(None, max_length=100)
    categoria_movimiento: Optional[str] = Field(None, max_length=50)
    observaciones: Optional[str] = None


class MovimientoCajaResponse(BaseModel):
    """Schema de respuesta para Movimiento de Caja."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    caja_id: int
    tipo_movimiento: str
    concepto: str
    monto: Decimal
    saldo_anterior: Decimal
    saldo_actual: Decimal
    fecha: datetime
    created_at: datetime


# SCHEMAS DE COMPRA


class DetalleCompraCreate(BaseModel):
    """Schema para crear Detalle de Compra.

    Soporta tanto productos como items de gasto (servicios).
    Según NIIF, los gastos operativos se registran por separado.
    """

    tipo_item: str = Field(
        default="PRODUCTO", max_length=20, description="PRODUCTO o GASTO"
    )
    producto_id: Optional[int] = Field(
        None, description="ID del producto (alias de referencia_id para compatibilidad)"
    )
    referencia_id: Optional[int] = Field(
        None, description="ID del producto o item de gasto"
    )
    descripcion: str = Field(..., max_length=500)
    cantidad: Decimal = Field(..., gt=0)
    precio_unitario: Decimal = Field(..., gt=0)
    valor_unitario: Optional[Decimal] = Field(None, gt=0)
    codigo_afectacion_igv: str = Field(default="10", max_length=2)
    descuento: Decimal = Field(default=Decimal("0"), ge=0)
    almacen_id: Optional[int] = None
    numero_lote: Optional[str] = Field(None, max_length=50)
    fecha_produccion: Optional[date] = None
    fecha_vencimiento: Optional[date] = None
    observaciones: Optional[str] = None
    # Campos específicos para gastos
    cuenta_contable: Optional[str] = Field(
        None, max_length=20, description="Cuenta contable para gastos (PCGE)"
    )
    centro_costo: Optional[str] = Field(None, max_length=50)

    def model_dump(self, *args, **kwargs):
        data = super().model_dump(*args, **kwargs)
        # Si producto_id está presente, usarlo como referencia_id
        if data.get("producto_id") is not None and data.get("referencia_id") is None:
            data["referencia_id"] = data["producto_id"]
        return data


class DetalleCompraResponse(BaseModel):
    """Schema de respuesta para Detalle de Compra."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    linea: int = Field(..., alias="numero_item")
    tipo_item: str = Field(default="PRODUCTO", description="PRODUCTO o GASTO")
    referencia_id: Optional[int] = None
    producto_id: Optional[int] = None
    codigo_producto: Optional[str] = None
    descripcion: str
    cantidad: Decimal
    cantidad_recibida: Decimal
    unidad_medida: str
    precio_unitario: Decimal
    valor_unitario: Decimal
    descuento: Decimal
    subtotal: Decimal
    total_igv: Decimal = Field(default=Decimal("0"))
    total_linea: Decimal
    cuenta_contable: Optional[str] = None
    centro_costo: Optional[str] = None


class TipoCompra(str, Enum):
    """Tipos de compra según su origen/contabilidad."""

    PRODUCTO = (
        "PRODUCTO"  # Compra de bienes para inventario (afecta kardex, costo promedio)
    )
    UTILES = (
        "UTILES"  # Útiles de oficina (origen inventario pero se registra como gasto)
    )
    SERVICIO = "SERVICIO"  # Servicios/suministros (gasto directo, no afecta inventario)


class OrigenCompra(str, Enum):
    """Origen de la compra."""

    INVENTARIO = "INVENTARIO"  # Compra para almacén
    SUMINISTROS = "SUMINISTROS"  # Gastos de operación


class CompraBase(BaseModel):
    """Schema base para Compra."""

    model_config = ConfigDict(from_attributes=True)

    tipo_comprobante: str = Field(..., max_length=2)
    serie: str = Field(..., max_length=4)
    numero: str = Field(..., max_length=8)
    fecha_emision: date
    fecha_recepcion: Optional[date] = None
    fecha_vencimiento: Optional[date] = None
    proveedor_id: int
    orden_compra: Optional[str] = Field(None, max_length=50)
    guia_remision: Optional[str] = Field(None, max_length=50)
    almacen_destino_id: Optional[int] = None

    # Clasificación de la compra
    tipo_compra: TipoCompra = Field(
        default=TipoCompra.PRODUCTO,
        description="PRODUCTO: bienes para inventario (costo promedio), UTILES: útiles oficina (gasto), SERVICIO: servicios/suministros",
    )
    origen_compra: OrigenCompra = Field(
        default=OrigenCompra.INVENTARIO,
        description="INVENTARIO: afecta kardex, SUMINISTROS: gasto directo",
    )

    # Totales
    total_gravado: Decimal = Field(
        default=Decimal("0"), max_digits=15, decimal_places=2
    )
    total_exonerado: Decimal = Field(
        default=Decimal("0"), max_digits=15, decimal_places=2
    )
    total_inafecto: Decimal = Field(
        default=Decimal("0"), max_digits=15, decimal_places=2
    )
    total_igv: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)
    total_isc: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)
    total_icbper: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)
    total_otros_cargos: Decimal = Field(
        default=Decimal("0"), max_digits=15, decimal_places=2
    )
    descuento_global: Decimal = Field(
        default=Decimal("0"), max_digits=15, decimal_places=2
    )
    total_descuentos: Decimal = Field(
        default=Decimal("0"), max_digits=15, decimal_places=2
    )
    importe_total: Decimal = Field(..., ge=0, max_digits=15, decimal_places=2)

    # Moneda y tipo cambio
    moneda: str = Field(default="PEN", max_length=3)
    tipo_cambio: Decimal = Field(
        default=Decimal("1.0000"), max_digits=10, decimal_places=6
    )

    # Forma de pago
    forma_pago: str = Field(default="CONTADO", max_length=20)
    estado_pago: str = Field(default="PENDIENTE", max_length=20)

    # Detracciones y Retenciones
    detraccion_aplicable: bool = False
    monto_detraccion: Optional[Decimal] = Field(None, max_digits=15, decimal_places=2)
    retencion_aplicable: bool = False
    monto_retencion: Optional[Decimal] = Field(None, max_digits=15, decimal_places=2)

    # Estado
    estado: str = Field(default="REGISTRADO", max_length=20)
    anulado: bool = False
    fecha_anulacion: Optional[datetime] = None

    # Contabilidad
    asiento_id: Optional[int] = None

    # Auditoría
    observaciones: Optional[str] = None
    usuario_id: Optional[int] = None


class CompraCreate(CompraBase):
    """Schema para crear Compra."""

    empresa_id: UUID
    sucursal_id: int
    detalles: Optional[List[DetalleCompraCreate]] = Field(None, min_length=1)
    # Alias para compatibilidad con tests existentes
    items: Optional[List[DetalleCompraCreate]] = Field(None, min_length=1)
    total: Optional[Decimal] = Field(None, ge=0)

    # Caja para pagos en efectivo/contado
    caja_id: Optional[int] = Field(
        None, description="ID de la caja para pagos en efectivo/contado"
    )

    @model_validator(mode="before")
    @classmethod
    def map_fields(cls, data):
        if isinstance(data, dict):
            # Map "total" to "importe_total"
            if "total" in data and "importe_total" not in data:
                data["importe_total"] = data.pop("total")
            # Map "items" to "detalles"
            if "items" in data and "detalles" not in data:
                data["detalles"] = data.pop("items")
        return data


class CompraUpdate(BaseModel):
    """Schema para actualizar Compra."""

    model_config = ConfigDict(from_attributes=True)

    estado: Optional[str] = Field(None, max_length=20)
    estado_pago: Optional[str] = Field(None, max_length=20)
    anulado: Optional[bool] = None
    fecha_anulacion: Optional[datetime] = None
    observaciones: Optional[str] = None


class CompraResponse(CompraBase):
    """Schema de respuesta para Compra."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    empresa_id: UUID
    sucursal_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    detalles: List[DetalleCompraResponse]


class CompraListResponse(BaseModel):
    """Schema para listado de Compras."""

    model_config = ConfigDict(from_attributes=True, extra="allow")

    id: int
    serie: str
    numero: str
    fecha_emision: date
    razon_social_proveedor: Optional[str] = Field(default=None)
    importe_total: Decimal
    estado: str
    estado_pago: str
    anulado: bool


# SCHEMAS DE CREDITO


class CreditoResponse(BaseModel):
    """Schema de respuesta para Credito."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    venta_id: int
    cliente_id: int
    monto_total: Decimal
    monto_pagado: Decimal
    monto_pendiente: Decimal
    monto_mora: Decimal
    fecha_credito: date
    fecha_vencimiento: date
    dias_credito: int
    dias_vencido: int
    estado: str
    calificacion: Optional[str] = None


class CuotaCreditoResponse(BaseModel):
    """Schema de respuesta para Cuota de Credito."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    credito_id: int
    numero_cuota: int
    monto_cuota: Decimal
    monto_capital: Decimal
    monto_interes: Decimal
    monto_mora: Decimal
    fecha_vencimiento: date
    monto_pagado: Decimal
    monto_pendiente: Decimal
    estado: str
    fecha_pago: Optional[datetime] = None


class PagoCreditoCreate(BaseModel):
    """Schema para crear Pago de Credito."""

    cuota_id: Optional[int] = None
    medio_pago_id: int
    monto: Decimal = Field(..., gt=0)
    referencia: Optional[str] = Field(None, max_length=100)
    banco: Optional[str] = Field(None, max_length=100)
    numero_operacion: Optional[str] = Field(None, max_length=50)
    fecha_operacion: Optional[date] = None
    observaciones: Optional[str] = None


class PagoCreditoResponse(BaseModel):
    """Schema de respuesta para Pago de Credito."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    credito_id: int
    cuota_id: Optional[int] = None
    monto: Decimal
    monto_capital: Decimal
    monto_interes: Decimal
    monto_mora: Decimal
    fecha_pago: datetime
    recibo_numero: Optional[str] = None


# SCHEMAS DE NOTA CREDITO


class DetalleNotaCreditoCreate(BaseModel):
    """Schema para crear Detalle de Nota de Credito."""

    producto_id: Optional[int] = None
    descripcion: str = Field(..., max_length=500)
    cantidad: Decimal = Field(..., gt=0)
    precio_unitario: Decimal = Field(..., gt=0)
    codigo_afectacion_igv: str = Field(..., max_length=2)
    lote_id: Optional[int] = None


class DetalleNotaCreditoResponse(BaseModel):
    """Schema de respuesta para Detalle de Nota de Credito."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    numero_item: int
    producto_id: Optional[int] = None
    codigo_producto: Optional[str] = None
    descripcion: str
    cantidad: Decimal
    unidad_medida: str
    precio_unitario: Decimal
    valor_unitario: Decimal
    subtotal: Decimal
    igv: Decimal
    total: Decimal
    lote_id: Optional[int] = None


class NotaCreditoCreate(BaseModel):
    """Schema para crear Nota de Credito."""

    empresa_id: UUID
    sucursal_id: int
    serie: str = Field(..., max_length=4)
    venta_id: int
    tipo_comprobante_afectado: str = Field(..., max_length=2)
    serie_afectado: str = Field(..., max_length=4)
    numero_afectado: str = Field(..., max_length=8)
    fecha_emision_afectado: date
    tipo_nota: str = Field(..., max_length=2)
    codigo_motivo: Optional[str] = Field(None, max_length=10)
    motivo: str = Field(..., max_length=500)
    descripcion_motivo: Optional[str] = None
    cliente_id: int
    tipo_documento_cliente: str = Field(..., max_length=2)
    numero_documento_cliente: str = Field(..., max_length=15)
    nombre_cliente: str = Field(..., max_length=300)
    moneda: str = Field(default="PEN", max_length=3)
    tipo_cambio: Decimal = Field(default=Decimal("1.0000"))
    observaciones: Optional[str] = None
    detalles: List[DetalleNotaCreditoCreate] = Field(..., min_length=1)


class NotaCreditoResponse(BaseModel):
    """Schema de respuesta para Nota de Credito."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    empresa_id: UUID
    sucursal_id: int
    fecha_emision: datetime
    serie: str
    numero: str
    venta_id: int
    tipo_nota: str
    motivo: str
    subtotal_gravado: Decimal
    igv_gravado: Decimal
    subtotal_exonerado: Decimal
    subtotal_inafecto: Decimal
    importe_total: Decimal
    estado: str
    estado_sunat: Optional[str] = None
    pdf_url: Optional[str] = None


# SCHEMAS DE GUIA REMISION


class DetalleGuiaRemisionCreate(BaseModel):
    """Schema para crear Detalle de Guia de Remision."""

    producto_id: Optional[int] = None
    descripcion: str = Field(..., max_length=500)
    cantidad: Decimal = Field(..., gt=0)
    unidad_medida: str = Field(default="NIU", max_length=10)
    peso_unitario: Optional[Decimal] = None
    lote_id: Optional[int] = None


class DetalleGuiaRemisionResponse(BaseModel):
    """Schema de respuesta para Detalle de Guia de Remision."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    numero_item: int
    producto_id: Optional[int] = None
    codigo_producto: Optional[str] = None
    descripcion: str
    cantidad: Decimal
    unidad_medida: str
    peso_unitario: Optional[Decimal] = None


class GuiaRemisionCreate(BaseModel):
    """Schema para crear Guia de Remision."""

    empresa_id: UUID
    serie: str = Field(..., max_length=4)
    fecha_emision: date
    tipo_guia: str = Field(default="09", max_length=2)
    motivo_traslado: str = Field(..., max_length=2)
    descripcion_motivo: Optional[str] = Field(None, max_length=300)
    peso_bruto_total: Optional[Decimal] = None
    numero_bultos: Optional[int] = None
    tipo_transporte: str = Field(default="01", max_length=2)
    fecha_inicio_traslado: date
    cliente_id: int
    tipo_documento_destinatario: Optional[str] = Field(None, max_length=2)
    numero_documento_destinatario: Optional[str] = Field(None, max_length=15)
    nombre_destinatario: Optional[str] = Field(None, max_length=300)
    direccion_partida: str = Field(..., max_length=500)
    ubigeo_partida: Optional[str] = Field(None, max_length=6)
    direccion_llegada: str = Field(..., max_length=500)
    ubigeo_llegada: Optional[str] = Field(None, max_length=6)
    transportista_ruc: Optional[str] = Field(None, max_length=11)
    transportista_nombre: Optional[str] = Field(None, max_length=300)
    transportista_placa: Optional[str] = Field(None, max_length=10)
    conductor_tipo_doc: Optional[str] = Field(None, max_length=2)
    conductor_numero_doc: Optional[str] = Field(None, max_length=15)
    conductor_nombres: Optional[str] = Field(None, max_length=300)
    conductor_licencia: Optional[str] = Field(None, max_length=20)
    modalidad_traslado: Optional[str] = Field(None, max_length=2)
    venta_id: Optional[int] = None
    observaciones: Optional[str] = None
    detalles: List[DetalleGuiaRemisionCreate] = Field(..., min_length=1)


class GuiaRemisionResponse(BaseModel):
    """Schema de respuesta para Guia de Remision."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    empresa_id: UUID
    serie: str
    numero: str
    fecha_emision: date
    motivo_traslado: str
    peso_bruto_total: Optional[Decimal] = None
    numero_bultos: Optional[int] = None
    estado: str
    estado_sunat: Optional[str] = None
    pdf_url: Optional[str] = None
    created_at: datetime


# SCHEMAS DE RESUMEN DIARIO SUNAT


class ResumenDiarioResponse(BaseModel):
    """Schema de respuesta para Resumen Diario SUNAT."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    empresa_id: UUID
    fecha_referencia: date
    identificador: str
    tipo_resumen: str
    cantidad_documentos: int
    monto_total: Decimal
    estado: str
    ticket_sunat: Optional[str] = None
    fecha_envio: Optional[datetime] = None
    fecha_aceptacion: Optional[datetime] = None
    created_at: datetime


# SCHEMAS DE COMUNICACION DE BAJA


class ComunicacionBajaResponse(BaseModel):
    """Schema de respuesta para Comunicacion de Baja."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    empresa_id: UUID
    fecha_referencia: date
    identificador: str
    cantidad_documentos: int
    estado: str
    ticket_sunat: Optional[str] = None
    fecha_envio: Optional[datetime] = None
    created_at: datetime


# SCHEMAS DE KARDEX


class KardexResponse(BaseModel):
    """Schema de respuesta para Kardex."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    producto_id: int
    almacen_id: int
    fecha: datetime
    tipo_movimiento: str
    tipo_documento: Optional[str] = None
    numero_documento: Optional[str] = None
    cantidad_entrada: Decimal
    cantidad_salida: Decimal
    cantidad_saldo: Decimal
    costo_unitario: Optional[Decimal] = None
    costo_total_entrada: Optional[Decimal] = None
    costo_total_salida: Optional[Decimal] = None
    costo_saldo: Optional[Decimal] = None
    referencia: Optional[str] = None
    observaciones: Optional[str] = None
    created_at: datetime


# Forward references para relaciones recursivas
CategoriaResponse.model_rebuild()


# SCHEMAS EXPAND (Refactorización RESTful)


class ValidationErrorExpand(BaseModel):
    """Error de validación con detalles expandibles."""

    loc: List[str]
    msg: str
    type: str
    ctx: Optional[Dict[str, Any]] = None


class HTTPValidationErrorExpand(BaseModel):
    """Error HTTP de validación con estructura expandida."""

    detail: List[ValidationErrorExpand]
    message: str = "Error de validación"
    code: str = "VALIDATION_ERROR"


class MessageResponseExpand(BaseModel):
    """Respuesta con mensaje expandida para más metadatos."""

    message: str
    success: bool = True
    code: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class UsuarioLoginExpand(BaseModel):
    """Login de usuario con soporte para expansión de datos."""

    username: str = Field(..., description="Nombre de usuario o email")
    password: str = Field(..., description="Contraseña del usuario")
    expand: Optional[str] = Field(
        None, description="Campos a expandir: empresa,rol,sucursal,almacen"
    )


class UsuarioResponseExpand(BaseModel):
    """Usuario con relaciones expandibles opcionales.

    Este schema es independiente (no hereda de UsuarioResponse) para evitar
    problemas con from_attributes=True y relaciones lazy-loaded en SQLAlchemy async.
    """

    model_config = ConfigDict(from_attributes=False)

    # Campos base del usuario (copiados de UsuarioResponse)
    id: int
    username: str
    email: Optional[str] = None
    nombres: Optional[str] = None
    apellidos: Optional[str] = None
    tipo_documento: str = "1"
    numero_documento: Optional[str] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    foto_url: Optional[str] = None
    rol_id: Optional[int] = None
    sucursal_id: Optional[int] = None
    almacen_id: Optional[int] = None
    caja_asignada_id: Optional[int] = None
    empresa_id: Optional[UUID] = None
    activo: bool = True
    verificado: bool = False
    requiere_cambio_password: Optional[bool] = None
    intentos_fallidos: Optional[int] = None
    bloqueado_hasta: Optional[datetime] = None
    ultimo_acceso: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    # Relaciones expandibles
    empresa: Optional[EmpresaResponse] = None
    rol: Optional[RolResponse] = None
    sucursal: Optional[SucursalResponse] = None

    # Metadatos adicionales
    permisos: Optional[List[str]] = None
    permisos_dict: Optional[Dict[str, Any]] = None


class UsuarioLoginResponseExpand(BaseModel):
    """Respuesta de login con datos expandidos del usuario."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    usuario: UsuarioResponseExpand

    # Metadatos adicionales
    session_id: Optional[str] = None
    requires_password_change: bool = False


class TokenRefreshExpand(BaseModel):
    """Solicitud de refresh token con soporte para expansión."""

    refresh_token: str
    expand: Optional[str] = Field(
        None, description="Campos a expandir: empresa,rol,sucursal,almacen"
    )
