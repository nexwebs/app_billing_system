import { useState, useEffect } from 'react';
import { Package, Plus, Edit, Trash2, Search, RefreshCw, Eye, Save } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription, SheetFooter } from '@/components/ui/sheet';
import { useAuth } from '@/hooks/useAuth';
import { productosApi, type ProductoResponse } from '@/lib/api';

const IGV_PERCENTAGE = 18;
const CURRENCY_SYMBOL = 'S/';
const DEFAULT_MIN_STOCK = 10;

interface Producto {
  id: number;
  codigo: string;
  nombre: string;
  descripcion: string | null;
  precio_venta: number;
  stock: number;
  unidad_medida: string;
  tipo_producto: 'BIEN' | 'SERVICIO';
  es_servicio: boolean;
  activo: boolean;
  created_at: string;
}

interface ProductoFormData {
  codigo: string;
  nombre: string;
  descripcion: string;
  precio_venta: number;
  stock: number;
  unidad_medida: string;
  tipo_producto: 'BIEN' | 'SERVICIO';
  es_servicio: boolean;
  activo: boolean;
}

const UNIDADES_MEDIDA = [
  { value: 'NIU', label: 'Unidad' },
  { value: 'ZZ', label: 'Servicio' },
  { value: 'KGM', label: 'Kilogramo' },
  { value: 'MTR', label: 'Metro' },
  { value: 'LTR', label: 'Litro' },
  { value: 'MTK', label: 'Metro cuadrado' },
  { value: 'MTQ', label: 'Metro cúbico' },
  { value: 'GRM', label: 'Gramo' },
  { value: 'TNE', label: 'Tonelada' },
  { value: 'HUR', label: 'Hora' },
];

