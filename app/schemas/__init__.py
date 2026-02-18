"""
Schemas Pydantic para la aplicación.
"""

# Schemas existentes desde all_schemas
from app.schemas.all_schemas import (
    # Comunes
    PaginationParams,
    PaginatedResponse,
    MessageResponse,
    # Empresa
    EmpresaBase,
    EmpresaCreate,
    EmpresaUpdate,
    EmpresaResponse,
    EmpresaListResponse,
    # Rol
    RolBase,
    RolCreate,
    RolUpdate,
    RolResponse,
    # Usuario
    UsuarioBase,
    UsuarioCreate,
    UsuarioUpdate,
    UsuarioPasswordUpdate,
    UsuarioResetPassword,
    UsuarioResponse,
    UsuarioLogin,
    UsuarioLoginResponse,
    UsuarioListResponse,
    UsuarioCompletoResponse,
    # Sesión
    SesionResponse,
    # Sucursal
    SucursalBase,
    SucursalCreate,
    SucursalUpdate,
    SucursalResponse,
    SucursalListResponse,
    # Serie Comprobante
    SerieComprobanteBase,
    SerieComprobanteCreate,
    SerieComprobanteUpdate,
    SerieComprobanteResponse,
    # Catálogos SUNAT
    TipoAfectacionIGVResponse,
    UnidadMedidaResponse,
    MedioPagoBase,
    MedioPagoCreate,
    MedioPagoUpdate,
    MedioPagoResponse,
    SunatCatalogoResponse,
    # Categoría
    CategoriaBase,
    CategoriaCreate,
    CategoriaUpdate,
    CategoriaResponse,
    CategoriaListResponse,
    # Marca
    MarcaBase,
    MarcaCreate,
    MarcaUpdate,
    MarcaResponse,
    MarcaListResponse,
    # Producto
    ProductoBase,
    ProductoCreate,
    ProductoUpdate,
    ProductoResponse,
    ProductoListResponse,
    # Almacén
    AlmacenBase,
    AlmacenCreate,
    AlmacenUpdate,
    AlmacenResponse,
    AlmacenListResponse,
    # Stock
    StockAlmacenResponse,
    StockAlmacenUpdate,
    # Lote
    LoteBase,
    LoteCreate,
    LoteUpdate,
    LoteResponse,
    LoteListResponse,
    # Cliente
    ClienteBase,
    ClienteCreate,
    ClienteUpdate,
    ClienteResponse,
    ClienteListResponse,
    # Proveedor
    ProveedorBase,
    ProveedorCreate,
    ProveedorUpdate,
    ProveedorResponse,
    ProveedorListResponse,
    # Venta
    DetalleVentaCreate,
    DetalleVentaResponse,
    VentaBase,
    VentaCreate,
    VentaUpdate,
    VentaResponse,
    VentaListResponse,
    # Pago Venta
    PagoVentaCreate,
    PagoVentaResponse,
    # Caja
    CajaBase,
    CajaCreate,
    CajaUpdate,
    CajaResponse,
    CajaListResponse,
    CajaOperacion,
    CajaCierre,
    # Movimiento Caja
    MovimientoCajaCreate,
    MovimientoCajaResponse,
    # Compra
    DetalleCompraCreate,
    DetalleCompraResponse,
    CompraBase,
    CompraCreate,
    CompraUpdate,
    CompraResponse,
    CompraListResponse,
    # Crédito
    CreditoResponse,
    CuotaCreditoResponse,
    PagoCreditoCreate,
    PagoCreditoResponse,
    # Nota Crédito
    DetalleNotaCreditoCreate,
    DetalleNotaCreditoResponse,
    NotaCreditoCreate,
    NotaCreditoResponse,
    # Guía Remisión
    DetalleGuiaRemisionCreate,
    DetalleGuiaRemisionResponse,
    GuiaRemisionCreate,
    GuiaRemisionResponse,
    # SUNAT
    ResumenDiarioResponse,
    ComunicacionBajaResponse,
    # Kardex
    KardexResponse,
    # Expand
    ValidationErrorExpand,
    HTTPValidationErrorExpand,
    MessageResponseExpand,
    UsuarioLoginExpand,
    UsuarioResponseExpand,
    UsuarioLoginResponseExpand,
    TokenRefreshExpand,
)

