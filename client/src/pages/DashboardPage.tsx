import { useEffect, useState } from 'react';
import { 
  DollarSign, 
  Users, 
  FileText, 
  ArrowUpRight,
  ArrowDownRight,
  Shield,
  UserCheck,
  Package,
  Store,
  Activity,
  Loader2,
  TrendingUp,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Clock,
  Building2,
  Receipt,
  Crown,
  Zap,
  Send,
  RefreshCw
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/hooks/useAuth';
import { 
  dashboardApi,
  type ComprobanteResponse
} from '@/lib/api';
import { APP_CONFIG } from '@/lib/config';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';

interface StatsCardProps {
  title: string;
  value: string;
  description: string;
  icon: React.ElementType;
  trend?: 'up' | 'down' | 'neutral';
  trendValue?: string;
  onClick?: () => void;
  className?: string;
}

function StatsCard({ title, value, description, icon: Icon, trend = 'neutral', trendValue, onClick, className = '' }: StatsCardProps) {
  return (
    <Card className={`${onClick ? 'cursor-pointer hover:shadow-md hover:border-primary/30 transition-all duration-200' : ''} ${className} border-l-4`} onClick={onClick}>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">{title}</CardTitle>
        <Icon className="h-4 w-4 text-primary/70" />
      </CardHeader>
      <CardContent className="pt-0">
        <div className="text-2xl font-bold tracking-tight">{value}</div>
        <p className="text-xs text-muted-foreground mt-1">{description}</p>
        {trendValue && (
          <div className="flex items-center gap-1 mt-2">
            {trend === 'up' ? (
              <ArrowUpRight className="h-3 w-3 text-green-500" />
            ) : trend === 'down' ? (
              <ArrowDownRight className="h-3 w-3 text-red-500" />
            ) : null}
            <span className={`text-xs font-medium ${
              trend === 'up' ? 'text-green-600' : 
              trend === 'down' ? 'text-red-600' : 
              'text-muted-foreground'
            }`}>
              {trendValue}
            </span>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

interface DashboardStats {
  // Ventas y Facturación
  ventasTotales: number;
  ventasMes: number;
  comprasMes: number;
  facturasEmitidas: number;
  facturasAceptadas: number;
  facturasRechazadas: number;
  facturasPendientes: number;
  facturasAnuladas: number;
  tasaExitoSunat: number;
  
  // Caja
  saldoCaja: number;
  cajasAbiertas: number;
  
  // Productos
  productosActivos: number;
  productosBajoStock: number;
  productosSinStock: number;
  
  // Empresas (SuperAdmin)
  empresasActivas: number;
  empresasNuevas: number;
  
  // Usuarios
  usuariosActivos: number;
  usuariosOnline: number;
  
  // Sistema
  rolesConfigurados: number;
  permisosActivos: number;
  sucursalesConfiguradas: number;
  seriesConfiguradas: number;
  
  // Datos
  comprobantesRecientes: ComprobanteResponse[];
  actividadesRecientes: any[];
  clientesTop: any[];
  productosTop: any[];
  alertas: any[];
}

export function DashboardPage() {
  const navigate = useNavigate();
  const [greeting, setGreeting] = useState('');
  const [stats, setStats] = useState<DashboardStats>({
    ventasTotales: 0,
    ventasMes: 0,
    comprasMes: 0,
    ventasSemana: 0,
    facturasEmitidas: 0,
    facturasAceptadas: 0,
    facturasRechazadas: 0,
    facturasPendientes: 0,
    facturasAnuladas: 0,
    tasaExitoSunat: 0,
    saldoCaja: 0,
    cajasAbiertas: 0,
    clientesActivos: 0,
    clientesNuevos: 0,
    clientesConDeuda: 0,
    productosActivos: 0,
    productosBajoStock: 0,
    productosSinStock: 0,
    empresasActivas: 0,
    empresasNuevas: 0,
    usuariosActivos: 0,
    usuariosOnline: 0,
    rolesConfigurados: 0,
    permisosActivos: 24,
    sucursalesConfiguradas: 0,
    seriesConfiguradas: 0,
    comprobantesRecientes: [],
    actividadesRecientes: [],
    clientesTop: [],
    productosTop: [],
    alertas: [],
  });
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const { user, token, isSuperAdmin, isAdmin, roleName, hasPermission } = useAuth();

  useEffect(() => {
    const hour = new Date().getHours();
    if (hour < 12) setGreeting('Buenos días');
    else if (hour < 18) setGreeting('Buenas tardes');
    else setGreeting('Buenas noches');
  }, []);

  // Cargar datos reales del dashboard usando el endpoint consolidado
  const cargarDatosDashboard = async () => {
    if (!token) return;
    
    setRefreshing(true);
    try {
      // Usar el nuevo endpoint consolidado
      const response = await dashboardApi.obtenerEstadisticas(token);
      
      if (!response.success) {
        throw new Error('Error en la respuesta del servidor');
      }
      
      const { data } = response;
      
      // Mapear datos del backend al estado del dashboard
      setStats({
        ventasTotales: data.facturacion.ventas_totales,
        ventasMes: data.facturacion.ventas_mes,
        comprasMes: data.compras?.compras_mes || 0,
        ventasSemana: data.facturacion.ventas_semana,
        facturasEmitidas: data.facturacion.comprobantes_total,
        facturasAceptadas: data.facturacion.aceptados,
        facturasRechazadas: data.facturacion.rechazados,
        facturasPendientes: data.facturacion.pendientes,
        facturasAnuladas: data.facturacion.anulados,
        tasaExitoSunat: data.facturacion.tasa_exito,
        saldoCaja: data.caja?.saldo_total || 0,
        cajasAbiertas: data.caja?.cajas_abiertas || 0,
        clientesActivos: data.clientes?.total || 0,
        clientesNuevos: data.clientes?.nuevos_mes || 0,
        clientesConDeuda: 0,
        productosActivos: data.productos.total,
        productosBajoStock: data.productos.bajo_stock,
        productosSinStock: data.productos.sin_stock,
        empresasActivas: data.sistema.empresas,
        empresasNuevas: 0,
        usuariosActivos: data.sistema.usuarios,
        usuariosOnline: Math.floor(data.sistema.usuarios * 0.3),
        rolesConfigurados: data.sistema.roles,
        permisosActivos: 24,
        sucursalesConfiguradas: data.sistema.sucursales,
        seriesConfiguradas: data.sistema.series,
        comprobantesRecientes: data.facturacion.comprobantes_recientes,
        actividadesRecientes: data.facturacion.comprobantes_recientes.slice(0, 5).map((f: any, idx: number) => ({
          id: idx,
          tipo: f.tipo_comprobante === '01' ? 'factura' : f.tipo_comprobante === '03' ? 'boleta' : 'nota',
          descripcion: `Comprobante ${f.serie_numero} - S/ ${(f.total || 0).toFixed(2)}`,
          estado: f.estado_sunat,
          fecha: f.created_at,
        })),
        clientesTop: [],
        productosTop: [],
        alertas: data.alertas.map((a: any) => ({
          tipo: a.tipo,
          mensaje: a.mensaje,
          accion: a.accion,
          link: a.link
        })),
      });

      // Mostrar notificaciones toast para alertas importantes
      if (data.alertas && data.alertas.length > 0) {
        data.alertas.forEach((alerta) => {
          if (alerta.tipo === 'error') {
            toast.error(alerta.mensaje, {
              action: alerta.accion ? {
                label: alerta.accion,
                onClick: () => navigate(alerta.link)
              } : undefined
            });
          } else if (alerta.tipo === 'warning') {
            toast.warning(alerta.mensaje, {
              action: alerta.accion ? {
                label: alerta.accion,
                onClick: () => navigate(alerta.link)
              } : undefined
            });
          } else {
            toast.info(alerta.mensaje, {
              action: alerta.accion ? {
                label: alerta.accion,
                onClick: () => navigate(alerta.link)
              } : undefined
            });
          }
        });
      }

      // Notificaciones automáticas basadas en métricas
      if (data.productos.bajo_stock > 0) {
        toast.warning(
          `${data.productos.bajo_stock} productos con stock bajo`,
          {
            description: 'Revisa el inventario',
            action: {
              label: 'Ver productos',
              onClick: () => navigate('/productos')
            }
          }
        );
      }

      if (data.productos.sin_stock > 0) {
        toast.error(
          `${data.productos.sin_stock} productos sin stock`,
          {
            description: 'Productos agotados',
            action: {
              label: 'Ver productos',
              onClick: () => navigate('/productos')
            }
          }
        );
      }

      if (data.facturacion.rechazados > 0) {
        toast.error(
          `${data.facturacion.rechazados} comprobantes rechazados por SUNAT`,
          {
            description: 'Revisa los errores',
            action: {
              label: 'Ver facturas',
              onClick: () => navigate('/facturas')
            }
          }
        );
      }

      if (data.facturacion.pendientes > 0) {
        toast.info(
          `${data.facturacion.pendientes} comprobantes pendientes de envío`,
          {
            description: 'Por enviar a SUNAT',
            action: {
              label: 'Ver pendientes',
              onClick: () => navigate('/facturas')
            }
          }
        );
      }

      // Notificaciones de vencimiento de facturas (si hay datos de comprobantes recientes)
      if (data.facturacion.comprobantes_recientes && data.facturacion.comprobantes_recientes.length > 0) {
        const hoy = new Date();
        const tresDias = new Date(hoy.getTime() + (3 * 24 * 60 * 60 * 1000));
        const sieteDias = new Date(hoy.getTime() + (7 * 24 * 60 * 60 * 1000));
        
        const comprobantesPorVencer = data.facturacion.comprobantes_recientes.filter((comp: any) => {
          if (!comp.fecha_vencimiento) return false;
          const fechaVenc = new Date(comp.fecha_vencimiento);
          // Solo comprobantes pendientes de pago
          return ['EMITIDO', 'GENERADO', 'PENDIENTE'].includes(comp.estado_sunat) && 
                 fechaVenc >= hoy && fechaVenc <= sieteDias;
        });
        
        const comprobantesVencidos = data.facturacion.comprobantes_recientes.filter((comp: any) => {
          if (!comp.fecha_vencimiento) return false;
          const fechaVenc = new Date(comp.fecha_vencimiento);
          return ['EMITIDO', 'GENERADO', 'PENDIENTE'].includes(comp.estado_sunat) && 
                 fechaVenc < hoy;
        });
        
        if (comprobantesVencidos.length > 0) {
          toast.error(
            `${comprobantesVencidos.length} comprobantes vencidos`,
            {
              description: 'Revisa las facturas pendientes de pago que ya vencieron',
              duration: 8000,
              action: {
                label: 'Ver facturas',
                onClick: () => navigate('/facturas')
              }
            }
          );
        }
        
        if (comprobantesPorVencer.length > 0) {
          const urgentes = comprobantesPorVencer.filter((comp: any) => {
            const fechaVenc = new Date(comp.fecha_vencimiento);
            return fechaVenc <= tresDias;
          });
          
          if (urgentes.length > 0) {
            toast.warning(
              `⚠️ ${urgentes.length} comprobantes vencen en 3 días o menos`,
              {
                description: 'Revisa las facturas próximas a vencer',
                duration: 6000,
                action: {
                  label: 'Ver facturas',
                  onClick: () => navigate('/facturas')
                }
              }
            );
          }
        }
      }

      // Notificación de éxito al cargar
      if (!refreshing) {
        toast.success('Dashboard actualizado', {
          description: 'Datos cargados correctamente'
        });
      }

    } catch (error) {
      console.error('Error cargando datos del dashboard:', error);
      toast.error('Error al cargar dashboard', {
        description: 'No se pudieron obtener los datos'
      });
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    cargarDatosDashboard();
  }, [token, isSuperAdmin, user?.empresa_id]);

  const userName = user?.nombres ? `${user.nombres} ${user.apellidos || ''}`.trim() : user?.username || 'Usuario';

  const getRoleBadgeStyles = () => {
    if (isSuperAdmin) {
      return 'bg-red-100 text-red-800 border-red-300 dark:bg-red-900 dark:text-red-100 dark:border-red-700';
    }
    if (isAdmin) {
      return 'bg-blue-100 text-blue-800 border-blue-300 dark:bg-blue-900 dark:text-blue-100 dark:border-blue-700';
    }
    return 'bg-gray-100 text-gray-800 border-gray-300 dark:bg-gray-800 dark:text-gray-100 dark:border-gray-600';
  };

  // Fechas para mostrar en el dashboard
  const hoy = new Date();
  const inicioMes = new Date(hoy.getFullYear(), hoy.getMonth(), 1);
  const inicioSemana = new Date(hoy);
  inicioSemana.setDate(hoy.getDate() - hoy.getDay());
  inicioSemana.setHours(0, 0, 0, 0);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <Loader2 className="h-12 w-12 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">{greeting}, {userName}!</h1>
          <p className="text-muted-foreground mt-1">
            Sistema de facturación electrónica con SUNAT - {new Date().toLocaleDateString('es-PE', { 
              weekday: 'long', 
              year: 'numeric', 
              month: 'long', 
              day: 'numeric' 
            })}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Button 
            variant="outline" 
            size="sm" 
            onClick={cargarDatosDashboard}
            disabled={refreshing}
          >
            <RefreshCw className={`h-4 w-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
            Actualizar
          </Button>
          <Badge variant="outline" className={`text-sm py-1 px-3 ${getRoleBadgeStyles()}`}>
            {isSuperAdmin && <Crown className="h-3 w-3 mr-1" />}
            {roleName}
          </Badge>
        </div>
      </div>

      {/* Alertas de Negocio */}
      {stats.alertas.length > 0 && (
        <div className="space-y-2">
          {stats.alertas.map((alerta, idx) => (
            <Card key={idx} className={`border-l-4 ${
              alerta.tipo === 'error' ? 'border-l-red-500 bg-red-50/50' : 
              alerta.tipo === 'warning' ? 'border-l-yellow-500 bg-yellow-50/50' : 
              'border-l-blue-500 bg-blue-50/50'
            }`}>
              <CardContent className="flex items-center justify-between py-3">
                <div className="flex items-center gap-3">
                  {alerta.tipo === 'error' ? (
                    <AlertTriangle className="h-5 w-5 text-red-500" />
                  ) : (
                    <AlertTriangle className="h-5 w-5 text-yellow-500" />
                  )}
                  <span className="font-medium">{alerta.mensaje}</span>
                </div>
                <Button 
                  variant="outline" 
                  size="sm"
                  onClick={() => navigate(alerta.link)}
                >
                  {alerta.accion}
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Estadísticas Principales - FACTURACIÓN */}
      <div className="space-y-4">
        <h2 className="text-lg font-semibold flex items-center gap-2">
          <Receipt className="h-5 w-5" />
          Facturación Electrónica
        </h2>
        <div className="grid gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          <StatsCard
            title="Ventas Totales"
            value={`${APP_CONFIG.CURRENCY.SYMBOL} ${stats.ventasTotales.toLocaleString('es-PE', { minimumFractionDigits: 2 })}`}
            description="Monto facturado"
            icon={DollarSign}
            trend="up"
            trendValue="Acumulado"
            onClick={() => navigate('/facturas')}
          />
          <StatsCard
            title="Comprobantes"
            value={stats.facturasEmitidas.toString()}
            description="Total emitidos"
            icon={FileText}
            onClick={() => navigate('/facturas')}
          />
          <StatsCard
            title="Aceptados SUNAT"
            value={stats.facturasAceptadas.toString()}
            description="Aceptados por SUNAT"
            icon={CheckCircle}
            className="border-green-200"
          />
          <StatsCard
            title="Rechazados"
            value={stats.facturasRechazadas.toString()}
            description="Rechazados por SUNAT"
            icon={XCircle}
            className={stats.facturasRechazadas > 0 ? 'border-red-200' : ''}
          />
          <StatsCard
            title="Pendientes"
            value={stats.facturasPendientes.toString()}
            description="Por enviar a SUNAT"
            icon={Clock}
            className={stats.facturasPendientes > 0 ? 'border-yellow-200' : ''}
          />
          <StatsCard
            title="Tasa Éxito"
            value={`${stats.tasaExitoSunat.toFixed(1)}%`}
            description="Aceptación SUNAT"
            icon={TrendingUp}
            trend={stats.tasaExitoSunat >= 90 ? 'up' : 'neutral'}
          />
        </div>
      </div>

      {/* Estadísticas de Caja y Productos */}
      <div className="grid gap-6 grid-cols-1 lg:grid-cols-2">
        <div className="space-y-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <DollarSign className="h-5 w-5" />
            Caja y Bancos
          </h2>
          <div className="grid gap-4 grid-cols-1 sm:grid-cols-2">
            <StatsCard
              title="Saldo en Caja"
              value={`${APP_CONFIG.CURRENCY.SYMBOL} ${stats.saldoCaja.toLocaleString('es-PE', { minimumFractionDigits: 2 })}`}
              description={stats.cajasAbiertas > 0 ? `${stats.cajasAbiertas} caja(s) abierta(s)` : 'Sin cajas abiertas'}
              icon={DollarSign}
              trend={stats.saldoCaja > 0 ? 'up' : 'neutral'}
              onClick={() => navigate('/caja')}
            />
          <StatsCard
            title="Ventas del Mes"
            value={`${APP_CONFIG.CURRENCY.SYMBOL} ${stats.ventasMes.toLocaleString('es-PE', { minimumFractionDigits: 2 })}`}
            description={`${inicioMes.toLocaleDateString('es-PE', { month: 'short', day: 'numeric' })} - ${hoy.toLocaleDateString('es-PE', { month: 'short', day: 'numeric' })}`}
            icon={TrendingUp}
            trend={stats.ventasMes > 0 ? 'up' : 'neutral'}
          />
          <StatsCard
            title="Compras del Mes"
            value={`${APP_CONFIG.CURRENCY.SYMBOL} ${stats.comprasMes.toLocaleString('es-PE', { minimumFractionDigits: 2 })}`}
            description="Proveedores"
            icon={Activity}
            trend={stats.comprasMes > 0 ? 'up' : 'neutral'}
            onClick={() => navigate('/compras')}
          />
          </div>
        </div>

        <div className="space-y-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Package className="h-5 w-5" />
            Productos
          </h2>
          <div className="grid gap-4 grid-cols-1 sm:grid-cols-3">
            <StatsCard
              title="Activos"
              value={stats.productosActivos.toString()}
              description="En catálogo"
              icon={Package}
              onClick={() => navigate('/productos')}
            />
            <StatsCard
              title="Stock Bajo"
              value={stats.productosBajoStock.toString()}
              description="Requieren atención"
              icon={AlertTriangle}
              className={stats.productosBajoStock > 0 ? 'border-yellow-200' : ''}
            />
            <StatsCard
              title="Sin Stock"
              value={stats.productosSinStock.toString()}
              description="Agotados"
              icon={XCircle}
              className={stats.productosSinStock > 0 ? 'border-red-200' : ''}
            />
          </div>
        </div>
      </div>

      {/* Estadísticas SuperAdmin */}
      {isSuperAdmin && (
        <div className="space-y-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Shield className="h-5 w-5" />
            Gestión del Sistema
          </h2>
          <div className="grid gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
            <StatsCard
              title="Empresas"
              value={stats.empresasActivas.toString()}
              description="Registradas"
              icon={Store}
              onClick={() => navigate('/empresas')}
            />
            <StatsCard
              title="Usuarios"
              value={stats.usuariosActivos.toString()}
              description="En el sistema"
              icon={Users}
              onClick={() => navigate('/usuarios')}
            />
            <StatsCard
              title="Roles"
              value={stats.rolesConfigurados.toString()}
              description="Configurados"
              icon={Shield}
            />
            <StatsCard
              title="Sucursales"
              value={stats.sucursalesConfiguradas.toString()}
              description="Activas"
              icon={Building2}
            />
            <StatsCard
              title="Series"
              value={stats.seriesConfiguradas.toString()}
              description="Comprobantes"
              icon={Receipt}
            />
          </div>
        </div>
      )}

      {/* Comprobantes Recientes y Estado SUNAT */}
      <div className="grid gap-6 grid-cols-1 lg:grid-cols-3">
        {/* Comprobantes Recientes */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Activity className="h-5 w-5" />
              Comprobantes Recientes
            </CardTitle>
            <CardDescription>
              Últimos comprobantes emitidos y su estado SUNAT
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {stats.comprobantesRecientes.length > 0 ? (
                stats.comprobantesRecientes.slice(0, 5).map((comp) => (
                  <div key={comp.id} className="flex items-center justify-between p-3 rounded-lg border hover:bg-muted/50 transition-colors">
                    <div className="flex items-center gap-3">
                      <div className={`p-2 rounded-full ${
                        comp.estado_sunat === 'ACEPTADO' ? 'bg-green-100' :
                        comp.estado_sunat === 'RECHAZADO' ? 'bg-red-100' :
                        'bg-yellow-100'
                      }`}>
                        {comp.estado_sunat === 'ACEPTADO' ? (
                          <CheckCircle className="h-4 w-4 text-green-600" />
                        ) : comp.estado_sunat === 'RECHAZADO' ? (
                          <XCircle className="h-4 w-4 text-red-600" />
                        ) : (
                          <Clock className="h-4 w-4 text-yellow-600" />
                        )}
                      </div>
                      <div>
                        <p className="font-medium">{comp.serie_numero}</p>
                        <p className="text-sm text-muted-foreground">
                          {comp.tipo_comprobante === '01' ? 'Factura' :
                           comp.tipo_comprobante === '03' ? 'Boleta' :
                           comp.tipo_comprobante === '07' ? 'Nota de Crédito' :
                           comp.tipo_comprobante === '08' ? 'Nota de Débito' : 
                           comp.tipo_comprobante}
                        </p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="font-medium">
                        {APP_CONFIG.CURRENCY.SYMBOL} {(comp.total || 0).toLocaleString('es-PE', { minimumFractionDigits: 2 })}
                      </p>
                      <Badge 
                        variant="outline"
                        className={`text-xs ${
                          comp.estado_sunat === 'ACEPTADO' 
                            ? 'bg-green-100 text-green-800 border-green-300 dark:bg-green-900 dark:text-green-100 dark:border-green-700' 
                            : comp.estado_sunat === 'RECHAZADO' 
                            ? 'bg-red-100 text-red-800 border-red-300 dark:bg-red-900 dark:text-red-100 dark:border-red-700' 
                            : 'bg-yellow-100 text-yellow-800 border-yellow-300 dark:bg-yellow-900 dark:text-yellow-100 dark:border-yellow-700'
                        }`}
                      >
                        {comp.estado_sunat}
                      </Badge>
                    </div>
                  </div>
                ))
              ) : (
                <div className="text-center py-8 text-muted-foreground">
                  <Receipt className="h-12 w-12 mx-auto mb-3 opacity-50" />
                  <p>No hay comprobantes recientes</p>
                  {hasPermission('ventas', 'W') && (
                    <Button 
                      variant="outline" 
                      size="sm" 
                      className="mt-3"
                      onClick={() => navigate('/nueva-factura')}
                    >
                      <Zap className="h-4 w-4 mr-2" />
                      Crear Factura
                    </Button>
                  )}
                </div>
              )}
            </div>
            {stats.comprobantesRecientes.length > 0 && (
              <Button 
                variant="ghost" 
                className="w-full mt-4"
                onClick={() => navigate('/facturas')}
              >
                Ver todos los comprobantes
              </Button>
            )}
          </CardContent>
        </Card>

        {/* Estado SUNAT */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Send className="h-5 w-5" />
              Estado SUNAT
            </CardTitle>
            <CardDescription>
              Distribución de comprobantes
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {[
                { estado: 'ACEPTADO', count: stats.facturasAceptadas, color: 'bg-green-500', icon: CheckCircle },
                { estado: 'GENERADO', count: stats.facturasPendientes, color: 'bg-yellow-500', icon: Clock },
                { estado: 'RECHAZADO', count: stats.facturasRechazadas, color: 'bg-red-500', icon: XCircle },
                { estado: 'ANULADO', count: stats.facturasAnuladas, color: 'bg-gray-500', icon: XCircle },
              ].map((item) => {
                const total = stats.facturasEmitidas || 1;
                const porcentaje = (item.count / total) * 100;
                
                return (
                  <div key={item.estado} className="space-y-2">
                    <div className="flex items-center justify-between text-sm">
                      <div className="flex items-center gap-2">
                        <item.icon className="h-4 w-4" />
                        <span>{item.estado}</span>
                      </div>
                      <span className="font-medium">{item.count}</span>
                    </div>
                    <div className="h-2 rounded-full bg-secondary">
                      <div 
                        className={`h-full rounded-full ${item.color}`}
                        style={{ width: `${porcentaje}%` }}
                      />
                    </div>
                    <p className="text-xs text-muted-foreground text-right">
                      {porcentaje.toFixed(1)}%
                    </p>
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Accesos Rápidos */}
      <Card className="mt-6">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Zap className="h-5 w-5" />
            Accesos Rápidos
          </CardTitle>
          <CardDescription>
            Acciones más utilizadas
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 grid-cols-2 sm:grid-cols-2 lg:grid-cols-4">
            {hasPermission('ventas', 'W') && (
              <Button 
                variant="outline" 
                className="h-auto py-4 flex flex-col items-center gap-2"
                onClick={() => navigate('/nueva-factura')}
              >
                <Receipt className="h-6 w-6" />
                <span>Nueva Factura</span>
              </Button>
            )}
            {hasPermission('ventas', 'R') && (
              <Button 
                variant="outline" 
                className="h-auto py-4 flex flex-col items-center gap-2"
                onClick={() => navigate('/facturas')}
              >
                <FileText className="h-6 w-6" />
                <span>Ver Facturas</span>
              </Button>
            )}
            {hasPermission('clientes', 'W') && (
              <Button 
                variant="outline" 
                className="h-auto py-4 flex flex-col items-center gap-2"
                onClick={() => navigate('/stakeholders')}
              >
                <Users className="h-6 w-6" />
                <span>Nuevo Cliente</span>
              </Button>
            )}
            {hasPermission('productos', 'R') && (
              <Button 
                variant="outline" 
                className="h-auto py-4 flex flex-col items-center gap-2"
                onClick={() => navigate('/productos')}
              >
                <Package className="h-6 w-6" />
                <span>Productos</span>
              </Button>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
