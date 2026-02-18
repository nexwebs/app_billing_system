from app.repositories.base import BaseRepository
from app.repositories.usuario_repository import (
    UsuarioRepository,
    usuario_repository,
)
from app.repositories.empresa_repository import (
    EmpresaRepository,
    empresa_repository,
)
from app.repositories.cliente_repository import (
    ClienteRepository,
    cliente_repository,
)
from app.repositories.producto_repository import (
    ProductoRepository,
    producto_repository,
)
from app.repositories.venta_repository import (
    VentaRepository,
    venta_repository,
)
from app.repositories.serie_comprobante_repository import (
    SerieComprobanteRepository,
    serie_comprobante_repository,
)
from app.repositories.sucursal_repository import (
    SucursalRepository,
    sucursal_repository,
)
from app.repositories.rol_repository import (
    RolRepository,
    rol_repository,
)
from app.repositories.proveedor_repository import (
    ProveedorRepository,
    proveedor_repository,
)
from app.repositories.compra_repository import (
    CompraRepository,
    compra_repository,
)
from app.repositories.items_gasto_repository import (
    ItemGastoRepository,
    items_gasto_repository,
)

__all__ = [
    "BaseRepository",
    "UsuarioRepository",
    "usuario_repository",
    "EmpresaRepository",
    "empresa_repository",
    "ClienteRepository",
    "cliente_repository",
    "ProductoRepository",
    "producto_repository",
    "VentaRepository",
    "venta_repository",
    "SerieComprobanteRepository",
    "serie_comprobante_repository",
    "SucursalRepository",
    "sucursal_repository",
    "RolRepository",
    "rol_repository",
    "ProveedorRepository",
    "proveedor_repository",
    "CompraRepository",
    "compra_repository",
    "ItemGastoRepository",
    "items_gasto_repository",
]
