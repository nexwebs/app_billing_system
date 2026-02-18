import { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileText, Plus, Eye, Search, Filter, Calendar, CheckCircle, XCircle, Clock, AlertCircle, Trash2, Building2, Package, Briefcase } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { useAuth } from '@/hooks/useAuth';
import { comprasApi } from '@/lib/api';
import { APP_CONFIG } from '@/lib/config';
import { detectarTipoEmpresaId } from '@/lib/utils';

interface Compra {
  id: number;
  serie: string;
  numero: string;
  serie_numero: string;
  proveedor: string;
  fecha_emision: string;
  total: number;
  estado: string;
  estado_pago: string;
  anulado: boolean;
  tipo_compra?: string;
  total_gravado?: number;
  total_exonerado?: number;
  total_inafecto?: number;
}

const TIPOS_COMPRA = [
  { value: '', label: 'Todos' },
  { value: 'PRODUCTO', label: 'Productos (Inventario)' },
  { value: 'GASTO', label: 'Gastos Operativos' },
];

const ESTADOS_COMPRA = [
  { value: '', label: 'Todos' },
  { value: 'REGISTRADO', label: 'Registrado' },
  { value: 'PENDIENTE', label: 'Pendiente' },
  { value: 'COMPLETADO', label: 'Completado' },
  { value: 'ANULADO', label: 'Anulado' },
];

