import { useState, useEffect } from 'react';
import { Users, Edit, Trash2, Search, RefreshCw, Eye, Save, User, Truck, Phone, Mail, MapPin, UserPlus } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription, SheetFooter } from '@/components/ui/sheet';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { useAuth } from '@/hooks/useAuth';
import { clientesApi, proveedoresApi, type ClienteResponse, type ProveedorResponse } from '@/lib/api';
import { toast } from 'sonner';

// Interfaces locales para el frontend
interface Cliente {
  id: number;
  tipo_documento: string;
  tipo_documento_label: string;
  numero_documento: string;
  razon_social: string;
  nombre_comercial: string | null;
  direccion: string;
  telefono: string | null;
  email: string | null;
  activo: boolean;
  created_at: string;
  tipo: 'cliente';
}

interface Proveedor {
  id: number;
  codigo: string | null;
  ruc: string;
  razon_social: string;
  nombre_comercial: string | null;
  direccion: string;
  telefono: string | null;
  email: string | null;
  contacto_nombre: string | null;
  contacto_cargo: string | null;
  contacto_telefono: string | null;
  contacto_email: string | null;
  banco: string | null;
  cuenta_bancaria: string | null;
  cuenta_interbancaria: string | null;
  moneda_preferida: string;
  dias_credito: number;
  limite_credito: number;
  calificacion: number;
  tipo_proveedor: string | null;
  observaciones: string | null;
  activo: boolean;
  created_at: string;
  tipo: 'proveedor';
}



// Form data interfaces
interface ClienteFormData {
  tipo_documento: string;
  numero_documento: string;
  razon_social: string;
  nombre_comercial: string;
  direccion: string;
  telefono: string;
  email: string;
  activo: boolean;
}

interface ProveedorFormData {
  ruc: string;
  razon_social: string;
  nombre_comercial: string;
  direccion: string;
  telefono: string;
  email: string;
  contacto_nombre: string;
  contacto_cargo: string;
  contacto_telefono: string;
  contacto_email: string;
  banco: string;
  cuenta_bancaria: string;
  cuenta_interbancaria: string;
  moneda_preferida: string;
  dias_credito: number;
  limite_credito: number;
  calificacion: number;
  tipo_proveedor: string;
  observaciones: string;
  activo: boolean;
}

const TIPOS_DOCUMENTO = [
  { value: '1', label: 'DNI' },
  { value: '6', label: 'RUC' },
  { value: '4', label: 'Carnet de Extranjería' },
  { value: '7', label: 'Pasaporte' },
];

const MONEDAS = [
  { value: 'PEN', label: 'Soles (PEN)' },
  { value: 'USD', label: 'Dólares (USD)' },
  { value: 'EUR', label: 'Euros (EUR)' },
];