# Schemas contables del nuevo sistema PCGR/NIIF
from app.schemas.contables import (
    # Plan de Cuentas
    PlanCuentaBase,
    PlanCuentaCreate,
    PlanCuentaUpdate,
    PlanCuentaResponse,
    PlanCuentaTreeItem,
    PlanCuentaListResponse,
    # Cuentas por Defecto
    CuentaDefectoBase,
    CuentaDefectoCreate,
    CuentaDefectoUpdate,
    CuentaDefectoResponse,
    # Ejercicios Fiscales
    EjercicioFiscalBase,
    EjercicioFiscalCreate,
    EjercicioFiscalUpdate,
    EjercicioFiscalResponse,
    # Períodos Contables
    PeriodoContableBase,
    PeriodoContableCreate,
    PeriodoContableUpdate,
    PeriodoContableResponse,
    PeriodoContableWithEjercicio,
    PeriodoContableListResponse,
    # Asientos Contables
    AsientoContableBase,
    AsientoContableCreate,
    AsientoContableUpdate,
    AsientoContableResponse,
    AsientoContableWithLineas,
    AsientoContableListResponse,
    AsientoLineaBase,
    AsientoLineaCreate,
    AsientoLineaResponse,
    # Auditoría
    AuditoriaCambioBase,
    AuditoriaCambioCreate,
    AuditoriaCambioResponse,
    AuditoriaCambioWithUsuario,
    # Registros PLE
    RegistroPLEBase,
    RegistroPLECreate,
    RegistroPLEResponse,
    # Requests especiales
    AsientoAprobarRequest,
    AsientoAnularRequest,
    CierrePeriodoRequest,
    GenerarAsientoAutomaticoRequest,
    ReporteMayorRequest,
    ReporteBalanceRequest,
)

