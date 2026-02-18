import { useState, useEffect } from 'react';
import { Shield, UserPlus, Edit, Trash2, Lock, Search, Check, X, Users, Key, Save } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription, SheetFooter } from '@/components/ui/sheet';
import { useAuth } from '@/hooks/useAuth';
import { rolesApi, type RolResponse, type CreateRolRequest, type PermisosUsuario } from '@/lib/api';

export function RolesPage() {
  const { token, user, isSuperAdmin } = useAuth();
  useEffect(() => {
    console.log('🔍 RolesPage - user:', user);
    console.log('🔍 RolesPage - isSuperAdmin:', isSuperAdmin);
    console.log('🔍 RolesPage - token exists:', !!token);
  }, [user, isSuperAdmin, token]);
  const [roles, setRoles] = useState<RolResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterActivo, setFilterActivo] = useState<boolean | null>(null);

  // Estados para modales
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showPermisosModal, setShowPermisosModal] = useState(false);
  const [selectedRol, setSelectedRol] = useState<RolResponse | null>(null);
  
  // Estado para formularios
  const [formData, setFormData] = useState<CreateRolRequest>({
    codigo: '',
    nombre: '',
    descripcion: '',
    permisos: {
      ventas: '',
      clientes: '',
      productos: '',
      configuracion: '',
      usuarios: '',
      roles: '',
      reportes: '',
      all: '',
    },
    nivel_acceso: 3,
    activo: true,
  });

  // Estado para permisos en modal
  const [permisosData, setPermisosData] = useState<PermisosUsuario>({
    ventas: '',
    clientes: '',
    productos: '',
    configuracion: '',
    usuarios: '',
    roles: '',
    reportes: '',
    all: '',
  });

  // Cargar roles
  useEffect(() => {
    if (token && isSuperAdmin) {
      cargarRoles();
    }
  }, [token]);

  const cargarRoles = async () => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await rolesApi.listarRoles(token!);
      setRoles(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al cargar roles');
    } finally {
      setLoading(false);
    }
  };

  const handleCrearRol = () => {
    setFormData({
      codigo: '',
      nombre: '',
      descripcion: '',
      permisos: {
        ventas: '',
        clientes: '',
        productos: '',
        configuracion: '',
        usuarios: '',
        roles: '',
        reportes: '',
        all: '',
      },
      nivel_acceso: 3,
      activo: true,
    });
    setShowCreateModal(true);
  };

  const handleEditarRol = (rol: RolResponse) => {
    setSelectedRol(rol);
    setFormData({
      codigo: rol.codigo,
      nombre: rol.nombre,
      descripcion: rol.descripcion || '',
      permisos: rol.permisos,
      nivel_acceso: rol.nivel_acceso,
      activo: rol.activo,
    });
    setShowEditModal(true);
  };

  const handleGestionarPermisos = (rol: RolResponse) => {
    setSelectedRol(rol);
    setPermisosData(rol.permisos);
    setShowPermisosModal(true);
  };

  const handleDesactivarRol = async (rolId: number) => {
    if (!token || !confirm('¿Estás seguro de desactivar este rol?')) return;
    
    try {
      await rolesApi.eliminarRol(token, rolId);
      await cargarRoles();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al desactivar rol');
    }
  };

  const handleActivarRol = async (rolId: number) => {
    if (!token || !confirm('¿Estás seguro de activar este rol?')) return;
    
    try {
      await rolesApi.actualizarRol(token, rolId, { activo: true });
      await cargarRoles();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al activar rol');
    }
  };

   const handleSubmitCreate = async () => {
    if (!token) return;
    try {
      console.log('🔍 Crear rol - formData:', JSON.stringify(formData, null, 2));
      await rolesApi.crearRol(token, formData);
      setShowCreateModal(false);
      await cargarRoles();
    } catch (err) {
      console.error('🔍 Error crear rol:', err);
      setError(err instanceof Error ? err.message : 'Error al crear rol');
    }
  };

  const handleSubmitEdit = async () => {
    if (!token || !selectedRol) return;
    try {
      await rolesApi.actualizarRol(token, selectedRol.id, formData);
      setShowEditModal(false);
      await cargarRoles();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al actualizar rol');
    }
  };

  const handleSubmitPermisos = async () => {
    if (!token || !selectedRol) return;
    try {
      await rolesApi.actualizarPermisosRol(token, selectedRol.id, permisosData);
      setShowPermisosModal(false);
      await cargarRoles();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al actualizar permisos');
    }
  };

  const handlePermisoChange = (recurso: string, valor: string) => {
    setPermisosData(prev => ({
      ...prev,
      [recurso]: valor,
    }));
  };

  // Filtrar roles
  const filteredRoles = roles.filter(rol => {
    const matchesSearch = 
      rol.codigo.toLowerCase().includes(searchTerm.toLowerCase()) ||
      rol.nombre.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (rol.descripcion && rol.descripcion.toLowerCase().includes(searchTerm.toLowerCase()));
    
    const matchesFilter = filterActivo === null || rol.activo === filterActivo;
    
    return matchesSearch && matchesFilter;
  });

  // Verificar permisos - solo SUPERADMIN
  if (!isSuperAdmin) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Gestión de Roles</h1>
          <p className="text-muted-foreground">
            Administra los roles y permisos del sistema
          </p>
        </div>
        <Alert>
          <AlertDescription>
            No tienes permisos para acceder a la gestión de roles.
            Solo el Super Administrador puede gestionar roles.
            <br />
            <strong>Rol Código:</strong> {user?.rol_codigo} |
            <strong> isSuperAdmin:</strong> {isSuperAdmin ? 'Sí' : 'No'}
          </AlertDescription>
        </Alert>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Gestión de Roles</h1>
          <p className="text-muted-foreground">
            Administra los roles y permisos del sistema
          </p>
        </div>
        <Button onClick={handleCrearRol} className="flex items-center gap-2">
          <UserPlus className="h-4 w-4" />
          Nuevo Rol
        </Button>
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Lista de Roles</CardTitle>
          <CardDescription>
            Todos los roles del sistema
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Filtros y búsqueda */}
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Buscar por código, nombre o descripción..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>
            <div className="flex gap-2">
              <Button
                variant={filterActivo === null ? "default" : "outline"}
                onClick={() => setFilterActivo(null)}
                size="sm"
              >
                Todos
              </Button>
              <Button
                variant={filterActivo === true ? "default" : "outline"}
                onClick={() => setFilterActivo(true)}
                size="sm"
                className="flex items-center gap-2"
              >
                <Check className="h-3 w-3" />
                Activos
              </Button>
              <Button
                variant={filterActivo === false ? "default" : "outline"}
                onClick={() => setFilterActivo(false)}
                size="sm"
                className="flex items-center gap-2"
              >
                <X className="h-3 w-3" />
                Inactivos
              </Button>
            </div>
          </div>

          {loading ? (
            <div className="text-center py-12">
              <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent mx-auto" />
              <p className="mt-2 text-muted-foreground">Cargando roles...</p>
            </div>
          ) : filteredRoles.length === 0 ? (
            <div className="text-center py-12 border rounded-lg">
              <Shield className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
              <h3 className="text-lg font-semibold mb-2">
                {searchTerm || filterActivo !== null ? 'No se encontraron roles' : 'No hay roles'}
              </h3>
              <p className="text-muted-foreground mb-4">
                {searchTerm || filterActivo !== null 
                  ? 'Intenta con otros términos de búsqueda o filtros'
                  : 'Comienza creando tu primer rol'}
              </p>
              <Button onClick={handleCrearRol} className="flex items-center gap-2 mx-auto">
                <UserPlus className="h-4 w-4" />
                Crear Primer Rol
              </Button>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b">
                    <th className="text-left py-3 px-4 font-medium">Código</th>
                    <th className="text-left py-3 px-4 font-medium">Nombre</th>
                    <th className="text-left py-3 px-4 font-medium">Descripción</th>
                    <th className="text-left py-3 px-4 font-medium">Nivel Acceso</th>
                    <th className="text-left py-3 px-4 font-medium">Permisos</th>
                    <th className="text-left py-3 px-4 font-medium">Estado</th>
                    <th className="text-left py-3 px-4 font-medium">Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredRoles.map((rol) => (
                    <tr key={rol.id} className="border-b hover:bg-muted/50">
                      <td className="py-3 px-4">
                        <div className="font-mono font-medium">{rol.codigo}</div>
                      </td>
                      <td className="py-3 px-4">
                        <div className="font-medium">{rol.nombre}</div>
                      </td>
                      <td className="py-3 px-4">
                        <div className="text-sm text-muted-foreground">{rol.descripcion || 'Sin descripción'}</div>
                      </td>
                      <td className="py-3 px-4">
                        <Badge variant="outline">
                          Nivel {rol.nivel_acceso}
                        </Badge>
                      </td>
                      <td className="py-3 px-4">
                        <div className="flex flex-wrap gap-1">
                           {Object.entries(rol.permisos).map(([recurso, acciones]) => (
                             acciones && String(acciones).length > 0 && (
                              <Badge key={recurso} variant="secondary" className="text-xs">
                                {recurso}:{acciones}
                              </Badge>
                            )
                          ))}
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <Badge variant={rol.activo ? "default" : "secondary"}>
                          {rol.activo ? 'Activo' : 'Inactivo'}
                        </Badge>
                      </td>
                      <td className="py-3 px-4">
                        <div className="flex gap-2">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleEditarRol(rol)}
                          >
                            <Edit className="h-3 w-3" />
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleGestionarPermisos(rol)}
                            title="Gestionar permisos"
                          >
                            <Lock className="h-3 w-3" />
                          </Button>
                          {rol.activo ? (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleDesactivarRol(rol.id)}
                              disabled={rol.codigo === 'SUPERADMIN'}
                            >
                              <Trash2 className="h-3 w-3" />
                            </Button>
                          ) : (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleActivarRol(rol.id)}
                            >
                              <Check className="h-3 w-3" />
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

          {/* Estadísticas */}
          {!loading && filteredRoles.length > 0 && (
            <div className="pt-4 border-t">
              <div className="flex flex-wrap gap-4 text-sm text-muted-foreground">
                <div className="flex items-center gap-2">
                  <Shield className="h-4 w-4" />
                  <span>Total: {roles.length} roles</span>
                </div>
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-green-500" />
                  <span>Activos: {roles.filter(r => r.activo).length}</span>
                </div>
                <div className="flex items-center gap-2">
                  <X className="h-4 w-4 text-red-500" />
                  <span>Inactivos: {roles.filter(r => !r.activo).length}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Users className="h-4 w-4 text-blue-500" />
                  <span>Nivel 1: {roles.filter(r => r.nivel_acceso === 1).length}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Key className="h-4 w-4 text-purple-500" />
                  <span>SUPERADMIN: {roles.filter(r => r.codigo === 'SUPERADMIN').length}</span>
                </div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Información adicional */}
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Lock className="h-5 w-5" />
              Permisos del Sistema
            </CardTitle>
            <CardDescription>
              Recursos disponibles para asignar permisos
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {['ventas', 'clientes', 'productos', 'configuracion', 'usuarios', 'roles', 'reportes'].map((recurso) => (
                <div key={recurso} className="flex items-center justify-between p-3 rounded-lg border">
                  <div>
                    <h4 className="font-medium capitalize">{recurso}</h4>
                    <p className="text-sm text-muted-foreground">Permisos: R (Leer), W (Escribir), D (Eliminar)</p>
                  </div>
                  <Badge variant="outline">RWD</Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Shield className="h-5 w-5" />
              Niveles de Acceso
            </CardTitle>
            <CardDescription>
              Jerarquía de niveles de acceso
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center justify-between p-3 rounded-lg border border-destructive">
                <div>
                  <h4 className="font-medium">Nivel 1 - SUPERADMIN</h4>
                  <p className="text-sm text-muted-foreground">Acceso total al sistema</p>
                </div>
                <Badge variant="destructive">Máximo</Badge>
              </div>
              <div className="flex items-center justify-between p-3 rounded-lg border border-primary">
                <div>
                  <h4 className="font-medium">Nivel 2 - ADMIN</h4>
                  <p className="text-sm text-muted-foreground">Administración empresarial</p>
                </div>
                <Badge variant="default">Alto</Badge>
              </div>
              <div className="flex items-center justify-between p-3 rounded-lg border border-secondary">
                <div>
                  <h4 className="font-medium">Nivel 3 - VENDEDOR/USER</h4>
                  <p className="text-sm text-muted-foreground">Operaciones básicas</p>
                </div>
                <Badge variant="secondary">Medio</Badge>
              </div>
              <div className="flex items-center justify-between p-3 rounded-lg border border-muted">
                <div>
                  <h4 className="font-medium">Nivel 4 - INVITADO</h4>
                  <p className="text-sm text-muted-foreground">Acceso limitado</p>
                </div>
                <Badge variant="outline">Bajo</Badge>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Modal Crear Rol */}
      <Sheet open={showCreateModal} onOpenChange={setShowCreateModal}>
        <SheetContent side="right" className="w-full sm:max-w-lg">
          <SheetHeader>
            <SheetTitle>Crear Nuevo Rol</SheetTitle>
          </SheetHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="codigo">Código *</Label>
              <Input
                id="codigo"
                value={formData.codigo}
                onChange={(e) => setFormData({ ...formData, codigo: e.target.value.toUpperCase() })}
                placeholder="EJ: VENDEDOR"
                className="uppercase"
              />
              <p className="text-xs text-muted-foreground">Código único en mayúsculas (sin espacios)</p>
            </div>
            <div className="space-y-2">
              <Label htmlFor="nombre">Nombre *</Label>
              <Input
                id="nombre"
                value={formData.nombre}
                onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                placeholder="Ej: Vendedor"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="descripcion">Descripción</Label>
              <Input
                id="descripcion"
                value={formData.descripcion}
                onChange={(e) => setFormData({ ...formData, descripcion: e.target.value })}
                placeholder="Descripción del rol"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="nivel_acceso">Nivel de Acceso</Label>
              <Select
                value={formData.nivel_acceso.toString()}
                onValueChange={(value) => setFormData({ ...formData, nivel_acceso: parseInt(value) })}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar nivel" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="1">Nivel 1 - SUPERADMIN (Máximo)</SelectItem>
                  <SelectItem value="2">Nivel 2 - ADMIN (Alto)</SelectItem>
                  <SelectItem value="3">Nivel 3 - USUARIO/VENDEDOR (Medio)</SelectItem>
                  <SelectItem value="4">Nivel 4 - INVITADO (Bajo)</SelectItem>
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
              Crear Rol
            </Button>
          </SheetFooter>
        </SheetContent>
      </Sheet>

      {/* Modal Editar Rol */}
      <Sheet open={showEditModal} onOpenChange={setShowEditModal}>
        <SheetContent side="right" className="w-full sm:max-w-lg">
          <SheetHeader>
            <SheetTitle>Editar Rol: {selectedRol?.codigo}</SheetTitle>
          </SheetHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="edit-codigo">Código *</Label>
              <Input
                id="edit-codigo"
                value={formData.codigo}
                onChange={(e) => setFormData({ ...formData, codigo: e.target.value.toUpperCase() })}
                placeholder="EJ: VENDEDOR"
                className="uppercase"
                disabled={selectedRol?.codigo === 'SUPERADMIN'}
              />
              {selectedRol?.codigo === 'SUPERADMIN' && (
                <p className="text-xs text-muted-foreground">El código SUPERADMIN no puede modificarse</p>
              )}
            </div>
            <div className="space-y-2">
              <Label htmlFor="edit-nombre">Nombre *</Label>
              <Input
                id="edit-nombre"
                value={formData.nombre}
                onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                placeholder="Ej: Vendedor"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="edit-descripcion">Descripción</Label>
              <Input
                id="edit-descripcion"
                value={formData.descripcion}
                onChange={(e) => setFormData({ ...formData, descripcion: e.target.value })}
                placeholder="Descripción del rol"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="edit-nivel_acceso">Nivel de Acceso</Label>
              <Select
                value={formData.nivel_acceso.toString()}
                onValueChange={(value) => setFormData({ ...formData, nivel_acceso: parseInt(value) })}
                disabled={selectedRol?.codigo === 'SUPERADMIN'}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar nivel" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="1">Nivel 1 - SUPERADMIN (Máximo)</SelectItem>
                  <SelectItem value="2">Nivel 2 - ADMIN (Alto)</SelectItem>
                  <SelectItem value="3">Nivel 3 - USUARIO/VENDEDOR (Medio)</SelectItem>
                  <SelectItem value="4">Nivel 4 - INVITADO (Bajo)</SelectItem>
                </SelectContent>
              </Select>
              {selectedRol?.codigo === 'SUPERADMIN' && (
                <p className="text-xs text-muted-foreground">El nivel de SUPERADMIN no puede modificarse</p>
              )}
            </div>
            <div className="space-y-2">
              <Label htmlFor="edit-activo">Estado</Label>
              <Select
                value={formData.activo ? 'activo' : 'inactivo'}
                onValueChange={(value) => setFormData({ ...formData, activo: value === 'activo' })}
                disabled={selectedRol?.codigo === 'SUPERADMIN'}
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

      {/* Modal Gestionar Permisos */}
      <Sheet open={showPermisosModal} onOpenChange={setShowPermisosModal}>
        <SheetContent side="right" className="w-full sm:max-w-lg">
          <SheetHeader>
            <SheetTitle>Permisos del Rol: {selectedRol?.codigo}</SheetTitle>
            <SheetDescription>
              Selecciona los permisos para cada recurso. R: Leer, W: Escribir, D: Eliminar
            </SheetDescription>
          </SheetHeader>
          <div className="space-y-4 py-4">
            {['ventas', 'clientes', 'productos', 'configuracion', 'usuarios', 'roles', 'reportes'].map((recurso) => (
              <div key={recurso} className="space-y-2">
                <Label className="capitalize">{recurso}</Label>
                <div className="flex gap-2">
                  {['', 'R', 'W', 'D', 'RW', 'RD', 'WD', 'RWD'].map((permiso) => (
                    <Button
                      key={permiso}
                      type="button"
                      variant={permisosData[recurso] === permiso ? "default" : "outline"}
                      size="sm"
                      onClick={() => handlePermisoChange(recurso, permiso)}
                      className="flex-1"
                    >
                      {permiso || 'Ninguno'}
                    </Button>
                  ))}
                </div>
              </div>
            ))}
            <div className="space-y-2">
              <Label>Permiso Especial: ALL</Label>
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant={permisosData.all === '*' ? "default" : "outline"}
                  size="sm"
                  onClick={() => handlePermisoChange('all', permisosData.all === '*' ? '' : '*')}
                  className="flex-1"
                >
                  {permisosData.all === '*' ? 'Acceso Total (*)' : 'Sin acceso total'}
                </Button>
              </div>
              <p className="text-xs text-muted-foreground">
                El permiso ALL='*' otorga acceso completo a todos los recursos (ignora permisos específicos)
              </p>
            </div>
          </div>
          <SheetFooter>
            <Button variant="outline" onClick={() => setShowPermisosModal(false)}>
              Cancelar
            </Button>
            <Button onClick={handleSubmitPermisos}>
              <Save className="h-4 w-4 mr-2" />
              Guardar Permisos
            </Button>
          </SheetFooter>
        </SheetContent>
      </Sheet>
    </div>
  );
}