export function StakeholdersPage() {
  const { hasPermission, token, user, isAuthenticated } = useAuth();
  
  // Estados para listados
  const [clientes, setClientes] = useState<Cliente[]>([]);
  const [proveedores, setProveedores] = useState<Proveedor[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [activeTab, setActiveTab] = useState<'todos' | 'clientes' | 'proveedores'>('todos');
  
  // Estados de paginación
  const [page, setPage] = useState(1);
  const [limit] = useState(20);
  const [totalPages, setTotalPages] = useState(1);
  const [orden, setOrden] = useState<'ASC' | 'DESC'>('DESC');
  const [totalRegistros, setTotalRegistros] = useState(0);
  
  // Estados para modales de CLIENTE
  const [showCreateClienteModal, setShowCreateClienteModal] = useState(false);
  const [showEditClienteModal, setShowEditClienteModal] = useState(false);
  const [showViewClienteModal, setShowViewClienteModal] = useState(false);
  const [selectedCliente, setSelectedCliente] = useState<Cliente | null>(null);
  
  // Estados para modales de PROVEEDOR
  const [showCreateProveedorModal, setShowCreateProveedorModal] = useState(false);
  const [showEditProveedorModal, setShowEditProveedorModal] = useState(false);
  const [showViewProveedorModal, setShowViewProveedorModal] = useState(false);
  const [selectedProveedor, setSelectedProveedor] = useState<Proveedor | null>(null);
  
  // Form data para cliente
  const [clienteFormData, setClienteFormData] = useState<ClienteFormData>({
    tipo_documento: '6',
    numero_documento: '',
    razon_social: '',
    nombre_comercial: '',
    direccion: '',
    telefono: '',
    email: '',
    activo: true,
  });
  
  // Form data para proveedor
  const [proveedorFormData, setProveedorFormData] = useState<ProveedorFormData>({
    ruc: '',
    razon_social: '',
    nombre_comercial: '',
    direccion: '',
    telefono: '',
    email: '',
    contacto_nombre: '',
    contacto_cargo: '',
    contacto_telefono: '',
    contacto_email: '',
    banco: '',
    cuenta_bancaria: '',
    cuenta_interbancaria: '',
    moneda_preferida: 'PEN',
    dias_credito: 30,
    limite_credito: 0,
    calificacion: 3,
    tipo_proveedor: '',
    observaciones: '',
    activo: true,
  });

  // Cargar stakeholders
  useEffect(() => {
    if (isAuthenticated && token && user?.empresa_id) {
      cargarStakeholders();
    }
  }, [token, isAuthenticated, user?.empresa_id, activeTab]);

  const cargarStakeholders = async () => {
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
      const empresaId = user.empresa_id;

      // Cargar clientes
      if (activeTab === 'todos' || activeTab === 'clientes') {
        try {
          const response = await clientesApi.listarClientes(
            token, 
            empresaId,
            page,
            limit,
            searchTerm || undefined,
            orden
          );
          
          const clientesMapeados: Cliente[] = (response || []).map((c: ClienteResponse) => ({
            id: c.id,
            tipo_documento: c.tipo_documento,
            tipo_documento_label: getTipoDocumentoLabel(c.tipo_documento),
            numero_documento: c.numero_documento,
            razon_social: c.razon_social,
            nombre_comercial: c.nombre_comercial,
            direccion: c.direccion,
            telefono: c.telefono,
            email: c.email,
            activo: c.activo,
            created_at: c.created_at,
            tipo: 'cliente' as const
          }));
          setClientes(clientesMapeados);
          // Simulamos totalPages ya que la API retorna array directo
          setTotalPages(Math.ceil(response.length / limit));
          setTotalRegistros(response.length);
        } catch (err) {
          console.error('Error cargando clientes:', err);
        }
      }

      // Cargar proveedores
      if (activeTab === 'todos' || activeTab === 'proveedores') {
        try {
          const response = await proveedoresApi.listarProveedores(
            token, 
            empresaId,
            page,
            limit,
            searchTerm || undefined,
            orden
          );
          
          const proveedoresMapeados: Proveedor[] = (response || []).map((p: ProveedorResponse) => ({
            id: p.id,
            codigo: p.codigo,
            ruc: p.ruc,
            razon_social: p.razon_social,
            nombre_comercial: p.nombre_comercial,
            direccion: p.direccion,
            telefono: p.telefono,
            email: p.email,
            contacto_nombre: p.contacto_nombre,
            contacto_cargo: p.contacto_cargo,
            contacto_telefono: p.contacto_telefono,
            contacto_email: p.contacto_email,
            banco: p.banco,
            cuenta_bancaria: p.cuenta_bancaria,
            cuenta_interbancaria: p.cuenta_interbancaria,
            moneda_preferida: p.moneda_preferida,
            dias_credito: p.dias_credito,
            limite_credito: p.limite_credito,
            calificacion: p.calificacion,
            tipo_proveedor: p.tipo_proveedor,
            observaciones: p.observaciones,
            activo: p.activo,
            created_at: p.created_at,
            tipo: 'proveedor' as const
          }));
          setProveedores(proveedoresMapeados);
          setTotalRegistros(prev => prev + response.length);
        } catch (err) {
          console.error('Error cargando proveedores:', err);
        }
      }
    } catch (err: any) {
      setError(err.message || 'Error al cargar stakeholders');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const getTipoDocumentoLabel = (tipo: string): string => {
    const tipos: Record<string, string> = {
      '1': 'DNI',
      '6': 'RUC',
      '4': 'Carnet de Extranjería',
      '7': 'Pasaporte',
    };
    return tipos[tipo] || tipo;
  };

  const handleBuscar = () => {
    cargarStakeholders();
  };

  // ============ FUNCIONES CLIENTE ============
  const handleCrearCliente = () => {
    setClienteFormData({
      tipo_documento: '6',
      numero_documento: '',
      razon_social: '',
      nombre_comercial: '',
      direccion: '',
      telefono: '',
      email: '',
      activo: true,
    });
    setShowCreateClienteModal(true);
  };

  const handleEditarCliente = (cliente: Cliente) => {
    setSelectedCliente(cliente);
    setClienteFormData({
      tipo_documento: cliente.tipo_documento,
      numero_documento: cliente.numero_documento,
      razon_social: cliente.razon_social,
      nombre_comercial: cliente.nombre_comercial || '',
      direccion: cliente.direccion,
      telefono: cliente.telefono || '',
      email: cliente.email || '',
      activo: cliente.activo,
    });
    setShowEditClienteModal(true);
  };

  const handleVerCliente = (cliente: Cliente) => {
    setSelectedCliente(cliente);
    setShowViewClienteModal(true);
  };

  const handleEliminarCliente = async (clienteId: number) => {
    if (!confirm('¿Estás seguro de eliminar este cliente?')) return;
    if (!token) return;

    try {
      await clientesApi.eliminarCliente(token, clienteId);
      await cargarStakeholders();
    } catch (err: any) {
      setError(err.message || 'No se pudo eliminar el cliente');
    }
  };

  const handleSubmitCreateCliente = async () => {
    if (!token || !user?.empresa_id) return;

    try {
      const data = {
        ...clienteFormData,
        empresa_id: user.empresa_id,
      };
      
      const response = await clientesApi.crearCliente(token, data as any);
      setShowCreateClienteModal(false);
      await cargarStakeholders();
      
      // Notificación de éxito al crear cliente
      toast.success('Cliente registrado exitosamente', {
        description: `${data.razon_social} (${data.numero_documento})`,
        icon: <UserPlus className="h-4 w-4" />,
        action: {
          label: 'Ver clientes',
          onClick: () => setActiveTab('clientes')
        }
      });
    } catch (err: any) {
      setError(err.message || 'Error al crear cliente');
      toast.error('Error al registrar cliente', {
        description: err.message || 'No se pudo completar el registro'
      });
    }
  };

  const handleSubmitEditCliente = async () => {
    if (!token || !selectedCliente) return;

    try {
      await clientesApi.actualizarCliente(token, selectedCliente.id, clienteFormData as any);
      setShowEditClienteModal(false);
      await cargarStakeholders();
    } catch (err: any) {
      setError(err.message || 'Error al actualizar cliente');
    }
  };

  // ============ FUNCIONES PROVEEDOR ============
  const handleCrearProveedor = () => {
    setProveedorFormData({
      ruc: '',
      razon_social: '',
      nombre_comercial: '',
      direccion: '',
      telefono: '',
      email: '',
      contacto_nombre: '',
      contacto_cargo: '',
      contacto_telefono: '',
      contacto_email: '',
      banco: '',
      cuenta_bancaria: '',
      cuenta_interbancaria: '',
      moneda_preferida: 'PEN',
      dias_credito: 30,
      limite_credito: 0,
      calificacion: 3,
      tipo_proveedor: '',
      observaciones: '',
      activo: true,
    });
    setShowCreateProveedorModal(true);
  };

  const handleEditarProveedor = (proveedor: Proveedor) => {
    setSelectedProveedor(proveedor);
    setProveedorFormData({
      ruc: proveedor.ruc,
      razon_social: proveedor.razon_social,
      nombre_comercial: proveedor.nombre_comercial || '',
      direccion: proveedor.direccion,
      telefono: proveedor.telefono || '',
      email: proveedor.email || '',
      contacto_nombre: proveedor.contacto_nombre || '',
      contacto_cargo: proveedor.contacto_cargo || '',
      contacto_telefono: proveedor.contacto_telefono || '',
      contacto_email: proveedor.contacto_email || '',
      banco: proveedor.banco || '',
      cuenta_bancaria: proveedor.cuenta_bancaria || '',
      cuenta_interbancaria: proveedor.cuenta_interbancaria || '',
      moneda_preferida: proveedor.moneda_preferida,
      dias_credito: proveedor.dias_credito,
      limite_credito: proveedor.limite_credito,
      calificacion: proveedor.calificacion,
      tipo_proveedor: proveedor.tipo_proveedor || '',
      observaciones: proveedor.observaciones || '',
      activo: proveedor.activo,
    });
    setShowEditProveedorModal(true);
  };

  const handleVerProveedor = (proveedor: Proveedor) => {
    setSelectedProveedor(proveedor);
    setShowViewProveedorModal(true);
  };

  const handleEliminarProveedor = async (proveedorId: number) => {
    if (!confirm('¿Estás seguro de eliminar este proveedor?')) return;
    if (!token) return;

    try {
      await proveedoresApi.eliminarProveedor(token, proveedorId);
      await cargarStakeholders();
    } catch (err: any) {
      setError(err.message || 'No se pudo eliminar el proveedor');
    }
  };

  const handleActivarProveedor = async (proveedorId: number) => {
    if (!token) return;
    try {
      await proveedoresApi.activarProveedor(token, proveedorId);
      await cargarStakeholders();
    } catch (err: any) {
      setError(err.message || 'No se pudo activar el proveedor');
    }
  };

  const handleDesactivarProveedor = async (proveedorId: number) => {
    if (!confirm('¿Desactivar este proveedor?')) return;
    if (!token) return;
    try {
      await proveedoresApi.desactivarProveedor(token, proveedorId);
      await cargarStakeholders();
    } catch (err: any) {
      setError(err.message || 'No se pudo desactivar el proveedor');
    }
  };

  const handleSubmitCreateProveedor = async () => {
    if (!token || !user?.empresa_id) return;

    try {
      const data = {
        ...proveedorFormData,
        empresa_id: user.empresa_id,
      };
      
      await proveedoresApi.crearProveedor(token, data as any);
      setShowCreateProveedorModal(false);
      await cargarStakeholders();
      
      // Notificación de éxito al crear proveedor
      toast.success('Proveedor registrado exitosamente', {
        description: `${data.razon_social} (RUC: ${data.ruc})`,
        icon: <Truck className="h-4 w-4" />,
        action: {
          label: 'Ver proveedores',
          onClick: () => setActiveTab('proveedores')
        }
      });
    } catch (err: any) {
      setError(err.message || 'Error al crear proveedor');
      toast.error('Error al registrar proveedor', {
        description: err.message || 'No se pudo completar el registro'
      });
    }
  };

  const handleSubmitEditProveedor = async () => {
    if (!token || !selectedProveedor) return;

    try {
      await proveedoresApi.actualizarProveedor(token, selectedProveedor.id, proveedorFormData as any);
      setShowEditProveedorModal(false);
      await cargarStakeholders();
    } catch (err: any) {
      setError(err.message || 'Error al actualizar proveedor');
    }
  };

  // Verificar autenticación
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

  // Verificar permisos
  const tienePermisoClientes = hasPermission('clientes', 'R');
  const tienePermisoProveedores = hasPermission('proveedores', 'R');

  if (!tienePermisoClientes && !tienePermisoProveedores) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Stakeholders</h1>
          <p className="text-muted-foreground">
            Administra tu base de clientes y proveedores
          </p>
        </div>
        <Alert>
          <AlertDescription>
            No tienes permisos para acceder a la gestión de stakeholders.
          </AlertDescription>
        </Alert>
      </div>
    );
  }

  // Estadísticas
  const totalClientes = clientes.length;
  const totalProveedores = proveedores.length;
  const clientesActivos = clientes.filter(c => c.activo).length;
  const proveedoresActivos = proveedores.filter(p => p.activo).length;
  const clientesConRUC = clientes.filter(c => c.tipo_documento === '6').length;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Stakeholders</h1>
          <p className="text-muted-foreground">
            Gestión de clientes y proveedores
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button 
            variant="outline" 
            size="sm" 
            onClick={cargarStakeholders}
            disabled={refreshing}
          >
            <RefreshCw className={`h-4 w-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
            Actualizar
          </Button>
          {tienePermisoClientes && hasPermission('clientes', 'W') && (
            <Button onClick={handleCrearCliente} variant="outline" className="flex items-center gap-2">
              <User className="h-4 w-4" />
              Nuevo Cliente
            </Button>
          )}
          {tienePermisoProveedores && hasPermission('proveedores', 'W') && (
            <Button onClick={handleCrearProveedor} className="flex items-center gap-2">
              <Truck className="h-4 w-4" />
              Nuevo Proveedor
            </Button>
          )}
        </div>
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {/* Estadísticas */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Total Clientes
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalClientes}</div>
            <p className="text-xs text-muted-foreground">
              {clientesActivos} activos
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Total Proveedores
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalProveedores}</div>
            <p className="text-xs text-muted-foreground">
              {proveedoresActivos} activos
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Clientes con RUC
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-blue-600">{clientesConRUC}</div>
            <p className="text-xs text-muted-foreground">
              Empresas
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Total Stakeholders
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalClientes + totalProveedores}</div>
            <p className="text-xs text-muted-foreground">
              En el sistema
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <Tabs value={activeTab} onValueChange={(v) => setActiveTab(v as any)}>
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="todos">Todos</TabsTrigger>
          <TabsTrigger value="clientes" disabled={!tienePermisoClientes}>Clientes</TabsTrigger>
          <TabsTrigger value="proveedores" disabled={!tienePermisoProveedores}>Proveedores</TabsTrigger>
        </TabsList>
      </Tabs>

      {/* Búsqueda */}
      <Card>
        <CardHeader>
          <CardTitle>
            {activeTab === 'clientes' ? 'Lista de Clientes' : 
             activeTab === 'proveedores' ? 'Lista de Proveedores' : 
             'Lista de Stakeholders'}
          </CardTitle>
          <CardDescription>
            {activeTab === 'clientes' ? `${clientes.length} clientes registrados` :
             activeTab === 'proveedores' ? `${proveedores.length} proveedores registrados` :
             `${clientes.length + proveedores.length} stakeholders registrados`}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Controles de búsqueda, orden y paginación */}
          <div className="flex flex-col sm:flex-row gap-4 items-center justify-between">
            <div className="flex flex-1 gap-4">
              <div className="flex-1 relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Buscar por documento, razón social, email..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  onKeyPress={(e) => e.key === 'Enter' && (() => { setPage(1); cargarStakeholders(); })()}
                  className="pl-10"
                />
              </div>
              <Button 
                variant="outline" 
                onClick={() => { setPage(1); cargarStakeholders(); }}
                disabled={refreshing}
              >
                <Search className="h-4 w-4 mr-2" />
                Buscar
              </Button>
            </div>
            
            <div className="flex gap-2 items-center">
              {/* Selector de orden */}
              <Select value={orden} onValueChange={(v: 'ASC' | 'DESC') => { setOrden(v); setPage(1); cargarStakeholders(); }}>
                <SelectTrigger className="w-[140px]">
                  <SelectValue placeholder="Ordenar por" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="DESC">Más recientes</SelectItem>
                  <SelectItem value="ASC">Más antiguos</SelectItem>
                </SelectContent>
              </Select>
              
              {/* Indicador de página */}
              <span className="text-sm text-muted-foreground">
                Página {page}
              </span>
            </div>
          </div>

          {/* Controles de paginación */}
          <div className="flex items-center justify-between border-t pt-4">
            <div className="text-sm text-muted-foreground">
              {activeTab === 'clientes' && `${clientes.length} clientes`}
              {activeTab === 'proveedores' && `${proveedores.length} proveedores`}
              {activeTab === 'todos' && `${clientes.length + proveedores.length} registros`}
              {orden === 'DESC' && ' - Más recientes primero'}
              {orden === 'ASC' && ' - Más antiguos primero'}
            </div>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage(p => Math.max(1, p - 1))}
                disabled={page <= 1 || refreshing}
              >
                Anterior
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage(p => p + 1)}
                disabled={clientes.length < limit && proveedores.length < limit}
              >
                Siguiente
              </Button>
            </div>
          </div>

          {/* Tabla de Clientes */}
          {(activeTab === 'todos' || activeTab === 'clientes') && clientes.length > 0 && (
            <div className="overflow-x-auto">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                <User className="h-5 w-5 text-blue-500" />
                Clientes
              </h3>
              <table className="w-full">
                <thead>
                  <tr className="border-b">
                    <th className="text-left py-3 px-4 font-medium">Documento</th>
                    <th className="text-left py-3 px-4 font-medium">Razón Social</th>
                    <th className="text-left py-3 px-4 font-medium">Contacto</th>
                    <th className="text-left py-3 px-4 font-medium">Estado</th>
                    <th className="text-left py-3 px-4 font-medium">Creado</th>
                    <th className="text-left py-3 px-4 font-medium">Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {clientes.map((cliente) => (
                    <tr key={`cliente-${cliente.id}`} className="border-b hover:bg-muted/50">
                      <td className="py-3 px-4">
                        <div className="font-mono">{cliente.numero_documento}</div>
                        <Badge variant="outline" className="text-xs">
                          {cliente.tipo_documento_label}
                        </Badge>
                      </td>
                      <td className="py-3 px-4">
                        <div className="font-medium">{cliente.razon_social}</div>
                        {cliente.nombre_comercial && (
                          <div className="text-sm text-muted-foreground">{cliente.nombre_comercial}</div>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <div className="space-y-1">
                          {cliente.email && (
                            <div className="flex items-center gap-2 text-sm">
                              <Mail className="h-3 w-3" />
                              {cliente.email}
                            </div>
                          )}
                          {cliente.telefono && (
                            <div className="flex items-center gap-2 text-sm">
                              <Phone className="h-3 w-3" />
                              {cliente.telefono}
                            </div>
                          )}
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <div className="text-sm text-muted-foreground">
                          {cliente.created_at ? new Date(cliente.created_at).toLocaleDateString('es-PE', {
                            day: '2-digit',
                            month: '2-digit',
                            year: 'numeric',
                            hour: '2-digit',
                            minute: '2-digit'
                          }) : '-'}
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <div className="flex gap-2">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleVerCliente(cliente)}
                          >
                            <Eye className="h-3 w-3" />
                          </Button>
                          {hasPermission('clientes', 'W') && (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleEditarCliente(cliente)}
                            >
                              <Edit className="h-3 w-3" />
                            </Button>
                          )}
                          {hasPermission('clientes', 'D') && (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleEliminarCliente(cliente.id)}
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
          )}

          {/* Tabla de Proveedores */}
          {(activeTab === 'todos' || activeTab === 'proveedores') && proveedores.length > 0 && (
            <div className="overflow-x-auto">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                <Truck className="h-5 w-5 text-green-500" />
                Proveedores
              </h3>
              <table className="w-full">
                <thead>
                  <tr className="border-b">
                    <th className="text-left py-3 px-4 font-medium">Estado</th>
                    <th className="text-left py-3 px-4 font-medium">RUC</th>
                    <th className="text-left py-3 px-4 font-medium">Razón Social</th>
                    <th className="text-left py-3 px-4 font-medium">Contacto</th>
                    <th className="text-left py-3 px-4 font-medium">Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {proveedores.map((proveedor) => (
                    <tr key={`proveedor-${proveedor.id}`} className="border-b hover:bg-muted/50">
                      <td className="py-3 px-4">
                        <Badge variant={proveedor.activo ? "default" : "secondary"}>
                          {proveedor.activo ? 'Activo' : 'Inactivo'}
                        </Badge>
                      </td>
                      <td className="py-3 px-4 font-mono">{proveedor.ruc}</td>
                      <td className="py-3 px-4">
                        <div className="font-medium">{proveedor.razon_social}</div>
                        {proveedor.nombre_comercial && (
                          <div className="text-sm text-muted-foreground">{proveedor.nombre_comercial}</div>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <div className="space-y-1">
                          {proveedor.email && (
                            <div className="flex items-center gap-2 text-sm">
                              <Mail className="h-3 w-3" />
                              {proveedor.email}
                            </div>
                          )}
                          {proveedor.telefono && (
                            <div className="flex items-center gap-2 text-sm">
                              <Phone className="h-3 w-3" />
                              {proveedor.telefono}
                            </div>
                          )}
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <div className="flex gap-2">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleVerProveedor(proveedor)}
                            title="Ver"
                          >
                            <Eye className="h-3 w-3" />
                          </Button>
                          {hasPermission('proveedores', 'W') && (
                            <>
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => handleEditarProveedor(proveedor)}
                                title="Editar"
                              >
                                <Edit className="h-3 w-3" />
                              </Button>
                              {proveedor.activo ? (
                                <Button
                                  variant="outline"
                                  size="sm"
                                  onClick={() => handleDesactivarProveedor(proveedor.id)}
                                  title="Desactivar"
                                  className="text-orange-600"
                                >
                                  <Trash2 className="h-3 w-3" />
                                </Button>
                              ) : (
                                <Button
                                  variant="outline"
                                  size="sm"
                                  onClick={() => handleActivarProveedor(proveedor.id)}
                                  title="Activar"
                                  className="text-green-600"
                                >
                                  <Save className="h-3 w-3" />
                                </Button>
                              )}
                            </>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Estado vacío */}
          {loading ? (
            <div className="text-center py-12">
              <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent mx-auto" />
              <p className="mt-2 text-muted-foreground">Cargando...</p>
            </div>
          ) : (
            (activeTab === 'clientes' && clientes.length === 0) ||
            (activeTab === 'proveedores' && proveedores.length === 0) ||
            (activeTab === 'todos' && clientes.length === 0 && proveedores.length === 0)
          ) ? (
            <div className="text-center py-12 border rounded-lg">
              <Users className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
              <h3 className="text-lg font-semibold mb-2">No hay registros</h3>
              <p className="text-muted-foreground mb-4">
                Comienza creando tu primer {activeTab === 'clientes' ? 'cliente' : activeTab === 'proveedores' ? 'proveedor' : 'registro'}
              </p>
            </div>
          ) : null}
        </CardContent>
      </Card>

      {/* ============ MODALES CLIENTE ============ */}
      
      {/* Crear Cliente */}
      <Sheet open={showCreateClienteModal} onOpenChange={setShowCreateClienteModal}>
        <SheetContent side="right" className="w-full sm:max-w-lg overflow-y-auto">
          <SheetHeader>
            <SheetTitle>Crear Nuevo Cliente</SheetTitle>
            <SheetDescription>
              Ingresa los datos del nuevo cliente
            </SheetDescription>
          </SheetHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="tipo_documento">Tipo de Documento *</Label>
              <Select
                value={clienteFormData.tipo_documento}
                onValueChange={(value) => setClienteFormData({ ...clienteFormData, tipo_documento: value })}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar tipo" />
                </SelectTrigger>
                <SelectContent>
                  {TIPOS_DOCUMENTO.map((tipo) => (
                    <SelectItem key={tipo.value} value={tipo.value}>
                      {tipo.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label htmlFor="numero_documento">Número de Documento *</Label>
              <Input
                id="numero_documento"
                value={clienteFormData.numero_documento}
                onChange={(e) => setClienteFormData({ ...clienteFormData, numero_documento: e.target.value })}
                placeholder={clienteFormData.tipo_documento === '6' ? '20123456789' : '12345678'}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="razon_social">Razón Social / Nombre *</Label>
              <Input
                id="razon_social"
                value={clienteFormData.razon_social}
                onChange={(e) => setClienteFormData({ ...clienteFormData, razon_social: e.target.value })}
                placeholder="Nombre o razón social"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="nombre_comercial">Nombre Comercial</Label>
              <Input
                id="nombre_comercial"
                value={clienteFormData.nombre_comercial}
                onChange={(e) => setClienteFormData({ ...clienteFormData, nombre_comercial: e.target.value })}
                placeholder="Nombre comercial (opcional)"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="direccion">Dirección *</Label>
              <Input
                id="direccion"
                value={clienteFormData.direccion}
                onChange={(e) => setClienteFormData({ ...clienteFormData, direccion: e.target.value })}
                placeholder="Dirección fiscal"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="telefono">Teléfono</Label>
              <Input
                id="telefono"
                value={clienteFormData.telefono}
                onChange={(e) => setClienteFormData({ ...clienteFormData, telefono: e.target.value })}
                placeholder="999888777"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                value={clienteFormData.email}
                onChange={(e) => setClienteFormData({ ...clienteFormData, email: e.target.value })}
                placeholder="cliente@ejemplo.com"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="activo">Estado</Label>
              <Select
                value={clienteFormData.activo ? 'activo' : 'inactivo'}
                onValueChange={(value) => setClienteFormData({ ...clienteFormData, activo: value === 'activo' })}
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
            <Button variant="outline" onClick={() => setShowCreateClienteModal(false)}>
              Cancelar
            </Button>
            <Button onClick={handleSubmitCreateCliente}>
              <Save className="h-4 w-4 mr-2" />
              Crear Cliente
            </Button>
          </SheetFooter>
        </SheetContent>
      </Sheet>

      {/* Editar Cliente */}
      <Sheet open={showEditClienteModal} onOpenChange={setShowEditClienteModal}>
        <SheetContent side="right" className="w-full sm:max-w-lg overflow-y-auto">
          <SheetHeader>
            <SheetTitle>Editar Cliente</SheetTitle>
            <SheetDescription>
              Modifica los datos del cliente
            </SheetDescription>
          </SheetHeader>
          <div className="space-y-4 py-4">
            {/* Mismos campos que crear pero con datos precargados */}
            <div className="space-y-2">
              <Label>Tipo de Documento</Label>
              <div className="p-2 border rounded bg-muted">
                <Badge variant="outline">{getTipoDocumentoLabel(clienteFormData.tipo_documento)}</Badge>
                <p className="text-xs text-muted-foreground mt-1">
                  El tipo de documento no se puede cambiar
                </p>
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="edit-numero_documento">Número de Documento *</Label>
              <Input
                id="edit-numero_documento"
                value={clienteFormData.numero_documento}
                onChange={(e) => setClienteFormData({ ...clienteFormData, numero_documento: e.target.value })}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="edit-razon_social">Razón Social / Nombre *</Label>
              <Input
                id="edit-razon_social"
                value={clienteFormData.razon_social}
                onChange={(e) => setClienteFormData({ ...clienteFormData, razon_social: e.target.value })}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="edit-nombre_comercial">Nombre Comercial</Label>
              <Input
                id="edit-nombre_comercial"
                value={clienteFormData.nombre_comercial}
                onChange={(e) => setClienteFormData({ ...clienteFormData, nombre_comercial: e.target.value })}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="edit-direccion">Dirección *</Label>
              <Input
                id="edit-direccion"
                value={clienteFormData.direccion}
                onChange={(e) => setClienteFormData({ ...clienteFormData, direccion: e.target.value })}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="edit-telefono">Teléfono</Label>
              <Input
                id="edit-telefono"
                value={clienteFormData.telefono}
                onChange={(e) => setClienteFormData({ ...clienteFormData, telefono: e.target.value })}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="edit-email">Email</Label>
              <Input
                id="edit-email"
                type="email"
                value={clienteFormData.email}
                onChange={(e) => setClienteFormData({ ...clienteFormData, email: e.target.value })}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="edit-activo">Estado</Label>
              <Select
                value={clienteFormData.activo ? 'activo' : 'inactivo'}
                onValueChange={(value) => setClienteFormData({ ...clienteFormData, activo: value === 'activo' })}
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
            <Button variant="outline" onClick={() => setShowEditClienteModal(false)}>
              Cancelar
            </Button>
            <Button onClick={handleSubmitEditCliente}>
              <Save className="h-4 w-4 mr-2" />
              Guardar Cambios
            </Button>
          </SheetFooter>
        </SheetContent>
      </Sheet>

      {/* Ver Cliente */}
      <Sheet open={showViewClienteModal} onOpenChange={setShowViewClienteModal}>
        <SheetContent side="right" className="w-full sm:max-w-lg">
          <SheetHeader>
            <SheetTitle>Detalles del Cliente</SheetTitle>
            <SheetDescription>
              Información completa del cliente
            </SheetDescription>
          </SheetHeader>
          {selectedCliente && (
            <div className="space-y-6 py-4">
              <div className="space-y-4">
                <div>
                  <Label className="text-muted-foreground">Tipo de Documento</Label>
                  <p className="font-medium">{selectedCliente.tipo_documento_label}</p>
                </div>

                <div>
                  <Label className="text-muted-foreground">Número de Documento</Label>
                  <p className="font-mono font-medium">{selectedCliente.numero_documento}</p>
                </div>

                <div>
                  <Label className="text-muted-foreground">Razón Social / Nombre</Label>
                  <p className="font-medium">{selectedCliente.razon_social}</p>
                </div>

                {selectedCliente.nombre_comercial && (
                  <div>
                    <Label className="text-muted-foreground">Nombre Comercial</Label>
                    <p>{selectedCliente.nombre_comercial}</p>
                  </div>
                )}

                <div>
                  <Label className="text-muted-foreground">Dirección</Label>
                  <p className="flex items-center gap-2">
                    <MapPin className="h-4 w-4" />
                    {selectedCliente.direccion}
                  </p>
                </div>

                {selectedCliente.telefono && (
                  <div>
                    <Label className="text-muted-foreground">Teléfono</Label>
                    <p className="flex items-center gap-2">
                      <Phone className="h-4 w-4" />
                      {selectedCliente.telefono}
                    </p>
                  </div>
                )}

                {selectedCliente.email && (
                  <div>
                    <Label className="text-muted-foreground">Email</Label>
                    <p className="flex items-center gap-2">
                      <Mail className="h-4 w-4" />
                      {selectedCliente.email}
                    </p>
                  </div>
                )}

                <div>
                  <Label className="text-muted-foreground">Estado</Label>
                  <div className="mt-1">
                    <Badge variant={selectedCliente.activo ? "default" : "secondary"}>
                      {selectedCliente.activo ? 'Activo' : 'Inactivo'}
                    </Badge>
                  </div>
                </div>
              </div>
            </div>
          )}
          <SheetFooter>
            <Button variant="outline" onClick={() => setShowViewClienteModal(false)}>
              Cerrar
            </Button>
            {selectedCliente && hasPermission('clientes', 'W') && (
              <Button onClick={() => {
                setShowViewClienteModal(false);
                handleEditarCliente(selectedCliente);
              }}>
                <Edit className="h-4 w-4 mr-2" />
                Editar
              </Button>
            )}
          </SheetFooter>
        </SheetContent>
      </Sheet>

      {/* ============ MODALES PROVEEDOR ============ */}
      
      {/* Crear Proveedor */}
      <Sheet open={showCreateProveedorModal} onOpenChange={setShowCreateProveedorModal}>
        <SheetContent side="right" className="w-full sm:max-w-lg overflow-y-auto">
          <SheetHeader>
            <SheetTitle>Crear Nuevo Proveedor</SheetTitle>
            <SheetDescription>
              Ingresa los datos del nuevo proveedor
            </SheetDescription>
          </SheetHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="ruc">RUC *</Label>
              <Input
                id="ruc"
                value={proveedorFormData.ruc}
                onChange={(e) => setProveedorFormData({ ...proveedorFormData, ruc: e.target.value })}
                placeholder="20123456789"
                maxLength={11}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="prov-razon_social">Razón Social *</Label>
              <Input
                id="prov-razon_social"
                value={proveedorFormData.razon_social}
                onChange={(e) => setProveedorFormData({ ...proveedorFormData, razon_social: e.target.value })}
                placeholder="Razón social del proveedor"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="prov-nombre_comercial">Nombre Comercial</Label>
              <Input
                id="prov-nombre_comercial"
                value={proveedorFormData.nombre_comercial}
                onChange={(e) => setProveedorFormData({ ...proveedorFormData, nombre_comercial: e.target.value })}
                placeholder="Nombre comercial (opcional)"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="prov-direccion">Dirección *</Label>
              <Input
                id="prov-direccion"
                value={proveedorFormData.direccion}
                onChange={(e) => setProveedorFormData({ ...proveedorFormData, direccion: e.target.value })}
                placeholder="Dirección fiscal"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="prov-telefono">Teléfono</Label>
                <Input
                  id="prov-telefono"
                  value={proveedorFormData.telefono}
                  onChange={(e) => setProveedorFormData({ ...proveedorFormData, telefono: e.target.value })}
                  placeholder="999888777"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="prov-email">Email</Label>
                <Input
                  id="prov-email"
                  type="email"
                  value={proveedorFormData.email}
                  onChange={(e) => setProveedorFormData({ ...proveedorFormData, email: e.target.value })}
                  placeholder="proveedor@ejemplo.com"
                />
              </div>
            </div>

            <div className="border-t pt-4">
              <h4 className="text-sm font-medium mb-3">Información de Contacto</h4>
              
              <div className="space-y-2">
                <Label htmlFor="contacto_nombre">Nombre del Contacto</Label>
                <Input
                  id="contacto_nombre"
                  value={proveedorFormData.contacto_nombre}
                  onChange={(e) => setProveedorFormData({ ...proveedorFormData, contacto_nombre: e.target.value })}
                  placeholder="Nombre del contacto principal"
                />
              </div>

              <div className="space-y-2 mt-2">
                <Label htmlFor="contacto_cargo">Cargo</Label>
                <Input
                  id="contacto_cargo"
                  value={proveedorFormData.contacto_cargo}
                  onChange={(e) => setProveedorFormData({ ...proveedorFormData, contacto_cargo: e.target.value })}
                  placeholder="Cargo del contacto"
                />
              </div>

              <div className="grid grid-cols-2 gap-4 mt-2">
                <div className="space-y-2">
                  <Label htmlFor="contacto_telefono">Teléfono Contacto</Label>
                  <Input
                    id="contacto_telefono"
                    value={proveedorFormData.contacto_telefono}
                    onChange={(e) => setProveedorFormData({ ...proveedorFormData, contacto_telefono: e.target.value })}
                    placeholder="999888777"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="contacto_email">Email Contacto</Label>
                  <Input
                    id="contacto_email"
                    type="email"
                    value={proveedorFormData.contacto_email}
                    onChange={(e) => setProveedorFormData({ ...proveedorFormData, contacto_email: e.target.value })}
                    placeholder="contacto@ejemplo.com"
                  />
                </div>
              </div>
            </div>

            <div className="border-t pt-4">
              <h4 className="text-sm font-medium mb-3">Información Bancaria</h4>
              
              <div className="space-y-2">
                <Label htmlFor="banco">Banco</Label>
                <Input
                  id="banco"
                  value={proveedorFormData.banco}
                  onChange={(e) => setProveedorFormData({ ...proveedorFormData, banco: e.target.value })}
                  placeholder="Nombre del banco"
                />
              </div>

              <div className="space-y-2 mt-2">
                <Label htmlFor="cuenta_bancaria">Cuenta Bancaria</Label>
                <Input
                  id="cuenta_bancaria"
                  value={proveedorFormData.cuenta_bancaria}
                  onChange={(e) => setProveedorFormData({ ...proveedorFormData, cuenta_bancaria: e.target.value })}
                  placeholder="Número de cuenta"
                />
              </div>

              <div className="space-y-2 mt-2">
                <Label htmlFor="cuenta_interbancaria">CCI (Cuenta Interbancaria)</Label>
                <Input
                  id="cuenta_interbancaria"
                  value={proveedorFormData.cuenta_interbancaria}
                  onChange={(e) => setProveedorFormData({ ...proveedorFormData, cuenta_interbancaria: e.target.value })}
                  placeholder="Número CCI"
                />
              </div>

              <div className="space-y-2 mt-2">
                <Label htmlFor="moneda_preferida">Moneda</Label>
                <Select
                  value={proveedorFormData.moneda_preferida}
                  onValueChange={(value) => setProveedorFormData({ ...proveedorFormData, moneda_preferida: value })}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Seleccionar moneda" />
                  </SelectTrigger>
                  <SelectContent>
                    {MONEDAS.map((moneda) => (
                      <SelectItem key={moneda.value} value={moneda.value}>
                        {moneda.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="border-t pt-4">
              <h4 className="text-sm font-medium mb-3">Condiciones Comerciales</h4>
              
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="dias_credito">Días de Crédito</Label>
                  <Input
                    id="dias_credito"
                    type="number"
                    value={proveedorFormData.dias_credito}
                    onChange={(e) => setProveedorFormData({ ...proveedorFormData, dias_credito: parseInt(e.target.value) || 0 })}
                    placeholder="30"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="limite_credito">Límite de Crédito</Label>
                  <Input
                    id="limite_credito"
                    type="number"
                    step="0.01"
                    value={proveedorFormData.limite_credito}
                    onChange={(e) => setProveedorFormData({ ...proveedorFormData, limite_credito: parseFloat(e.target.value) || 0 })}
                    placeholder="0.00"
                  />
                </div>
              </div>

              <div className="space-y-2 mt-2">
                <Label htmlFor="calificacion">Calificación (1-5)</Label>
                <Select
                  value={proveedorFormData.calificacion.toString()}
                  onValueChange={(value) => setProveedorFormData({ ...proveedorFormData, calificacion: parseInt(value) })}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Seleccionar calificación" />
                  </SelectTrigger>
                  <SelectContent>
                    {[1, 2, 3, 4, 5].map((num) => (
                      <SelectItem key={num} value={num.toString()}>
                        {num} {num === 1 ? 'estrella' : 'estrellas'}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="observaciones">Observaciones</Label>
              <Input
                id="observaciones"
                value={proveedorFormData.observaciones}
                onChange={(e) => setProveedorFormData({ ...proveedorFormData, observaciones: e.target.value })}
                placeholder="Observaciones adicionales"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="prov-activo">Estado</Label>
              <Select
                value={proveedorFormData.activo ? 'activo' : 'inactivo'}
                onValueChange={(value) => setProveedorFormData({ ...proveedorFormData, activo: value === 'activo' })}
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
            <Button variant="outline" onClick={() => setShowCreateProveedorModal(false)}>
              Cancelar
            </Button>
            <Button onClick={handleSubmitCreateProveedor}>
              <Save className="h-4 w-4 mr-2" />
              Crear Proveedor
            </Button>
          </SheetFooter>
        </SheetContent>
      </Sheet>

      {/* Editar Proveedor */}
      <Sheet open={showEditProveedorModal} onOpenChange={setShowEditProveedorModal}>
        <SheetContent side="right" className="w-full sm:max-w-lg overflow-y-auto">
          <SheetHeader>
            <SheetTitle>Editar Proveedor</SheetTitle>
            <SheetDescription>
              Modifica los datos del proveedor
            </SheetDescription>
          </SheetHeader>
          <div className="space-y-4 py-4">
            {/* Mismos campos que crear */}
            <div className="space-y-2">
              <Label>RUC</Label>
              <div className="p-2 border rounded bg-muted">
                <span className="font-mono">{proveedorFormData.ruc}</span>
                <p className="text-xs text-muted-foreground mt-1">
                  El RUC no se puede cambiar
                </p>
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="edit-prov-razon_social">Razón Social *</Label>
              <Input
                id="edit-prov-razon_social"
                value={proveedorFormData.razon_social}
                onChange={(e) => setProveedorFormData({ ...proveedorFormData, razon_social: e.target.value })}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="edit-prov-nombre_comercial">Nombre Comercial</Label>
              <Input
                id="edit-prov-nombre_comercial"
                value={proveedorFormData.nombre_comercial}
                onChange={(e) => setProveedorFormData({ ...proveedorFormData, nombre_comercial: e.target.value })}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="edit-prov-direccion">Dirección *</Label>
              <Input
                id="edit-prov-direccion"
                value={proveedorFormData.direccion}
                onChange={(e) => setProveedorFormData({ ...proveedorFormData, direccion: e.target.value })}
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="edit-prov-telefono">Teléfono</Label>
                <Input
                  id="edit-prov-telefono"
                  value={proveedorFormData.telefono}
                  onChange={(e) => setProveedorFormData({ ...proveedorFormData, telefono: e.target.value })}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="edit-prov-email">Email</Label>
                <Input
                  id="edit-prov-email"
                  type="email"
                  value={proveedorFormData.email}
                  onChange={(e) => setProveedorFormData({ ...proveedorFormData, email: e.target.value })}
                />
              </div>
            </div>

            <div className="border-t pt-4">
              <h4 className="text-sm font-medium mb-3">Información de Contacto</h4>
              
              <div className="space-y-2">
                <Label htmlFor="edit-contacto_nombre">Nombre del Contacto</Label>
                <Input
                  id="edit-contacto_nombre"
                  value={proveedorFormData.contacto_nombre}
                  onChange={(e) => setProveedorFormData({ ...proveedorFormData, contacto_nombre: e.target.value })}
                />
              </div>

              <div className="space-y-2 mt-2">
                <Label htmlFor="edit-contacto_cargo">Cargo</Label>
                <Input
                  id="edit-contacto_cargo"
                  value={proveedorFormData.contacto_cargo}
                  onChange={(e) => setProveedorFormData({ ...proveedorFormData, contacto_cargo: e.target.value })}
                />
              </div>

              <div className="grid grid-cols-2 gap-4 mt-2">
                <div className="space-y-2">
                  <Label htmlFor="edit-contacto_telefono">Teléfono Contacto</Label>
                  <Input
                    id="edit-contacto_telefono"
                    value={proveedorFormData.contacto_telefono}
                    onChange={(e) => setProveedorFormData({ ...proveedorFormData, contacto_telefono: e.target.value })}
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="edit-contacto_email">Email Contacto</Label>
                  <Input
                    id="edit-contacto_email"
                    type="email"
                    value={proveedorFormData.contacto_email}
                    onChange={(e) => setProveedorFormData({ ...proveedorFormData, contacto_email: e.target.value })}
                  />
                </div>
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="edit-prov-activo">Estado</Label>
              <Select
                value={proveedorFormData.activo ? 'activo' : 'inactivo'}
                onValueChange={(value) => setProveedorFormData({ ...proveedorFormData, activo: value === 'activo' })}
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
            <Button variant="outline" onClick={() => setShowEditProveedorModal(false)}>
              Cancelar
            </Button>
            <Button onClick={handleSubmitEditProveedor}>
              <Save className="h-4 w-4 mr-2" />
              Guardar Cambios
            </Button>
          </SheetFooter>
        </SheetContent>
      </Sheet>

      {/* Ver Proveedor */}
      <Sheet open={showViewProveedorModal} onOpenChange={setShowViewProveedorModal}>
        <SheetContent side="right" className="w-full sm:max-w-lg">
          <SheetHeader>
            <SheetTitle>Detalles del Proveedor</SheetTitle>
            <SheetDescription>
              Información completa del proveedor
            </SheetDescription>
          </SheetHeader>
          {selectedProveedor && (
            <div className="space-y-6 py-4">
              <div className="space-y-4">
                <div>
                  <Label className="text-muted-foreground">RUC</Label>
                  <p className="font-mono font-medium">{selectedProveedor.ruc}</p>
                </div>

                <div>
                  <Label className="text-muted-foreground">Razón Social</Label>
                  <p className="font-medium">{selectedProveedor.razon_social}</p>
                </div>

                {selectedProveedor.nombre_comercial && (
                  <div>
                    <Label className="text-muted-foreground">Nombre Comercial</Label>
                    <p>{selectedProveedor.nombre_comercial}</p>
                  </div>
                )}

                <div>
                  <Label className="text-muted-foreground">Dirección</Label>
                  <p className="flex items-center gap-2">
                    <MapPin className="h-4 w-4" />
                    {selectedProveedor.direccion}
                  </p>
                </div>

                {selectedProveedor.telefono && (
                  <div>
                    <Label className="text-muted-foreground">Teléfono</Label>
                    <p className="flex items-center gap-2">
                      <Phone className="h-4 w-4" />
                      {selectedProveedor.telefono}
                    </p>
                  </div>
                )}

                {selectedProveedor.email && (
                  <div>
                    <Label className="text-muted-foreground">Email</Label>
                    <p className="flex items-center gap-2">
                      <Mail className="h-4 w-4" />
                      {selectedProveedor.email}
                    </p>
                  </div>
                )}

                {selectedProveedor.contacto_nombre && (
                  <div>
                    <Label className="text-muted-foreground">Contacto</Label>
                    <p>{selectedProveedor.contacto_nombre} {selectedProveedor.contacto_cargo && `(${selectedProveedor.contacto_cargo})`}</p>
                  </div>
                )}

                <div>
                  <Label className="text-muted-foreground">Calificación</Label>
                  <div className="flex items-center gap-1 mt-1">
                    {[...Array(5)].map((_, i) => (
                      <span 
                        key={i} 
                        className={`text-lg ${i < selectedProveedor.calificacion ? 'text-yellow-500' : 'text-gray-300'}`}
                      >
                        ★
                      </span>
                    ))}
                  </div>
                </div>

                <div>
                  <Label className="text-muted-foreground">Estado</Label>
                  <div className="mt-1">
                    <Badge variant={selectedProveedor.activo ? "default" : "secondary"}>
                      {selectedProveedor.activo ? 'Activo' : 'Inactivo'}
                    </Badge>
                  </div>
                </div>
              </div>
            </div>
          )}
          <SheetFooter>
            <Button variant="outline" onClick={() => setShowViewProveedorModal(false)}>
              Cerrar
            </Button>
            {selectedProveedor && hasPermission('proveedores', 'W') && (
              <Button onClick={() => {
                setShowViewProveedorModal(false);
                handleEditarProveedor(selectedProveedor);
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
