import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileText, Plus, Search, Filter, Calendar, DollarSign, CheckCircle, XCircle, Clock, AlertCircle, Send, Building2 } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { useAuth } from '@/hooks/useAuth';
import { comprobantesApi, clientesApi, type ComprobanteResponse, type ClienteResponse } from '@/lib/api';
import { APP_CONFIG } from '@/lib/config';
import { detectarTipoEmpresaId } from '@/lib/utils';
import { toast } from '@/lib/toast';
import { PDFViewer } from '@/components/PDFViewer';

interface Factura {
  id: number;
  serie_numero: string;
  serie: string;
  numero: string;
  tipo_comprobante: string;
  tipo_comprobante_label: string;
  cliente: string;
  ruc_cliente: string;
  fecha_emision: string;
  fecha_vencimiento: string;
  total: number;
  estado_sunat: string;
  estado: string;
  observaciones: string;
  created_at: string;
}

export function FacturasPage() {
  const navigate = useNavigate();
  const { hasPermission, token, user, isSuperAdmin } = useAuth();
  const [facturas, setFacturas] = useState<Factura[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterEstado, setFilterEstado] = useState<string>('');
  const [filterTipo, setFilterTipo] = useState<string>('');
  const [filterMes, setFilterMes] = useState<string>('');
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalItems, setTotalItems] = useState(0);
  const [clientesMap, setClientesMap] = useState<Record<number, { razon_social: string, numero_documento: string }>>({});
  
  // Estado para el filtro de empresa (RUC o UUID)
  const [empresaFilter, setEmpresaFilter] = useState<string>('');
  const [empresaFilterTipo, setEmpresaFilterTipo] = useState<'UUID' | 'RUC' | 'TEXT' | null>(null);
  
  // Estados para el visor de PDF
  const [pdfViewerOpen, setPdfViewerOpen] = useState(false);
  const [pdfUrl, setPdfUrl] = useState<string>('');
  const [pdfFileName, setPdfFileName] = useState<string>('');

  // Actualizar tipo de empresaFilter cuando cambia
  useEffect(() => {
    if (empresaFilter) {
      setEmpresaFilterTipo(detectarTipoEmpresaId(empresaFilter));
    } else {
      setEmpresaFilterTipo(null);
    }
  }, [empresaFilter]);

  // Cargar facturas reales desde la API
  useEffect(() => {
    const cargarFacturas = async () => {
      if (!token) return;
      
      setLoading(true);
      setError(null);
      
      try {
        // Usar la empresa del usuario por defecto
        let empresaId = user?.empresa_id || '';
        let clienteRuc: string | undefined = undefined;
        
        // Si hay un filtro aplicado
        if (empresaFilter) {
          // Si parece ser un UUID (contiene guiones), usarlo como empresa
          if (empresaFilter.includes('-')) {
            empresaId = empresaFilter;
          }
          // Si parece ser un RUC (11 dígitos), usarlo como filtro de cliente
          else if (empresaFilter.length === 11 && /^\d{11}$/.test(empresaFilter)) {
            clienteRuc = empresaFilter;
            console.log(`[FacturasPage] Buscando ventas del cliente con RUC: ${clienteRuc}`);
          }
          // Si no es válido, ignorar y mostrar advertencia
          else {
            console.warn('Filtro no válido, usando empresa del usuario');
            setEmpresaFilter('');
          }
        }
        
        if (!empresaId && !clienteRuc) {
          setError('No se ha configurado el ID de empresa.');
          setLoading(false);
          return;
        }
        
        console.log(`[FacturasPage] Consultando facturas: empresa_id=${empresaId}, cliente_ruc=${clienteRuc}`);
        
        const response = await comprobantesApi.listarComprobantes(
          token, 
          empresaId, 
          currentPage, 
          20,
          {
            cliente_ruc: clienteRuc,
            estado: filterEstado || undefined,
            tipo_comprobante: filterTipo || undefined,
          }
        );
        
        // Mapear los datos de la API al formato de la UI
        // La API retorna { success: true, data: [...], pagination: {...} }
        const facturasMapeadas: Factura[] = (response.data || []).map((item: any) => {
          const [serie, numero] = item.serie_numero?.split('-') || ['', ''];
          
          // Extraer RUC del documento_cliente (formato: "6-20123456789")
          const docParts = item.documento_cliente?.split('-') || ['', ''];
          const rucCliente = docParts[1] || '';
          
          return {
            id: item.id,
            serie_numero: item.serie_numero,
            serie: serie || 'F001',
            numero: numero || item.id.toString().padStart(6, '0'),
            tipo_comprobante: item.tipo_comprobante,
            tipo_comprobante_label: getTipoComprobanteLabel(item.tipo_comprobante),
            cliente: item.cliente || 'Cliente ID: ' + item.cliente_id,
            ruc_cliente: rucCliente,
            fecha_emision: item.fecha_emision || item.fecha_creacion,
            fecha_vencimiento: item.fecha_emision || item.fecha_creacion,
            total: item.total,
            estado_sunat: item.estado_sunat || 'PENDIENTE',
            estado: item.estado || 'EMITIDO',
            observaciones: item.observaciones || '',
            created_at: item.fecha_creacion,
          };
        }).sort((a, b) => {
          // Ordenar por fecha descendente (últimas primero)
          const fechaA = new Date(a.fecha_emision).getTime();
          const fechaB = new Date(b.fecha_emision).getTime();
          return fechaB - fechaA;
        });
        
        setFacturas(facturasMapeadas);
        setTotalPages(response.pagination?.pages || 1);
        setTotalItems(response.pagination?.total || 0);
        
        // Verificar facturas próximas a vencer (crédito)
        const hoy = new Date();
        const tresDias = new Date(hoy.getTime() + (3 * 24 * 60 * 60 * 1000));
        const sieteDias = new Date(hoy.getTime() + (7 * 24 * 60 * 60 * 1000));
        
        const facturasPorVencer = facturasMapeadas.filter(f => {
          if (!f.fecha_vencimiento) return false;
          const fechaVenc = new Date(f.fecha_vencimiento);
          // Solo facturas pendientes de pago (estado_sunat EMITIDO o GENERADO)
          return ['EMITIDO', 'GENERADO', 'PENDIENTE'].includes(f.estado_sunat) && 
                 fechaVenc >= hoy && fechaVenc <= sieteDias;
        });
        
        const facturasVencidas = facturasMapeadas.filter(f => {
          if (!f.fecha_vencimiento) return false;
          const fechaVenc = new Date(f.fecha_vencimiento);
          return ['EMITIDO', 'GENERADO', 'PENDIENTE'].includes(f.estado_sunat) && 
                 fechaVenc < hoy;
        });
        
        // Mostrar notificaciones de vencimiento
        if (facturasVencidas.length > 0) {
          toast.error(`${facturasVencidas.length} facturas vencidas`, {
            description: `Revisa las facturas pendientes de pago que ya vencieron`,
            duration: 8000,
            action: {
              label: 'Ver facturas',
              onClick: () => setFilterEstado('PENDIENTE')
            }
          });
        }
        
        if (facturasPorVencer.length > 0) {
          const urgentes = facturasPorVencer.filter(f => {
            const fechaVenc = new Date(f.fecha_vencimiento);
            return fechaVenc <= tresDias;
          });
          
          if (urgentes.length > 0) {
            toast.warning(`⚠️ ${urgentes.length} facturas vencen en 3 días o menos`, {
              description: 'Revisa las facturas próximas a vencer',
              duration: 6000,
              action: {
                label: 'Ver facturas',
                onClick: () => setFilterEstado('PENDIENTE')
              }
            });
          } else {
            toast.info(`${facturasPorVencer.length} facturas vencen esta semana`, {
              description: 'Revisa las facturas próximas a vencer',
              duration: 5000
            });
          }
        }
      } catch (err: any) {
        console.error('Error cargando facturas:', err);
        setError(err.message || 'Error al cargar las facturas desde el servidor');
      } finally {
        setLoading(false);
      }
    };

    if (hasPermission('ventas', 'R')) {
      cargarFacturas();
    }
   }, [hasPermission, token, user?.empresa_id, isSuperAdmin, currentPage, empresaFilter, filterEstado, filterTipo]);

   // Cargar clientes para mapeo
   useEffect(() => {
     const cargarClientes = async () => {
       if (!token || !hasPermission('clientes', 'R')) return;
       
       try {
         const empresaId = isSuperAdmin ? '' : (user?.empresa_id || '');
         // Solo cargar clientes si tenemos un empresaId válido
         if (!empresaId) {
           console.log('[FacturasPage] No hay empresa_id disponible, omitiendo carga de clientes');
           return;
         }
         const response = await clientesApi.listarClientes(token, empresaId, 1, 100);
         
          const map: Record<number, { razon_social: string, numero_documento: string }> = {};
          (response || []).forEach((c: ClienteResponse) => {  // Backend retorna array directo
            map[c.id] = {
              razon_social: c.razon_social,
              numero_documento: c.numero_documento
            };
          });
         setClientesMap(map);
       } catch (err) {
         console.error('Error cargando clientes para mapeo:', err);
       }
     };
     
     cargarClientes();
   }, [token, user?.empresa_id, isSuperAdmin, hasPermission]);

   const getTipoComprobanteLabel = (tipo: string): string => {
    const tipos: Record<string, string> = {
      '01': 'Factura',
      '03': 'Boleta',
      '07': 'Nota de Crédito',
      '08': 'Nota de Débito',
    };
    return tipos[tipo] || tipo;
  };

  const handleNuevaFactura = () => {
    navigate('/nueva-factura');
  };



  const descargarPDFConToken = async (factura: Factura, descargar: boolean = false) => {
    if (!token) {
      toast.error('No hay token de autenticación');
      return;
    }
    
    try {
      const baseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
      const response = await fetch(`${baseUrl}/api/v1/comprobantes/${factura.id}/descargar-pdf`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      if (!response.ok) {
        throw new Error(`Error ${response.status}: ${response.statusText}`);
      }
      
      const pdfBlob = await response.blob();
      const pdfObjectUrl = window.URL.createObjectURL(pdfBlob);
      
      if (descargar) {
        // Descargar el archivo directamente
        const a = document.createElement('a');
        a.href = pdfObjectUrl;
        a.download = `${factura.serie_numero}.pdf`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        toast.success(`PDF descargado: ${factura.serie_numero}`);
        
        // Liberar el objeto URL después de descargar
        setTimeout(() => {
          window.URL.revokeObjectURL(pdfObjectUrl);
        }, 5000);
      } else {
        // Abrir en visor embebido (tipo SUNAT/Clave SOL)
        setPdfUrl(pdfObjectUrl);
        setPdfFileName(`${factura.serie_numero}.pdf`);
        setPdfViewerOpen(true);
      }
      
    } catch (error: any) {
      console.error('Error al obtener PDF:', error);
      toast.error(error.message || 'Error al descargar el PDF');
    }
  };

  const handleDescargarPDF = (factura: Factura) => {
    descargarPDFConToken(factura, true);
  };

  const handleVerPDF = (factura: Factura) => {
    descargarPDFConToken(factura, false);
  };

  const handleEnviarSunat = async (facturaId: number) => {
    if (!confirm('¿Estás seguro de enviar esta factura a SUNAT?')) return;
    if (!token) return;
    
    try {
      setLoading(true);
      const response = await comprobantesApi.enviarComprobanteSunat(token, facturaId);
      
      if (response.success) {
        alert(`✓ Factura enviada exitosamente a SUNAT\nEstado: ${response.data.estado}`);
        // Recargar la lista
        window.location.reload();
      } else {
        alert(`✗ Error al enviar: ${response.message}`);
      }
    } catch (err: any) {
      alert(`✗ Error: ${err.message || 'No se pudo enviar a SUNAT'}`);
    } finally {
      setLoading(false);
    }
  };

  const handleConsultarEstado = async (facturaId: number) => {
    if (!token) return;
    
    try {
      const response = await comprobantesApi.consultarEstadoSunat(token, facturaId);
      
      if (response.success) {
        alert(`Estado SUNAT: ${response.data.estado_sunat}`);
      } else {
        alert('No se pudo consultar el estado');
      }
    } catch (err: any) {
      alert(`Error: ${err.message || 'No se pudo consultar el estado'}`);
    }
  };

  // Filtrar facturas
  const filteredFacturas = facturas.filter(factura => {
    const matchesSearch = 
      `${factura.serie}-${factura.numero}`.includes(searchTerm) ||
      factura.serie_numero?.includes(searchTerm) ||
      factura.cliente.toLowerCase().includes(searchTerm.toLowerCase()) ||
      factura.ruc_cliente.includes(searchTerm);
    
    const matchesEstado = !filterEstado || factura.estado_sunat === filterEstado;
    const matchesTipo = !filterTipo || factura.tipo_comprobante === filterTipo;
    
    // Filtro por mes
    let matchesMes = true;
    if (filterMes && factura.fecha_emision) {
      const mesFactura = new Date(factura.fecha_emision).getMonth() + 1;
      matchesMes = mesFactura === parseInt(filterMes);
    }
    
    return matchesSearch && matchesEstado && matchesTipo && matchesMes;
  });

  // Obtener estados únicos
  const estadosSunat = ['GENERADO', 'PENDIENTE', 'ACEPTADO', 'RECHAZADO', 'ANULADO'];
  const tiposComprobante = [
    { value: '01', label: 'Factura' },
    { value: '03', label: 'Boleta' },
    { value: '07', label: 'Nota de Crédito' },
    { value: '08', label: 'Nota de Débito' },
  ];

  // Calcular estadísticas
  const totalFacturas = totalItems;
  const facturasEmitidas = facturas.filter(f => f.estado === 'EMITIDO').length;
  const facturasAceptadas = facturas.filter(f => f.estado_sunat === 'ACEPTADO').length;
  const facturasRechazadas = facturas.filter(f => f.estado_sunat === 'RECHAZADO').length;
  const facturasPendientes = facturas.filter(f => f.estado_sunat === 'PENDIENTE' || f.estado_sunat === 'GENERADO').length;
  const totalFacturado = facturas.reduce((sum, f) => sum + (f.total > 0 ? f.total : 0), 0);

  // Verificar permisos
  if (!hasPermission('ventas', 'R')) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Facturas</h1>
          <p className="text-muted-foreground">
            Gestiona tus facturas electrónicas
          </p>
        </div>
        <Alert>
          <AlertDescription>
            No tienes permisos para acceder a la gestión de facturas.
          </AlertDescription>
        </Alert>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Facturas</h1>
          <p className="text-muted-foreground">
            Gestiona tus facturas electrónicas con SUNAT
          </p>
        </div>
        {hasPermission('ventas', 'W') && (
          <Button onClick={handleNuevaFactura} className="flex items-center gap-2">
            <Plus className="h-4 w-4" />
            Nueva Factura
          </Button>
        )}
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {/* Estadísticas */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-6">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Total Facturas
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalFacturas}</div>
            <p className="text-xs text-muted-foreground">
              En el sistema
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Emitidas
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{facturasEmitidas}</div>
            <p className="text-xs text-muted-foreground">
              Facturas generadas
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Aceptadas SUNAT
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">{facturasAceptadas}</div>
            <p className="text-xs text-muted-foreground">
              Aceptadas por SUNAT
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Rechazadas
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-600">{facturasRechazadas}</div>
            <p className="text-xs text-muted-foreground">
              Rechazadas por SUNAT
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Pendientes
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-yellow-600">{facturasPendientes}</div>
            <p className="text-xs text-muted-foreground">
              Por enviar a SUNAT
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Total Facturado
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{APP_CONFIG.CURRENCY.SYMBOL} {totalFacturado.toLocaleString('es-PE', { minimumFractionDigits: 2 })}</div>
            <p className="text-xs text-muted-foreground">
              Monto total emitido
            </p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Lista de Facturas</CardTitle>
          <CardDescription>
            {totalItems > 0 ? `Mostrando ${filteredFacturas.length} de ${totalItems} facturas` : 'Todas las facturas emitidas y sus estados SUNAT'}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Filtros y búsqueda */}
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Buscar por serie, número, cliente o RUC..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>
            <div className="flex gap-2">
              <select
                value={filterTipo}
                onChange={(e) => setFilterTipo(e.target.value)}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                <option value="">Todos los tipos</option>
                {tiposComprobante.map((tipo) => (
                  <option key={tipo.value} value={tipo.value}>
                    {tipo.label}
                  </option>
                ))}
              </select>
              <select
                value={filterEstado}
                onChange={(e) => setFilterEstado(e.target.value)}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                <option value="">Todos los estados SUNAT</option>
                {estadosSunat.map((estado) => (
                  <option key={estado} value={estado}>
                    {estado}
                  </option>
                ))}
              </select>
              <select
                value={filterMes}
                onChange={(e) => setFilterMes(e.target.value)}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                <option value="">Todos los meses</option>
                <option value="01">Enero</option>
                <option value="02">Febrero</option>
                <option value="03">Marzo</option>
                <option value="04">Abril</option>
                <option value="05">Mayo</option>
                <option value="06">Junio</option>
                <option value="07">Julio</option>
                <option value="08">Agosto</option>
                <option value="09">Septiembre</option>
                <option value="10">Octubre</option>
                <option value="11">Noviembre</option>
                <option value="12">Diciembre</option>
              </select>
              <Button variant="outline" size="sm">
                <Filter className="h-4 w-4" />
              </Button>
            </div>
          </div>

          {/* Filtro de Empresa (RUC o UUID) */}
          <div className="flex flex-col sm:flex-row gap-4 p-4 border rounded-lg bg-muted/30">
            <div className="flex-1">
              <label className="text-xs text-muted-foreground mb-1 block">Filtrar por Cliente (RUC) o Empresa (UUID)</label>
              <div className="relative">
                <Building2 className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="RUC de cliente (11 dígitos) o UUID de empresa"
                  value={empresaFilter}
                  onChange={(e) => setEmpresaFilter(e.target.value)}
                  className="pl-10"
                />
              </div>
              {empresaFilterTipo && (
                <p className="text-xs text-muted-foreground mt-1">
                  Detectado: <Badge variant="outline" className="text-xs">{empresaFilterTipo}</Badge>
                  {empresaFilterTipo === 'RUC' && <span className="text-blue-600 ml-2">Se filtrarán ventas de este cliente</span>}
                  {empresaFilterTipo === 'UUID' && <span className="text-green-600 ml-2">Se filtrarán ventas de esta empresa</span>}
                  {empresaFilterTipo === 'TEXT' && <span className="text-amber-600 ml-2">No es un RUC ni UUID válido</span>}
                </p>
              )}
            </div>
            <div className="flex gap-2">
              <Button 
                variant="outline" 
                onClick={() => setEmpresaFilter('')}
                disabled={!empresaFilter}
              >
                Limpiar
              </Button>
              <Button 
                variant="default" 
                onClick={() => setCurrentPage(1)}
                disabled={!empresaFilter}
              >
                <Search className="h-4 w-4 mr-2" />
                Buscar
              </Button>
            </div>
          </div>

          {loading ? (
            <div className="text-center py-12">
              <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent mx-auto" />
              <p className="mt-2 text-muted-foreground">Cargando facturas...</p>
            </div>
          ) : filteredFacturas.length === 0 ? (
            <div className="text-center py-12 border rounded-lg">
              <FileText className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
              <h3 className="text-lg font-semibold mb-2">
                {searchTerm || filterEstado || filterTipo || filterMes ? 'No se encontraron facturas' : 'No hay facturas'}
              </h3>
              <p className="text-muted-foreground mb-4">
                {searchTerm || filterEstado || filterTipo 
                  ? 'Intenta con otros términos de búsqueda o filtros'
                  : 'Comienza creando tu primera factura'}
              </p>
              {hasPermission('ventas', 'W') && (
                <Button onClick={handleNuevaFactura} className="flex items-center gap-2 mx-auto">
                  <Plus className="h-4 w-4" />
                  Crear Primera Factura
                </Button>
              )}
            </div>
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b">
                      <th className="text-left py-3 px-4 font-medium">Comprobante</th>
                      <th className="text-left py-3 px-4 font-medium">Cliente</th>
                      <th className="text-left py-3 px-4 font-medium">Fecha</th>
                      <th className="text-left py-3 px-4 font-medium">Total</th>
                      <th className="text-left py-3 px-4 font-medium">Estado SUNAT</th>
                      <th className="text-left py-3 px-4 font-medium">Acciones</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredFacturas.map((factura) => (
                      <tr key={factura.id} className="border-b hover:bg-muted/50">
                        <td className="py-3 px-4">
                          <div>
                            <div className="font-medium">
                              {factura.serie_numero}
                            </div>
                            <div className="text-sm text-muted-foreground">
                              {factura.tipo_comprobante_label}
                            </div>
                          </div>
                        </td>
                        <td className="py-3 px-4">
                          <div>
                            <div className="font-medium">{factura.cliente}</div>
                            {factura.ruc_cliente && (
                              <div className="text-sm text-muted-foreground">
                                {factura.ruc_cliente}
                              </div>
                            )}
                          </div>
                        </td>
                        <td className="py-3 px-4">
                          <div className="space-y-1">
                            <div className="flex items-center gap-2 text-sm">
                              <Calendar className="h-3 w-3" />
                              {new Date(factura.fecha_emision).toLocaleDateString('es-PE')}
                            </div>
                          </div>
                        </td>
                        <td className="py-3 px-4">
                          <div className={`font-medium ${factura.total < 0 ? 'text-red-600' : ''}`}>
                            {APP_CONFIG.CURRENCY.SYMBOL} {Math.abs(factura.total).toLocaleString('es-PE', { minimumFractionDigits: 2 })}
                          </div>
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex flex-col gap-1">
                            <Badge 
                              variant={
                                factura.estado_sunat === 'ACEPTADO' ? "default" :
                                factura.estado_sunat === 'RECHAZADO' ? "destructive" : 
                                factura.estado_sunat === 'GENERADO' || factura.estado_sunat === 'PENDIENTE' ? "outline" : "secondary"
                              }
                              className="w-fit"
                            >
                              {factura.estado_sunat === 'ACEPTADO' ? (
                                <CheckCircle className="h-3 w-3 mr-1" />
                              ) : factura.estado_sunat === 'RECHAZADO' ? (
                                <XCircle className="h-3 w-3 mr-1" />
                              ) : (
                                <Clock className="h-3 w-3 mr-1" />
                              )}
                              {factura.estado_sunat}
                            </Badge>
                            <Badge variant="outline" className="w-fit text-xs">
                              {factura.estado}
                            </Badge>
                          </div>
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex gap-2">
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleVerPDF(factura)}
                              title="Ver PDF"
                            >
                              <FileText className="h-4 w-4" />
                            </Button>
                            {(factura.estado_sunat === 'GENERADO' || factura.estado_sunat === 'PENDIENTE') && hasPermission('ventas', 'W') && (
                              <Button
                                variant="default"
                                size="sm"
                                onClick={() => handleEnviarSunat(factura.id)}
                                title="Enviar a SUNAT"
                              >
                                <Send className="h-4 w-4" />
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

      {/* Información adicional */}
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <DollarSign className="h-5 w-5" />
              Resumen de Facturación
            </CardTitle>
            <CardDescription>
              Distribución por tipo de comprobante
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {tiposComprobante.map((tipo) => {
                const facturasTipo = facturas.filter(f => f.tipo_comprobante === tipo.value);
                const totalTipo = facturasTipo.reduce((sum, f) => sum + (f.total > 0 ? f.total : 0), 0);
                const countTipo = facturasTipo.length;
                
                if (countTipo === 0) return null;
                
                return (
                  <div key={tipo.value} className="space-y-2">
                    <div className="flex items-center justify-between text-sm">
                      <span>{tipo.label}</span>
                      <div className="flex items-center gap-4">
                        <span className="font-medium">{countTipo} comprobantes</span>
                        <span className="font-medium">
                          {APP_CONFIG.CURRENCY.SYMBOL} {totalTipo.toLocaleString('es-PE', { minimumFractionDigits: 2 })}
                        </span>
                      </div>
                    </div>
                    <div className="h-2 rounded-full bg-secondary">
                      <div 
                        className="h-full rounded-full bg-primary" 
                        style={{ 
                          width: `${(totalTipo / totalFacturado) * 100 || 0}%` 
                        }}
                      />
                    </div>
                  </div>
                );
              })}
              {facturas.length === 0 && (
                <p className="text-muted-foreground text-center py-4">
                  No hay facturas para mostrar
                </p>
              )}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <CheckCircle className="h-5 w-5" />
              Estado SUNAT
            </CardTitle>
            <CardDescription>
              Distribución de comprobantes por estado
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {estadosSunat.map((estado) => {
                const facturasEstado = facturas.filter(f => f.estado_sunat === estado);
                const countEstado = facturasEstado.length;
                
                if (countEstado === 0) return null;
                
                return (
                  <div key={estado} className="flex items-center justify-between p-3 rounded-lg border">
                    <div className="flex items-center gap-3">
                      {estado === 'ACEPTADO' ? (
                        <CheckCircle className="h-5 w-5 text-green-500" />
                      ) : estado === 'RECHAZADO' ? (
                        <XCircle className="h-5 w-5 text-red-500" />
                      ) : (
                        <Clock className="h-5 w-5 text-yellow-500" />
                      )}
                      <span>{estado}</span>
                    </div>
                    <Badge variant={estado === 'ACEPTADO' ? "default" : estado === 'RECHAZADO' ? "destructive" : "secondary"}>
                      {countEstado}
                    </Badge>
                  </div>
                );
              })}
              {facturas.length === 0 && (
                <p className="text-muted-foreground text-center py-4">
                  No hay facturas para mostrar
                </p>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
      
      {/* Visor de PDF Embebido - Tipo SUNAT/Clave SOL */}
      <PDFViewer 
        pdfUrl={pdfUrl}
        fileName={pdfFileName}
        isOpen={pdfViewerOpen}
        onClose={() => {
          setPdfViewerOpen(false);
          // Limpiar URL del blob
          if (pdfUrl) {
            window.URL.revokeObjectURL(pdfUrl);
            setPdfUrl('');
          }
        }}
      />
    </div>
  );
}