export function ComprasPage() {
  const navigate = useNavigate();
  const { hasPermission, token, user } = useAuth();
  const [compras, setCompras] = useState<Compra[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  // Filtros
  const [searchTerm, setSearchTerm] = useState('');
  const [filterTipo, setFilterTipo] = useState<string>('');
  const [filterEstado, setFilterEstado] = useState<string>('');
  const [filterFechaInicio, setFilterFechaInicio] = useState<string>('');
  const [filterFechaFin, setFilterFechaFin] = useState<string>('');
  
  // Paginación
  const [currentPage, setCurrentPage] = useState(1);
  const [limit] = useState(20);
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  
  // Filtro de empresa - input del usuario (no aplica hasta hacer clic en Aplicar)
  const [inputEmpresaFilter, setInputEmpresaFilter] = useState<string>('');
  // Filtro de empresa aplicado (usado en la consulta)
  const [empresaFilter, setEmpresaFilter] = useState<string>('');
  const [empresaFilterTipo, setEmpresaFilterTipo] = useState<'UUID' | 'RUC' | 'TEXT' | null>(null);

  // Limpiar input al cargar para evitar errores con valores guardados
  useEffect(() => {
    setInputEmpresaFilter('');
    setEmpresaFilter('');
    setEmpresaFilterTipo(null);
  }, []);



  useEffect(() => {
    if (inputEmpresaFilter) {
      setEmpresaFilterTipo(detectarTipoEmpresaId(inputEmpresaFilter));
    } else {
      setEmpresaFilterTipo(null);
    }
  }, [inputEmpresaFilter]);

  const cargarCompras = async () => {
    if (!token) return;
    
    setLoading(true);
    setError(null);
    
    try {
      // Usar la empresa del usuario por defecto
      let empresaId = user?.empresa_id || '';
      let proveedorRuc: string | undefined = undefined;
      
      // Si hay un filtro aplicado
      if (empresaFilter) {
        // Si parece ser un UUID (contiene guiones), usarlo como empresa
        if (empresaFilter.includes('-')) {
          empresaId = empresaFilter;
        }
        // Si parece ser un RUC (11 dígitos), usarlo como filtro de proveedor
        else if (empresaFilter.length === 11 && /^\d{11}$/.test(empresaFilter)) {
          proveedorRuc = empresaFilter;
          console.log(`[DEBUG] Buscando compras del proveedor con RUC: ${proveedorRuc}`);
        }
        // Si no es válido, ignorar y mostrar advertencia
        else {
          console.warn('Filtro no válido, usando empresa del usuario');
          setInputEmpresaFilter('');
          setEmpresaFilter('');
        }
      }
      
      if (!empresaId && !proveedorRuc) {
        setError('No se ha configurado el ID de empresa.');
        setLoading(false);
        return;
      }
      
      // Usar valores actuales de estado
      console.log('[DEBUG] Enviando filtros a API:', {
        q: searchTerm || undefined,
        tipo_compra: filterTipo || undefined,
        estado: filterEstado || undefined,
        fecha_desde: filterFechaInicio || undefined,
        fecha_hasta: filterFechaFin || undefined,
        proveedor_ruc: proveedorRuc
      });
      
      const filtrosParaAPI = {
        q: searchTerm || undefined,
        tipo_compra: filterTipo || undefined,
        estado: filterEstado || undefined,
        fecha_desde: filterFechaInicio || undefined,
        fecha_hasta: filterFechaFin || undefined,
        proveedor_ruc: proveedorRuc,
      };
      
      const response = await comprasApi.listarCompras(token, empresaId, currentPage, limit, filtrosParaAPI);
      
       const comprasMapeadas: Compra[] = (response || []).map((item: any) => ({
        id: item.id,
        serie: item.serie,
        numero: item.numero,
        serie_numero: `${item.serie}-${item.numero}`,
        proveedor: item.razon_social_proveedor || item.proveedor || 'Proveedor no especificado',
        fecha_emision: item.fecha_emision,
        total: Number(item.importe_total || item.total || 0),
        estado: item.estado,
        estado_pago: item.estado_pago,
        anulado: item.anulado,
        tipo_compra: item.tipo_compra || item.tipo_item === 'GASTO' ? 'GASTO' : 'PRODUCTO',
        total_gravado: Number(item.total_gravado || 0),
        total_exonerado: Number(item.total_exonerado || 0),
        total_inafecto: Number(item.total_inafecto || 0),
      }));
      
      setCompras(comprasMapeadas);
    } catch (err: any) {
      console.error('Error cargando compras:', err);
      const errorMsg = err.message || 'Error al cargar las compras';
      setError(errorMsg);
      // Si el error es de empresa no encontrada, limpiar inmediatamente
      if (errorMsg.includes('Empresa') && errorMsg.includes('no encontrada')) {
        setInputEmpresaFilter('');
        setEmpresaFilter('');
        setEmpresaFilterTipo(null);
      }
    } finally {
      setLoading(false);
    }
  };

  // Cargar al inicio (sin filtros) - solo una vez al montar o cuando cambia el token
  useEffect(() => {
    if (hasPermission('compras', 'R') || hasPermission('all', 'R')) {
      // Solo cargar si no hay datos (primera carga)
      if (compras.length === 0) {
        cargarCompras();
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [hasPermission, token]);

  const handleNuevaCompra = () => {
    navigate('/nueva-compra');
  };

  const handleVerCompra = (compra: Compra) => {
    navigate(`/compras/${compra.id}`);
  };

  const handleAnularCompra = async (compraId: number) => {
    if (!confirm('¿Estás seguro de anular esta compra?')) return;
    if (!token) return;
    
    try {
      setLoading(true);
      await comprasApi.anularCompra(token, compraId);
      setCompras(compras.map(c => 
        c.id === compraId ? { ...c, anulado: true, estado: 'ANULADO' } : c
      ));
      alert('✓ Compra anulada');
    } catch (err: any) {
      alert(`✗ Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const limpiarFiltros = async () => {
    // Limpiar estados
    setSearchTerm('');
    setFilterTipo('');
    setFilterEstado('');
    setFilterFechaInicio('');
    setFilterFechaFin('');
    setCurrentPage(1);
    
    // Esperar a que React actualice los estados
    await new Promise(resolve => setTimeout(resolve, 100));
    
    // Recargar sin filtros
    cargarCompras();
  };

  const totalComprado = compras.filter(c => !c.anulado).reduce((sum, c) => sum + c.total, 0);
  const totalGravado = compras.filter(c => !c.anulado).reduce((sum, c) => sum + (c.total_gravado || 0), 0);
  const totalGastos = compras.filter(c => !c.anulado && c.tipo_compra === 'GASTO').reduce((sum, c) => sum + c.total, 0);

  if (!hasPermission('compras', 'R') && !hasPermission('all', 'R')) {
    return (
      <div className="space-y-6">
        <Alert><AlertDescription>No tienes permisos para ver compras.</AlertDescription></Alert>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold">Compras</h1>
          <p className="text-muted-foreground">Gestiona tus compras y gastos operativos</p>
        </div>
        {(hasPermission('compras', 'W') || hasPermission('all', 'W')) && (
          <Button onClick={handleNuevaCompra}>
            <Plus className="h-4 w-4 mr-2" />
            Nueva Compra
          </Button>
        )}
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            {error}
            {error.includes('Empresa') && error.includes('no encontrada') && (
              <span className="block mt-1 text-xs">
                El filtro de empresa no es válido. Se usará tu empresa por defecto.
              </span>
            )}
          </AlertDescription>
        </Alert>
      )}

      {/* Estadísticas */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm text-muted-foreground">Total Compras</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{compras.length}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm text-muted-foreground">Monto Total</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{APP_CONFIG.CURRENCY.SYMBOL} {totalComprado.toLocaleString('es-PE', { minimumFractionDigits: 2 })}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm text-muted-foreground">Gravado</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">{APP_CONFIG.CURRENCY.SYMBOL} {totalGravado.toLocaleString('es-PE', { minimumFractionDigits: 2 })}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm text-muted-foreground">Gastos Operativos</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-blue-600">{APP_CONFIG.CURRENCY.SYMBOL} {totalGastos.toLocaleString('es-PE', { minimumFractionDigits: 2 })}</div>
          </CardContent>
        </Card>
      </div>

      {/* Filtros */}
      <Card className="filtros-compras-card">
        <CardHeader>
          <CardTitle className="text-lg">Filtros</CardTitle>
        </CardHeader>
        <CardContent className="filtros-compras-content">
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
            <div>
              <label className="text-xs text-muted-foreground">Buscar por Número</label>
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  id="search-compras"
                  placeholder="Ej: 00012345, F001..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>
            
            <div>
              <label className="text-xs text-muted-foreground">Tipo</label>
              <select
                id="tipo-compras"
                value={filterTipo}
                onChange={(e) => setFilterTipo(e.target.value)}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              >
                {TIPOS_COMPRA.map(t => (
                  <option key={t.value} value={t.value}>{t.label}</option>
                ))}
              </select>
            </div>
            
            <div>
              <label className="text-xs text-muted-foreground">Estado</label>
              <select
                id="estado-compras"
                value={filterEstado}
                onChange={(e) => setFilterEstado(e.target.value)}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              >
                {ESTADOS_COMPRA.map(e => (
                  <option key={e.value} value={e.value}>{e.label}</option>
                ))}
              </select>
            </div>
            
            <div>
              <label className="text-xs text-muted-foreground">Fecha Inicio</label>
              <Input
                id="fecha-inicio-compras"
                type="date"
                value={filterFechaInicio}
                onChange={(e) => setFilterFechaInicio(e.target.value)}
              />
            </div>
            
            <div>
              <label className="text-xs text-muted-foreground">Fecha Fin</label>
              <Input
                id="fecha-fin-compras"
                type="date"
                value={filterFechaFin}
                onChange={(e) => setFilterFechaFin(e.target.value)}
              />
            </div>
          </div>
          
          <div className="mt-2 p-2 bg-blue-50 border border-blue-200 rounded text-xs text-blue-700">
            <strong>Nota:</strong> El filtro incluye registros hasta el <strong>final del día</strong> seleccionado en "Fecha Fin". 
            Si seleccionas la misma fecha en inicio y fin, verás todos los registros de ese día.
          </div>
          
          <div className="flex gap-2 mt-4">
            <Button 
              type="button"
              onClick={async () => { 
                console.log('[DEBUG] Click Buscar - Estados ANTES:', { 
                  searchTerm, filterTipo, filterEstado, filterFechaInicio, filterFechaFin 
                });
                
                setCurrentPage(1);
                
                // Esperar a que React actualice los estados
                await new Promise(resolve => setTimeout(resolve, 100));
                
                // Ahora llamar a cargarCompras directamente
                console.log('[DEBUG] Click Buscar - Estados DESPUÉS:', { 
                  searchTerm, filterTipo, filterEstado, filterFechaInicio, filterFechaFin 
                });
                
                cargarCompras();
              }} 
              variant="default"
            >
              <Search className="h-4 w-4 mr-2" />
              Buscar
            </Button>
            <Button onClick={limpiarFiltros} variant="outline">
              <Filter className="h-4 w-4 mr-2" />
              Limpiar
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Filtro de Empresa */}
      <Card className="bg-muted/30">
        <CardContent className="pt-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="flex-1">
              <label className="text-xs text-muted-foreground">Filtrar por Proveedor (RUC) o Empresa (UUID)</label>
              <div className="relative">
                <Building2 className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="RUC de proveedor (11 dígitos) o UUID de empresa"
                  value={inputEmpresaFilter}
                  onChange={(e) => setInputEmpresaFilter(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>
            <div className="flex items-end gap-2">
              <Button onClick={() => { setEmpresaFilter(inputEmpresaFilter); setCurrentPage(1); setRefreshTrigger(prev => prev + 1); }} variant="default">
                Aplicar
              </Button>
              <Button onClick={() => { setInputEmpresaFilter(''); setEmpresaFilter(''); setEmpresaFilterTipo(null); setCurrentPage(1); setRefreshTrigger(prev => prev + 1); }} variant="outline">
                Limpiar
              </Button>
            </div>
          </div>
          {empresaFilterTipo && (
            <span className="text-xs mt-1">
              Detectado: <Badge variant="outline">{empresaFilterTipo}</Badge>
            </span>
          )}
        </CardContent>
      </Card>

      {/* Tabla de Compras */}
      <Card>
        <CardHeader>
          <CardTitle>Lista de Compras ({compras.length})</CardTitle>
          <CardDescription>
            {filterTipo === 'GASTO' ? 'Solo gastos operativos' : filterTipo === 'PRODUCTO' ? 'Solo productos' : 'Todas las compras'}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="text-center py-12">
              <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent mx-auto" />
              <p className="mt-2 text-muted-foreground">Cargando...</p>
            </div>
          ) : compras.length === 0 ? (
            <div className="text-center py-12">
              <FileText className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
              <h3 className="text-lg font-semibold">No hay compras</h3>
              <p className="text-muted-foreground mb-4">Comienza registrando una compra</p>
              <Button onClick={handleNuevaCompra}>
                <Plus className="h-4 w-4 mr-2" />
                Registrar Compra
              </Button>
            </div>
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b">
                      <th className="text-left py-3 px-4 font-medium">Comprobante</th>
                      <th className="text-left py-3 px-4 font-medium">Tipo</th>
                      <th className="text-left py-3 px-4 font-medium">Proveedor</th>
                      <th className="text-left py-3 px-4 font-medium">Fecha</th>
                      <th className="text-right py-3 px-4 font-medium">Total</th>
                      <th className="text-left py-3 px-4 font-medium">Estado</th>
                      <th className="text-left py-3 px-4 font-medium">Acciones</th>
                    </tr>
                  </thead>
                  <tbody>
                    {compras.map((compra) => (
                      <tr key={compra.id} className={`border-b hover:bg-muted/50 ${compra.anulado ? 'opacity-50' : ''}`}>
                        <td className="py-3 px-4">
                          <div className="font-medium">{compra.serie_numero}</div>
                          <div className="text-sm text-muted-foreground">{compra.anulado ? 'Anulado' : 'Activo'}</div>
                        </td>
                        <td className="py-3 px-4">
                          <Badge variant={compra.tipo_compra === 'GASTO' ? 'secondary' : 'default'}>
                            {compra.tipo_compra === 'GASTO' ? (
                              <><Briefcase className="h-3 w-3 mr-1" />Gasto</>
                            ) : (
                              <><Package className="h-3 w-3 mr-1" />Producto</>
                            )}
                          </Badge>
                        </td>
                        <td className="py-3 px-4 font-medium">{compra.proveedor}</td>
                        <td className="py-3 px-4">
                          <div className="flex items-center gap-2 text-sm">
                            <Calendar className="h-3 w-3" />
                            {new Date(compra.fecha_emision).toLocaleDateString('es-PE')}
                          </div>
                        </td>
                        <td className="py-3 px-4 text-right font-medium">
                          {APP_CONFIG.CURRENCY.SYMBOL} {compra.total.toLocaleString('es-PE', { minimumFractionDigits: 2 })}
                        </td>
                        <td className="py-3 px-4">
                          <Badge variant={compra.estado === 'COMPLETADO' ? 'default' : compra.estado === 'ANULADO' ? 'destructive' : 'outline'}>
                            {compra.estado === 'COMPLETADO' ? <CheckCircle className="h-3 w-3 mr-1" /> : 
                             compra.estado === 'ANULADO' ? <XCircle className="h-3 w-3 mr-1" /> : 
                             <Clock className="h-3 w-3 mr-1" />}
                            {compra.estado}
                          </Badge>
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex gap-2">
                            <Button variant="outline" size="sm" onClick={() => handleVerCompra(compra)} title="Ver">
                              <Eye className="h-3 w-3" />
                            </Button>
                            {!compra.anulado && (hasPermission('compras', 'D') || hasPermission('all', 'D')) && (
                              <Button variant="outline" size="sm" onClick={() => handleAnularCompra(compra.id)} title="Anular" className="text-red-600">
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
              
              {/* Paginación */}
              <div className="flex items-center justify-between pt-4 border-t">
                <div className="text-sm text-muted-foreground">
                  Página {currentPage}
                </div>
                <div className="flex gap-2">
                  <Button 
                    variant="outline" 
                    size="sm" 
                    onClick={async () => {
                      setCurrentPage(p => Math.max(1, p - 1));
                      await new Promise(resolve => setTimeout(resolve, 100));
                      cargarCompras();
                    }} 
                    disabled={currentPage === 1}
                  >
                    Anterior
                  </Button>
                  <Button 
                    variant="outline" 
                    size="sm" 
                    onClick={async () => {
                      setCurrentPage(p => p + 1);
                      await new Promise(resolve => setTimeout(resolve, 100));
                      cargarCompras();
                    }} 
                    disabled={compras.length < limit}
                  >
                    Siguiente
                  </Button>
                </div>
              </div>
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export default ComprasPage;