export function ProductosPage() {
  const { hasPermission, token, user, isAuthenticated } = useAuth();
  const [productos, setProductos] = useState<Producto[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterStock, setFilterStock] = useState<string>('');
  const [filterTipo, setFilterTipo] = useState<'TODOS' | 'BIEN' | 'SERVICIO'>('TODOS');
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalItems, setTotalItems] = useState(0);

  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showViewModal, setShowViewModal] = useState(false);
  const [selectedProducto, setSelectedProducto] = useState<Producto | null>(null);
  
  const [formData, setFormData] = useState<ProductoFormData>({
    codigo: '',
    nombre: '',
    descripcion: '',
    precio_venta: 0,
    stock: 0,
    unidad_medida: 'NIU',
    tipo_producto: 'BIEN',
    es_servicio: false,
    activo: true,
  });

  const calcularPrecioConIGV = (precioVenta: number): number => {
    return precioVenta * (1 + IGV_PERCENTAGE / 100);
  };

  const obtenerStockMinimo = (): number => {
    return DEFAULT_MIN_STOCK;
  };

  useEffect(() => {
    if (isAuthenticated && token && user?.empresa_id) {
      cargarProductos();
    }
  }, [token, isAuthenticated, currentPage, user?.empresa_id, filterTipo]);

  const cargarProductos = async () => {
    if (!token) {
      setError('No hay token de autenticación');
      setLoading(false);
      return;
    }

    if (!user?.empresa_id) {
      setError('No se ha seleccionado una empresa');
      setLoading(false);
      return;
    }

    setRefreshing(true);
    setError(null);

    try {
      const tipoProducto = filterTipo === 'TODOS' ? undefined : filterTipo;
      const esServicio = filterTipo === 'SERVICIO' ? true : filterTipo === 'BIEN' ? false : undefined;
      
      // El backend retorna array directo (no estructura paginada)
      const response = await productosApi.listarProductos(
        token, 
        user.empresa_id,
        currentPage,
        20,
        searchTerm || undefined,
        tipoProducto,
        esServicio
      );

      // Mapear campos del backend a la interfaz del frontend
      const productosMapeados: Producto[] = (response || []).map((p: ProductoResponse) => ({
        id: p.id,
        codigo: p.codigo,
        nombre: p.descripcion || '',  // Backend usa 'descripcion' como nombre
        descripcion: p.descripcion,
        precio_venta: Number(p.precio_venta),  // Backend usa 'precio_venta'
        stock: Number(p.stock_actual),             // Backend usa 'stock_actual'
        unidad_medida: p.unidad_medida || 'NIU',
        tipo_producto: p.tipo_producto || 'BIEN',
        es_servicio: p.es_servicio || false,
        activo: p.activo,
        created_at: p.created_at,
      }));

      setProductos(productosMapeados);
      // Como el backend retorna array simple, calculamos paginación manualmente
      setTotalPages(1);  // Por ahora asumimos 1 página
      setTotalItems(productosMapeados.length);
    } catch (err: any) {
      if (err.message?.includes('401')) {
        setError('Sesión expirada. Por favor, vuelve a iniciar sesión.');
      } else {
        setError(err.message || 'Error al cargar los productos');
      }
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const handleBuscar = () => {
    setCurrentPage(1);
    cargarProductos();
  };

  const handleCrearProducto = (tipo: 'BIEN' | 'SERVICIO' = 'BIEN') => {
    setFormData({
      codigo: '',
      nombre: '',
      descripcion: '',
      precio_venta: 0,
      stock: tipo === 'SERVICIO' ? 0 : 0,
      unidad_medida: tipo === 'SERVICIO' ? 'ZZ' : 'NIU',
      tipo_producto: tipo,
      es_servicio: tipo === 'SERVICIO',
      activo: true,
    });
    setShowCreateModal(true);
  };

  const handleEditarProducto = (producto: Producto) => {
    setSelectedProducto(producto);
    setFormData({
      codigo: producto.codigo,
      nombre: producto.nombre,
      descripcion: producto.descripcion || '',
      precio_venta: producto.precio_venta,
      stock: producto.stock,
      unidad_medida: producto.unidad_medida,
      tipo_producto: producto.tipo_producto || 'BIEN',
      es_servicio: producto.es_servicio || false,
      activo: producto.activo,
    });
    setShowEditModal(true);
  };

  const handleVerProducto = (producto: Producto) => {
    setSelectedProducto(producto);
    setShowViewModal(true);
  };

  const handleEliminarProducto = async (productoId: number) => {
    if (!confirm('¿Estás seguro de eliminar este producto?')) return;
    if (!token) return;

    try {
      await productosApi.eliminarProducto(token, productoId);
      await cargarProductos();
    } catch (err: any) {
      setError(err.message || 'No se pudo eliminar el producto');
    }
  };

  const handleSubmitCreate = async () => {
    if (!token) {
      setError('No hay token de autenticación');
      return;
    }

    if (!user?.empresa_id) {
      setError('No se ha seleccionado una empresa');
      return;
    }
    
    try {
      // Mapear campos del frontend a los nombres que espera el backend
      const data = {
        codigo: formData.codigo,
        descripcion: formData.nombre,  // Backend usa 'descripcion' como nombre
        precio_venta: formData.precio_venta,  // Backend usa 'precio_venta'
        stock_actual: formData.stock,  // Backend usa 'stock_actual'
        unidad_medida: formData.unidad_medida,
        tipo_producto: formData.tipo_producto,
        es_servicio: formData.es_servicio,
        empresa_id: user.empresa_id,
      };
      
      await productosApi.crearProducto(token, data as any);
      setShowCreateModal(false);
      await cargarProductos();
    } catch (err: any) {
      setError(err.message || 'Error al crear producto');
    }
  };

  const handleSubmitEdit = async () => {
    if (!token || !selectedProducto) return;
    
    try {
      await productosApi.actualizarProducto(token, selectedProducto.id, formData);
      setShowEditModal(false);
      await cargarProductos();
    } catch (err: any) {
      setError(err.message || 'Error al actualizar producto');
    }
  };

  const filteredProductos = productos.filter(producto => {
    if (!filterStock) return true;
    if (filterStock === 'bajo') return producto.stock <= obtenerStockMinimo() && producto.stock > 0;
    if (filterStock === 'sin') return producto.stock === 0;
    if (filterStock === 'ok') return producto.stock > obtenerStockMinimo();
    return true;
  });

  const totalProductos = totalItems;
  const productosBien = productos.filter(p => p.tipo_producto === 'BIEN').length;
  const productosServicio = productos.filter(p => p.tipo_producto === 'SERVICIO').length;
  const productosBajoStock = productos.filter(p => p.stock <= obtenerStockMinimo() && p.stock > 0 && p.tipo_producto === 'BIEN').length;
  const valorInventario = productos
    .filter(p => p.tipo_producto === 'BIEN')
    .reduce((sum, p) => sum + (calcularPrecioConIGV(p.precio_venta) * p.stock), 0);

  if (!isAuthenticated) {
    return (
      <div className="space-y-6">
        <Alert variant="destructive">
          <AlertDescription>
            Debes iniciar sesión para acceder a esta página.
          </AlertDescription>
        </Alert>
      </div>
    );
  }

  if (!hasPermission('productos', 'R')) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Productos</h1>
          <p className="text-muted-foreground">
            Gestión del catálogo de productos y servicios
          </p>
        </div>
        <Alert>
          <AlertDescription>
            No tienes permisos para acceder a la gestión de productos.
          </AlertDescription>
        </Alert>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Productos</h1>
          <p className="text-muted-foreground">
            Gestión del catálogo de productos y servicios
          </p>
        </div>
          <div className="flex items-center gap-2">
          <Button 
            variant="outline" 
            size="sm" 
            onClick={cargarProductos}
            disabled={refreshing}
          >
            <RefreshCw className={`h-4 w-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
            Actualizar
          </Button>
          {hasPermission('productos', 'W') && (
            <>
              <Button onClick={() => handleCrearProducto('BIEN')} className="flex items-center gap-2" variant="outline">
                <Plus className="h-4 w-4" />
                Nuevo Producto
              </Button>
              <Button onClick={() => handleCrearProducto('SERVICIO')} className="flex items-center gap-2">
                <Plus className="h-4 w-4" />
                Nuevo Servicio
              </Button>
            </>
          )}
        </div>
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-5">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Total Productos
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalProductos}</div>
            <p className="text-xs text-muted-foreground">
              En el catálogo
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Productos
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{productosBien}</div>
            <p className="text-xs text-muted-foreground">
              Bienes físicos
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Servicios
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-blue-600">{productosServicio}</div>
            <p className="text-xs text-muted-foreground">
              Servicios disponibles
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Bajo Stock
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-amber-600">{productosBajoStock}</div>
            <p className="text-xs text-muted-foreground">
              Requieren reposición
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Valor Inventario
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{CURRENCY_SYMBOL} {valorInventario.toLocaleString('es-PE', { minimumFractionDigits: 2 })}</div>
            <p className="text-xs text-muted-foreground">
              Valor total en stock
            </p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Catálogo de Productos</CardTitle>
          <CardDescription>
            {totalItems > 0 ? `Mostrando ${filteredProductos.length} de ${totalItems} productos` : 'Todos los productos registrados en el sistema'}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Buscar por código, nombre o descripción..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  onKeyPress={(e) => e.key === 'Enter' && handleBuscar()}
                  className="pl-10"
                />
              </div>
            </div>
            <div className="flex gap-2">
              <Button 
                variant="outline" 
                onClick={handleBuscar}
                disabled={refreshing}
              >
                <Search className="h-4 w-4 mr-2" />
                Buscar
              </Button>
            </div>
          </div>

          {/* Filtros por tipo */}
          <div className="flex flex-wrap gap-2">
            <div className="flex gap-2">
              <span className="text-sm text-muted-foreground py-2">Tipo:</span>
              <Button
                variant={filterTipo === 'TODOS' ? "default" : "outline"}
                onClick={() => setFilterTipo('TODOS')}
                size="sm"
              >
                Todos
              </Button>
              <Button
                variant={filterTipo === 'BIEN' ? "default" : "outline"}
                onClick={() => setFilterTipo('BIEN')}
                size="sm"
              >
                Productos
              </Button>
              <Button
                variant={filterTipo === 'SERVICIO' ? "default" : "outline"}
                onClick={() => setFilterTipo('SERVICIO')}
                size="sm"
              >
                Servicios
              </Button>
            </div>
            
            {filterTipo === 'BIEN' && (
              <div className="flex gap-2">
                <span className="text-sm text-muted-foreground py-2 ml-4">Stock:</span>
                <Button
                  variant={filterStock === '' ? "default" : "outline"}
                  onClick={() => setFilterStock('')}
                  size="sm"
                >
                  Todos
                </Button>
                <Button
                  variant={filterStock === 'ok' ? "default" : "outline"}
                  onClick={() => setFilterStock('ok')}
                  size="sm"
                >
                  Stock OK
                </Button>
                <Button
                  variant={filterStock === 'bajo' ? "default" : "outline"}
                  onClick={() => setFilterStock('bajo')}
                  size="sm"
                >
                  Bajo
                </Button>
                <Button
                  variant={filterStock === 'sin' ? "default" : "outline"}
                  onClick={() => setFilterStock('sin')}
                  size="sm"
                >
                  Sin Stock
                </Button>
              </div>
            )}
          </div>

          {loading ? (
            <div className="text-center py-12">
              <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent mx-auto" />
              <p className="mt-2 text-muted-foreground">Cargando productos...</p>
            </div>
          ) : filteredProductos.length === 0 ? (
            <div className="text-center py-12 border rounded-lg">
              <Package className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
              <h3 className="text-lg font-semibold mb-2">
                {searchTerm || filterStock ? 'No se encontraron productos' : 'No hay productos'}
              </h3>
              <p className="text-muted-foreground mb-4">
                {searchTerm || filterStock 
                  ? 'Intenta con otros términos de búsqueda o filtros'
                  : 'Comienza creando tu primer producto'}
              </p>
              {hasPermission('productos', 'W') && (
                <Button onClick={() => handleCrearProducto('BIEN')} className="flex items-center gap-2 mx-auto">
                  <Plus className="h-4 w-4" />
                  Crear Primer Producto
                </Button>
              )}
            </div>
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b">
                      <th className="text-left py-3 px-4 font-medium">Código</th>
                      <th className="text-left py-3 px-4 font-medium">Producto</th>
                      <th className="text-left py-3 px-4 font-medium">Tipo</th>
                      <th className="text-left py-3 px-4 font-medium">Precio</th>
                      <th className="text-left py-3 px-4 font-medium">Stock</th>
                      <th className="text-left py-3 px-4 font-medium">Estado</th>
                      <th className="text-left py-3 px-4 font-medium">Acciones</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredProductos.map((producto) => (
                      <tr key={producto.id} className="border-b hover:bg-muted/50">
                        <td className="py-3 px-4 font-mono">{producto.codigo}</td>
                        <td className="py-3 px-4">
                          <div>
                            <div className="font-medium">{producto.nombre}</div>
                            {producto.descripcion && (
                              <div className="text-sm text-muted-foreground line-clamp-1">
                                {producto.descripcion}
                              </div>
                            )}
                          </div>
                        </td>
                        <td className="py-3 px-4">
                          <Badge 
                            variant={producto.es_servicio ? "secondary" : "default"}
                            className={producto.es_servicio ? "bg-blue-100 text-blue-800 hover:bg-blue-100" : ""}
                          >
                            {producto.es_servicio ? 'Servicio' : 'Producto'}
                          </Badge>
                        </td>
                        <td className="py-3 px-4">
                          <div className="space-y-1">
                            <div className="font-medium">
                              {CURRENCY_SYMBOL} {calcularPrecioConIGV(producto.precio_venta).toLocaleString('es-PE', { minimumFractionDigits: 2 })}
                            </div>
                            <div className="text-xs text-muted-foreground">
                              Sin IGV: {CURRENCY_SYMBOL} {producto.precio_venta.toLocaleString('es-PE', { minimumFractionDigits: 2 })}
                            </div>
                          </div>
                        </td>
                        <td className="py-3 px-4">
                          {producto.es_servicio ? (
                            <span className="text-muted-foreground text-sm">N/A</span>
                          ) : (
                            <div className="space-y-1">
                              <div className={`font-medium ${producto.stock <= obtenerStockMinimo() ? 'text-amber-600' : ''}`}>
                                {producto.stock} {producto.unidad_medida}
                              </div>
                              {producto.stock <= obtenerStockMinimo() && producto.stock > 0 && (
                                <div className="text-xs text-amber-600">
                                  Mínimo: {obtenerStockMinimo()}
                                </div>
                              )}
                              {producto.stock === 0 && (
                                <Badge variant="destructive" className="text-xs">
                                  Agotado
                                </Badge>
                              )}
                            </div>
                          )}
                        </td>
                        <td className="py-3 px-4">
                          <Badge variant={producto.activo ? "default" : "secondary"}>
                            {producto.activo ? 'Activo' : 'Inactivo'}
                          </Badge>
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex gap-2">
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleVerProducto(producto)}
                              title="Ver detalles"
                            >
                              <Eye className="h-3 w-3" />
                            </Button>
                            {hasPermission('productos', 'W') && (
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => handleEditarProducto(producto)}
                                title="Editar"
                              >
                                <Edit className="h-3 w-3" />
                              </Button>
                            )}
                            {hasPermission('productos', 'D') && (
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => handleEliminarProducto(producto.id)}
                                title="Eliminar"
                              >
                                <Trash2 className="h-3 w-3" />
                              </Button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {totalPages > 1 && (
                <div className="flex items-center justify-between pt-4 border-t">
                  <div className="text-sm text-muted-foreground">
                    Página {currentPage} de {totalPages}
                  </div>
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                      disabled={currentPage === 1}
                    >
                      Anterior
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                      disabled={currentPage === totalPages}
                    >
                      Siguiente
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </CardContent>
      </Card>

      <Sheet open={showCreateModal} onOpenChange={setShowCreateModal}>
        <SheetContent side="right" className="w-full sm:max-w-lg overflow-y-auto">
          <SheetHeader>
            <SheetTitle>
              {formData.es_servicio ? 'Crear Nuevo Servicio' : 'Crear Nuevo Producto'}
            </SheetTitle>
            <SheetDescription>
              Ingresa los datos del nuevo {formData.es_servicio ? 'servicio' : 'producto'}
            </SheetDescription>
          </SheetHeader>
          <div className="space-y-4 py-4">
            {/* Selector de tipo */}
            <div className="space-y-2">
              <Label htmlFor="tipo">Tipo *</Label>
              <Select
                value={formData.es_servicio ? 'SERVICIO' : 'BIEN'}
                onValueChange={(value: 'BIEN' | 'SERVICIO') => {
                  setFormData({ 
                    ...formData, 
                    tipo_producto: value,
                    es_servicio: value === 'SERVICIO',
                    unidad_medida: value === 'SERVICIO' ? 'ZZ' : 'NIU',
                    stock: value === 'SERVICIO' ? 0 : formData.stock
                  });
                }}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar tipo" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="BIEN">Producto (Bien)</SelectItem>
                  <SelectItem value="SERVICIO">Servicio</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label htmlFor="codigo">Código *</Label>
              <Input
                id="codigo"
                value={formData.codigo}
                onChange={(e) => setFormData({ ...formData, codigo: e.target.value.toUpperCase() })}
                placeholder={formData.es_servicio ? "SERV-001" : "PROD-001"}
                className="uppercase"
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="nombre">Nombre / Descripción *</Label>
              <Input
                id="nombre"
                value={formData.nombre}
                onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                placeholder={`Nombre del ${formData.es_servicio ? 'servicio' : 'producto'}`}
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="descripcion">Descripción adicional</Label>
              <Input
                id="descripcion"
                value={formData.descripcion}
                onChange={(e) => setFormData({ ...formData, descripcion: e.target.value })}
                placeholder="Descripción detallada (opcional)"
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="precio_venta">Precio Unitario (sin IGV) *</Label>
              <Input
                id="precio_venta"
                type="number"
                step="0.01"
                min="0"
                value={formData.precio_venta}
                onChange={(e) => setFormData({ ...formData, precio_venta: parseFloat(e.target.value) || 0 })}
                placeholder="0.00"
              />
              <p className="text-xs text-muted-foreground">
                Precio con IGV: {CURRENCY_SYMBOL} {calcularPrecioConIGV(formData.precio_venta).toFixed(2)}
              </p>
            </div>
            
            {!formData.es_servicio && (
              <div className="space-y-2">
                <Label htmlFor="stock">Stock Inicial *</Label>
                <Input
                  id="stock"
                  type="number"
                  min="0"
                  value={formData.stock}
                  onChange={(e) => setFormData({ ...formData, stock: parseInt(e.target.value) || 0 })}
                  placeholder="0"
                />
              </div>
            )}
            
            <div className="space-y-2">
              <Label htmlFor="unidad_medida">Unidad de Medida *</Label>
              <Select
                value={formData.unidad_medida}
                onValueChange={(value) => setFormData({ ...formData, unidad_medida: value })}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar unidad" />
                </SelectTrigger>
                <SelectContent>
                  {UNIDADES_MEDIDA.map((unidad) => (
                    <SelectItem key={unidad.value} value={unidad.value}>
                      {unidad.label} ({unidad.value})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="activo">Estado inicial</Label>
              <Select
                value={formData.activo ? 'activo' : 'inactivo'}
                onValueChange={(value) => setFormData({ ...formData, activo: value === 'activo' })}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar estado" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="activo">Activo</SelectItem>
                  <SelectItem value="inactivo">Inactivo</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <SheetFooter>
            <Button variant="outline" onClick={() => setShowCreateModal(false)}>
              Cancelar
            </Button>
            <Button onClick={handleSubmitCreate}>
              <Save className="h-4 w-4 mr-2" />
              {formData.es_servicio ? 'Crear Servicio' : 'Crear Producto'}
            </Button>
          </SheetFooter>
        </SheetContent>
      </Sheet>

      <Sheet open={showEditModal} onOpenChange={setShowEditModal}>
        <SheetContent side="right" className="w-full sm:max-w-lg overflow-y-auto">
          <SheetHeader>
            <SheetTitle>
              Editar {formData.es_servicio ? 'Servicio' : 'Producto'}: {selectedProducto?.codigo}
            </SheetTitle>
            <SheetDescription>
              Modifica los datos del {formData.es_servicio ? 'servicio' : 'producto'}
            </SheetDescription>
          </SheetHeader>
          <div className="space-y-4 py-4">
            {/* Selector de tipo (solo lectura en edición) */}
            <div className="space-y-2">
              <Label htmlFor="edit-tipo">Tipo</Label>
              <div className="p-2 border rounded bg-muted">
                <Badge 
                  variant={formData.es_servicio ? "secondary" : "default"}
                  className={formData.es_servicio ? "bg-blue-100 text-blue-800" : ""}
                >
                  {formData.es_servicio ? 'Servicio' : 'Producto'}
                </Badge>
                <p className="text-xs text-muted-foreground mt-1">
                  El tipo no se puede cambiar después de la creación
                </p>
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="edit-codigo">Código *</Label>
              <Input
                id="edit-codigo"
                value={formData.codigo}
                onChange={(e) => setFormData({ ...formData, codigo: e.target.value.toUpperCase() })}
                placeholder="PROD-001"
                className="uppercase"
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="edit-nombre">Nombre *</Label>
              <Input
                id="edit-nombre"
                value={formData.nombre}
                onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                placeholder={`Nombre del ${formData.es_servicio ? 'servicio' : 'producto'}`}
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="edit-descripcion">Descripción</Label>
              <Input
                id="edit-descripcion"
                value={formData.descripcion}
                onChange={(e) => setFormData({ ...formData, descripcion: e.target.value })}
                placeholder={`Descripción detallada del ${formData.es_servicio ? 'servicio' : 'producto'}`}
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="edit-precio_venta">Precio Unitario (sin IGV) *</Label>
              <Input
                id="edit-precio_venta"
                type="number"
                step="0.01"
                min="0"
                value={formData.precio_venta}
                onChange={(e) => setFormData({ ...formData, precio_venta: parseFloat(e.target.value) || 0 })}
                placeholder="0.00"
              />
              <p className="text-xs text-muted-foreground">
                Precio con IGV: {CURRENCY_SYMBOL} {calcularPrecioConIGV(formData.precio_venta).toFixed(2)}
              </p>
            </div>
            
            {!formData.es_servicio && (
              <div className="space-y-2">
                <Label htmlFor="edit-stock">Stock *</Label>
                <Input
                  id="edit-stock"
                  type="number"
                  min="0"
                  value={formData.stock}
                  onChange={(e) => setFormData({ ...formData, stock: parseInt(e.target.value) || 0 })}
                  placeholder="0"
                />
              </div>
            )}
            
            <div className="space-y-2">
              <Label htmlFor="edit-unidad_medida">Unidad de Medida *</Label>
              <Select
                value={formData.unidad_medida}
                onValueChange={(value) => setFormData({ ...formData, unidad_medida: value })}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar unidad" />
                </SelectTrigger>
                <SelectContent>
                  {UNIDADES_MEDIDA.map((unidad) => (
                    <SelectItem key={unidad.value} value={unidad.value}>
                      {unidad.label} ({unidad.value})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="edit-activo">Estado</Label>
              <Select
                value={formData.activo ? 'activo' : 'inactivo'}
                onValueChange={(value) => setFormData({ ...formData, activo: value === 'activo' })}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar estado" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="activo">Activo</SelectItem>
                  <SelectItem value="inactivo">Inactivo</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <SheetFooter>
            <Button variant="outline" onClick={() => setShowEditModal(false)}>
              Cancelar
            </Button>
            <Button onClick={handleSubmitEdit}>
              <Save className="h-4 w-4 mr-2" />
              Guardar Cambios
            </Button>
          </SheetFooter>
        </SheetContent>
      </Sheet>

      <Sheet open={showViewModal} onOpenChange={setShowViewModal}>
        <SheetContent side="right" className="w-full sm:max-w-lg">
          <SheetHeader>
            <SheetTitle>Detalles del Producto</SheetTitle>
            <SheetDescription>
              Información completa del producto
            </SheetDescription>
          </SheetHeader>
          {selectedProducto && (
            <div className="space-y-6 py-4">
              <div className="space-y-4">
                <div>
                  <Label className="text-muted-foreground">Tipo</Label>
                  <div className="mt-1">
                    <Badge 
                      variant={selectedProducto.es_servicio ? "secondary" : "default"}
                      className={selectedProducto.es_servicio ? "bg-blue-100 text-blue-800" : ""}
                    >
                      {selectedProducto.es_servicio ? 'Servicio' : 'Producto'}
                    </Badge>
                  </div>
                </div>

                <div>
                  <Label className="text-muted-foreground">Código</Label>
                  <p className="font-mono font-medium">{selectedProducto.codigo}</p>
                </div>
                
                <div>
                  <Label className="text-muted-foreground">Nombre</Label>
                  <p className="font-medium">{selectedProducto.nombre}</p>
                </div>
                
                <div>
                  <Label className="text-muted-foreground">Descripción</Label>
                  <p className="text-sm">{selectedProducto.descripcion || 'Sin descripción'}</p>
                </div>
                
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <Label className="text-muted-foreground">Precio sin IGV</Label>
                    <p className="font-medium">
                      {CURRENCY_SYMBOL} {selectedProducto.precio_venta.toLocaleString('es-PE', { minimumFractionDigits: 2 })}
                    </p>
                  </div>
                  
                  <div>
                    <Label className="text-muted-foreground">Precio con IGV</Label>
                    <p className="font-medium">
                      {CURRENCY_SYMBOL} {calcularPrecioConIGV(selectedProducto.precio_venta).toLocaleString('es-PE', { minimumFractionDigits: 2 })}
                    </p>
                  </div>
                </div>
                
                {!selectedProducto.es_servicio && (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div>
                      <Label className="text-muted-foreground">Stock</Label>
                      <p className="font-medium">{selectedProducto.stock}</p>
                    </div>
                    
                    <div>
                      <Label className="text-muted-foreground">Unidad de Medida</Label>
                      <p className="font-medium">{selectedProducto.unidad_medida}</p>
                    </div>
                  </div>
                )}

                {selectedProducto.es_servicio && (
                  <div>
                    <Label className="text-muted-foreground">Unidad de Medida</Label>
                    <p className="font-medium">{selectedProducto.unidad_medida}</p>
                  </div>
                )}
                
                <div>
                  <Label className="text-muted-foreground">Estado</Label>
                  <div className="mt-1">
                    <Badge variant={selectedProducto.activo ? "default" : "secondary"}>
                      {selectedProducto.activo ? 'Activo' : 'Inactivo'}
                    </Badge>
                  </div>
                </div>
                
                <div>
                  <Label className="text-muted-foreground">Fecha de Creación</Label>
                  <p className="text-sm">
                    {new Date(selectedProducto.created_at).toLocaleDateString('es-PE', {
                      year: 'numeric',
                      month: 'long',
                      day: 'numeric',
                      hour: '2-digit',
                      minute: '2-digit'
                    })}
                  </p>
                </div>
              </div>
            </div>
          )}
          <SheetFooter>
            <Button variant="outline" onClick={() => setShowViewModal(false)}>
              Cerrar
            </Button>
            {selectedProducto && hasPermission('productos', 'W') && (
              <Button onClick={() => {
                setShowViewModal(false);
                handleEditarProducto(selectedProducto);
              }}>
                <Edit className="h-4 w-4 mr-2" />
                Editar
              </Button>
            )}
          </SheetFooter>
        </SheetContent>
      </Sheet>
    </div>
  );
}