__all__ = [
    # Comunes
    "PaginationParams",
    "PaginatedResponse",
    "MessageResponse",
    # Empresa
    "EmpresaBase",
    "EmpresaCreate",
    "EmpresaUpdate",
    "EmpresaResponse",
    "EmpresaListResponse",
    # Rol
    "RolBase",
    "RolCreate",
    "RolUpdate",
    "RolResponse",
    # Usuario
    "UsuarioBase",
    "UsuarioCreate",
    "UsuarioUpdate",
    "UsuarioPasswordUpdate",
    "UsuarioResetPassword",
    "UsuarioResponse",
    "UsuarioLogin",
    "UsuarioLoginResponse",
    "UsuarioListResponse",
    "UsuarioCompletoResponse",
    # Sesión
    "SesionResponse",
    # Sucursal
    "SucursalBase",
    "SucursalCreate",
    "SucursalUpdate",
    "SucursalResponse",
    "SucursalListResponse",
    # Serie Comprobante
    "SerieComprobanteBase",
    "SerieComprobanteCreate",
    "SerieComprobanteUpdate",
    "SerieComprobanteResponse",
    # Catálogos
    "TipoAfectacionIGVResponse",
    "UnidadMedidaResponse",
    "MedioPagoBase",
    "MedioPagoCreate",
    "MedioPagoUpdate",
    "MedioPagoResponse",
    "SunatCatalogoResponse",
    # Categoría
    "CategoriaBase",
    "CategoriaCreate",
    "CategoriaUpdate",
    "CategoriaResponse",
    "CategoriaListResponse",
    # Marca
    "MarcaBase",
    "MarcaCreate",
    "MarcaUpdate",
    "MarcaResponse",
    "MarcaListResponse",
    # Producto
    "ProductoBase",
    "ProductoCreate",
    "ProductoUpdate",
    "ProductoResponse",
    "ProductoListResponse",
    # Almacén
    "AlmacenBase",
    "AlmacenCreate",
    "AlmacenUpdate",
    "AlmacenResponse",
    "AlmacenListResponse",
    # Stock
    "StockAlmacenResponse",
    "StockAlmacenUpdate",
    # Lote
    "LoteBase",
    "LoteCreate",
    "LoteUpdate",
    "LoteResponse",
    "LoteListResponse",
    # Cliente
    "ClienteBase",
    "ClienteCreate",
    "ClienteUpdate",
    "ClienteResponse",
    "ClienteListResponse",
    # Proveedor
    "ProveedorBase",
    "ProveedorCreate",
    "ProveedorUpdate",
    "ProveedorResponse",
    "ProveedorListResponse",
    # Venta
    "DetalleVentaCreate",
    "DetalleVentaResponse",
    "VentaBase",
    "VentaCreate",
    "VentaUpdate",
    "VentaResponse",
    "VentaListResponse",
    # Pago
    "PagoVentaCreate",
    "PagoVentaResponse",
    # Caja
    "CajaBase",
    "CajaCreate",
    "CajaUpdate",
    "CajaResponse",
    "CajaListResponse",
    "CajaOperacion",
    "CajaCierre",
    # Movimiento
    "MovimientoCajaCreate",
    "MovimientoCajaResponse",
    # Compra
    "DetalleCompraCreate",
    "DetalleCompraResponse",
    "CompraBase",
    "CompraCreate",
    "CompraUpdate",
    "CompraResponse",
    "CompraListResponse",
    # Crédito
    "CreditoResponse",
    "CuotaCreditoResponse",
    "PagoCreditoCreate",
    "PagoCreditoResponse",
    # Nota Crédito
    "DetalleNotaCreditoCreate",
    "DetalleNotaCreditoResponse",
    "NotaCreditoCreate",
    "NotaCreditoResponse",
    # Guía
    "DetalleGuiaRemisionCreate",
    "DetalleGuiaRemisionResponse",
    "GuiaRemisionCreate",
    "GuiaRemisionResponse",
    # SUNAT
    "ResumenDiarioResponse",
    "ComunicacionBajaResponse",
    # Kardex
    "KardexResponse",
    # Expand
    "ValidationErrorExpand",
    "HTTPValidationErrorExpand",
    "MessageResponseExpand",
    "UsuarioLoginExpand",
    "UsuarioResponseExpand",
    "UsuarioLoginResponseExpand",
    "TokenRefreshExpand",
    # Plan de Cuentas
    "PlanCuentaBase",
    "PlanCuentaCreate",
    "PlanCuentaUpdate",
    "PlanCuentaResponse",
    "PlanCuentaTreeItem",
    "PlanCuentaListResponse",
    # Cuentas por Defecto
    "CuentaDefectoBase",
    "CuentaDefectoCreate",
    "CuentaDefectoUpdate",
    "CuentaDefectoResponse",
    # Ejercicios Fiscales
    "EjercicioFiscalBase",
    "EjercicioFiscalCreate",
    "EjercicioFiscalUpdate",
    "EjercicioFiscalResponse",
    # Períodos Contables
    "PeriodoContableBase",
    "PeriodoContableCreate",
    "PeriodoContableUpdate",
    "PeriodoContableResponse",
    "PeriodoContableWithEjercicio",
    "PeriodoContableListResponse",
    # Asientos Contables
    "AsientoContableBase",
    "AsientoContableCreate",
    "AsientoContableUpdate",
    "AsientoContableResponse",
    "AsientoContableWithLineas",
    "AsientoContableListResponse",
    "AsientoLineaBase",
    "AsientoLineaCreate",
    "AsientoLineaResponse",
    # Auditoría
    "AuditoriaCambioBase",
    "AuditoriaCambioCreate",
    "AuditoriaCambioResponse",
    "AuditoriaCambioWithUsuario",
    # Registros PLE
    "RegistroPLEBase",
    "RegistroPLECreate",
    "RegistroPLEResponse",
    # Requests
    "AsientoAprobarRequest",
    "AsientoAnularRequest",
    "CierrePeriodoRequest",
    "GenerarAsientoAutomaticoRequest",
    "ReporteMayorRequest",
    "ReporteBalanceRequest",
]
