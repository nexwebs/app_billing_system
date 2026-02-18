import { useState, useEffect } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { 
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { 
  Table, 
  TableBody, 
  TableCell, 
  TableHead, 
  TableHeader, 
  TableRow 
} from '@/components/ui/table';
import { 
  BarChart3, 
  Download, 
  FileText, 
  Search, 
  Filter,
  ChevronLeft,
  ChevronRight,
  TrendingUp,
  TrendingDown,
  DollarSign,
  ShoppingCart,
  Package,
  Calendar
} from 'lucide-react';
import { toast } from 'sonner';
import { APP_CONFIG } from '@/lib/config';

interface VentaItem {
  venta_id: number;
  serie: string;
  numero: string;
  fecha: string;
  cliente: {
    nombre: string;
    numero_documento: string;
    email: string;
    telefono: string;
  };
  caja: {
    id: number;
    nombre: string;
    total_ingresos: number;
    estado: string;
  };
  producto: {
    codigo: string;
    descripcion: string;
    cantidad: number;
    precio_unitario: number;
  };
  montos: {
    subtotal_gravado: number;
    igv_gravado: number;
    importe_total: number;
  };
  forma_pago: string;
  estado: string;
}

interface CompraItem {
  compra_id: number;
  serie: string;
  numero: string;
  fecha: string;
  proveedor: {
    razon_social: string;
    numero_documento: string;
    email: string;
    telefono: string;
  };
  caja: {
    id: number;
    nombre: string;
    total_egresos: number;
    estado: string;
  };
  producto: {
    codigo: string;
    descripcion: string;
    cantidad: number;
    precio_unitario: number;
  };
  montos: {
    total_gravado: number;
    total_igv: number;
    importe_total: number;
  };
  forma_pago: string;
  estado: string;
}

interface Pagination {
  page: number;
  limit: number;
  total: number;
  pages: number;
}

interface Totales {
  subtotal_gravado?: number;
  igv_gravado?: number;
  importe_total?: number;
  total_gravado?: number;
  total_igv?: number;
}

export function ReportesPage() {
  const { token, isAuthenticated } = useAuth();
  
  // Estado para tipo de reporte
  const [tipoReporte, setTipoReporte] = useState<'ventas' | 'compras'>('ventas');
  
  // Estados para filtros
  const [fechaDesde, setFechaDesde] = useState<string>('');
  const [fechaHasta, setFechaHasta] = useState<string>('');
  const [cajaId, setCajaId] = useState<string | undefined>(undefined);
  const [sucursalId, setSucursalId] = useState<string | undefined>(undefined);
  
  // Estados para datos
  const [ventas, setVentas] = useState<VentaItem[]>([]);
  const [compras, setCompras] = useState<CompraItem[]>([]);
  const [pagination, setPagination] = useState<Pagination>({ page: 1, limit: 50, total: 0, pages: 0 });
  const [totales, setTotales] = useState<Totales>({});
  const [cajas, setCajas] = useState<Array<{id: number, nombre: string}>>([]);
  
  // Estados de UI
  const [loading, setLoading] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);

  // Cargar cajas al inicio
  useEffect(() => {
    if (token) {
      fetchCajas();
    }
  }, [token]);

  // Cargar reporte cuando cambian filtros o tipo
  useEffect(() => {
    if (token && isAuthenticated) {
      loadReporte();
    }
  }, [tipoReporte, currentPage, token]);

  const fetchCajas = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/v1/cajas', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (response.ok) {
        const data = await response.json();
        setCajas(data.items || []);
      }
    } catch (error) {
      console.error('Error cargando cajas:', error);
    }
  };

  const loadReporte = async () => {
    if (!token) return;
    
    setLoading(true);
    
    try {
      const params = new URLSearchParams();
      params.append('page', currentPage.toString());
      params.append('limit', '50');
      
      if (fechaDesde) params.append('fecha_desde', fechaDesde);
      if (fechaHasta) params.append('fecha_hasta', fechaHasta);
      if (cajaId) params.append('caja_id', cajaId);
      if (sucursalId) params.append('sucursal_id', sucursalId);
      
      const endpoint = tipoReporte === 'ventas' 
        ? '/api/v1/reportes/ventas' 
        : '/api/v1/reportes/compras';
      
      const response = await fetch(`http://localhost:8000${endpoint}?${params}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (!response.ok) {
        throw new Error('Error al cargar el reporte');
      }
      
      const data = await response.json();
      
      if (data.success) {
        if (tipoReporte === 'ventas') {
          setVentas(data.data || []);
        } else {
          setCompras(data.data || []);
        }
        setPagination(data.pagination || { page: 1, limit: 50, total: 0, pages: 0 });
        setTotales(data.totales || {});
      } else {
        toast.error(data.error || 'Error al cargar el reporte');
      }
    } catch (error: any) {
      console.error('Error:', error);
      toast.error('Error al cargar el reporte: ' + error.message);
    } finally {
      setLoading(false);
    }
  };

  const handleBuscar = () => {
    setCurrentPage(1);
    loadReporte();
  };

  const handleExportar = async (formato: string) => {
    toast.info(`Exportando en formato ${formato.toUpperCase()}...`);
    // TODO: Implementar exportación
  };

  const formatMoney = (amount: number) => {
    return `${APP_CONFIG.CURRENCY.SYMBOL} ${amount?.toFixed(2) || '0.00'}`;
  };

  const formatDate = (dateStr: string) => {
    if (!dateStr) return '-';
    return new Date(dateStr).toLocaleDateString('es-PE');
  };

  if (!isAuthenticated) {
    return (
      <div className="flex items-center justify-center h-screen">
        <p className="text-muted-foreground">Debe iniciar sesión para ver los reportes</p>
      </div>
    );
  }

  return (
    <div className="container mx-auto p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Reportes</h1>
          <p className="text-muted-foreground mt-1">
            Visualice y exporte reportes de ventas y compras
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => handleExportar('excel')}>
            <Download className="mr-2 h-4 w-4" />
            Excel
          </Button>
          <Button variant="outline" onClick={() => handleExportar('pdf')}>
            <FileText className="mr-2 h-4 w-4" />
            PDF
          </Button>
        </div>
      </div>

      {/* Selector de Tipo de Reporte */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <BarChart3 className="h-5 w-5" />
            Tipo de Reporte
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex gap-4">
            <Button
              variant={tipoReporte === 'ventas' ? 'default' : 'outline'}
              className="flex-1"
              onClick={() => setTipoReporte('ventas')}
            >
              <TrendingUp className="mr-2 h-4 w-4" />
              Reporte de Ventas
            </Button>
            <Button
              variant={tipoReporte === 'compras' ? 'default' : 'outline'}
              className="flex-1"
              onClick={() => setTipoReporte('compras')}
            >
              <TrendingDown className="mr-2 h-4 w-4" />
              Reporte de Compras
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Filtros */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Filter className="h-5 w-5" />
            Filtros
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
            <div className="space-y-2">
              <Label htmlFor="fecha-desde">Fecha Desde</Label>
              <Input
                id="fecha-desde"
                type="date"
                value={fechaDesde}
                onChange={(e) => setFechaDesde(e.target.value)}
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="fecha-hasta">Fecha Hasta</Label>
              <Input
                id="fecha-hasta"
                type="date"
                value={fechaHasta}
                onChange={(e) => setFechaHasta(e.target.value)}
              />
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="caja">Caja</Label>
              <Select value={cajaId} onValueChange={setCajaId}>
                <SelectTrigger id="caja">
                  <SelectValue placeholder="Todas las cajas" />
                </SelectTrigger>
                <SelectContent>
                  {cajas.map((caja) => (
                    <SelectItem key={caja.id} value={caja.id.toString()}>
                      {caja.nombre}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="sucursal">Sucursal</Label>
              <Select value={sucursalId} onValueChange={setSucursalId}>
                <SelectTrigger id="sucursal">
                  <SelectValue placeholder="Todas las sucursales" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="1">Sucursal Principal</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div className="flex items-end">
              <Button onClick={handleBuscar} className="w-full">
                <Search className="mr-2 h-4 w-4" />
                Buscar
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Totales */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className="bg-blue-50">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">
                  {tipoReporte === 'ventas' ? 'Subtotal Gravado' : 'Total Gravado'}
                </p>
                <p className="text-2xl font-bold">
                  {formatMoney(tipoReporte === 'ventas' 
                    ? totales?.subtotal_gravado 
                    : totales?.total_gravado || 0)}
                </p>
              </div>
              <DollarSign className="h-8 w-8 text-blue-600" />
            </div>
          </CardContent>
        </Card>
        
        <Card className="bg-green-50">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">IGV</p>
                <p className="text-2xl font-bold">
                  {formatMoney(tipoReporte === 'ventas' 
                    ? totales?.igv_gravado 
                    : totales?.total_igv || 0)}
                </p>
              </div>
              <ShoppingCart className="h-8 w-8 text-green-600" />
            </div>
          </CardContent>
        </Card>
        
        <Card className="bg-purple-50">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Importe Total</p>
                <p className="text-2xl font-bold">
                  {formatMoney(totales?.importe_total || 0)}
                </p>
              </div>
              <Package className="h-8 w-8 text-purple-600" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Tabla de Resultados */}
      <Card>
        <CardHeader>
          <CardTitle>
            {tipoReporte === 'ventas' ? 'Detalle de Ventas' : 'Detalle de Compras'}
            <Badge variant="secondary" className="ml-2">
              {pagination.total} registros
            </Badge>
          </CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="flex justify-center py-8">
              <p>Cargando...</p>
            </div>
          ) : (
            <>
              <div className="rounded-md border overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Fecha</TableHead>
                      <TableHead>Documento</TableHead>
                      <TableHead>{tipoReporte === 'ventas' ? 'Cliente' : 'Proveedor'}</TableHead>
                      <TableHead>Caja</TableHead>
                      <TableHead>Producto</TableHead>
                      <TableHead className="text-right">Cant.</TableHead>
                      <TableHead className="text-right">Subtotal</TableHead>
                      <TableHead className="text-right">IGV</TableHead>
                      <TableHead className="text-right">Total</TableHead>
                      <TableHead>Pago</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {tipoReporte === 'ventas' ? (
                      ventas.length === 0 ? (
                        <TableRow>
                          <TableCell colSpan={10} className="text-center py-8 text-muted-foreground">
                            No se encontraron ventas
                          </TableCell>
                        </TableRow>
                      ) : (
                        ventas.map((item, index) => (
                          <TableRow key={`${item.venta_id}-${index}`}>
                            <TableCell>{formatDate(item.fecha)}</TableCell>
                            <TableCell>{item.serie}-{item.numero}</TableCell>
                            <TableCell>
                              <div className="font-medium">{item.cliente?.nombre}</div>
                              <div className="text-xs text-muted-foreground">
                                {item.cliente?.numero_documento}
                              </div>
                            </TableCell>
                            <TableCell>{item.caja?.nombre}</TableCell>
                            <TableCell>
                              <div className="text-xs">{item.producto?.descripcion}</div>
                            </TableCell>
                            <TableCell className="text-right">{item.producto?.cantidad}</TableCell>
                            <TableCell className="text-right">
                              {formatMoney(item.montos?.subtotal_gravado)}
                            </TableCell>
                            <TableCell className="text-right">
                              {formatMoney(item.montos?.igv_gravado)}
                            </TableCell>
                            <TableCell className="text-right font-medium">
                              {formatMoney(item.montos?.importe_total)}
                            </TableCell>
                            <TableCell>
                              <Badge variant="outline">{item.forma_pago}</Badge>
                            </TableCell>
                          </TableRow>
                        ))
                      )
                    ) : (
                      compras.length === 0 ? (
                        <TableRow>
                          <TableCell colSpan={10} className="text-center py-8 text-muted-foreground">
                            No se encontraron compras
                          </TableCell>
                        </TableRow>
                      ) : (
                        compras.map((item, index) => (
                          <TableRow key={`${item.compra_id}-${index}`}>
                            <TableCell>{formatDate(item.fecha)}</TableCell>
                            <TableCell>{item.serie}-{item.numero}</TableCell>
                            <TableCell>
                              <div className="font-medium">{item.proveedor?.razon_social}</div>
                              <div className="text-xs text-muted-foreground">
                                {item.proveedor?.numero_documento}
                              </div>
                            </TableCell>
                            <TableCell>{item.caja?.nombre}</TableCell>
                            <TableCell>
                              <div className="text-xs">{item.producto?.descripcion}</div>
                            </TableCell>
                            <TableCell className="text-right">{item.producto?.cantidad}</TableCell>
                            <TableCell className="text-right">
                              {formatMoney(item.montos?.total_gravado)}
                            </TableCell>
                            <TableCell className="text-right">
                              {formatMoney(item.montos?.total_igv)}
                            </TableCell>
                            <TableCell className="text-right font-medium">
                              {formatMoney(item.montos?.importe_total)}
                            </TableCell>
                            <TableCell>
                              <Badge variant="outline">{item.forma_pago}</Badge>
                            </TableCell>
                          </TableRow>
                        ))
                      )
                    )}
                  </TableBody>
                </Table>
              </div>

              {/* Paginación */}
              {pagination.pages > 1 && (
                <div className="flex items-center justify-between mt-4">
                  <p className="text-sm text-muted-foreground">
                    Página {pagination.page} de {pagination.pages}
                  </p>
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                      disabled={currentPage === 1}
                    >
                      <ChevronLeft className="h-4 w-4" />
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setCurrentPage(p => Math.min(pagination.pages, p + 1))}
                      disabled={currentPage === pagination.pages}
                    >
                      <ChevronRight className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export default ReportesPage;
