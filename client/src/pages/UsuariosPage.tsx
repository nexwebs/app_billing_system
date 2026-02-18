import { useState, useEffect } from 'react';
import { Users, UserPlus, Edit, Trash2, Shield, Mail, Building, Check, X, Search, Key, RefreshCw } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetFooter } from '@/components/ui/sheet';
import { useAuth } from '@/hooks/useAuth';
import { usuariosApi, rolesApi, type UsuarioResponse, type CreateUsuarioRequest, type RolResponse } from '@/lib/api';
import { APP_CONFIG } from '@/lib/config';
import { toast } from 'sonner';

export function UsuariosPage() {
  const { token, user, hasPermission, isSuperAdmin } = useAuth();
  const [usuarios, setUsuarios] = useState<UsuarioResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterActivo, setFilterActivo] = useState<boolean | null>(null);

  // Estados para modales
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showAssignRoleModal, setShowAssignRoleModal] = useState(false);
  const [selectedUsuario, setSelectedUsuario] = useState<UsuarioResponse | null>(null);
  const [roles, setRoles] = useState<RolResponse[]>([]);
  const [loadingRoles, setLoadingRoles] = useState(false);
  
  console.log('🔍 UsuariosPage - Render', { usuarios, token, user: user?.username, isSuperAdmin });
  
  // Estado para formulario
  const [formData, setFormData] = useState<CreateUsuarioRequest>({
    username: '',
    password: '',
    email: '',
    empresa_id: user?.empresa_id || '',
    nombres: '',
    apellidos: '',
    rol_codigo: 'USER',
    activo: true,
  });

  // Helper para obtener código de rol desde ID
  const getRolCodigoFromId = (rolId: number | null): string => {
    if (!rolId) return 'USER';
    return APP_CONFIG.ROLE_CODES[rolId as keyof typeof APP_CONFIG.ROLE_CODES] || 'USER';
  };

  // Helper para obtener nombre de rol desde ID
  const getRolNombreFromId = (rolId: number | null): string => {
    console.log('🔍 getRolNombreFromId:', rolId, 'ROLE_NAMES:', APP_CONFIG.ROLE_NAMES);
    if (!rolId) return 'Sin rol';
    const nombre = APP_CONFIG.ROLE_NAMES[rolId as keyof typeof APP_CONFIG.ROLE_NAMES] || `Rol ${rolId}`;
    console.log('🔍 nombre result:', nombre);
    return nombre;
  };

  // Cargar usuarios
  useEffect(() => {
    if (token && hasPermission('usuarios', 'R')) {
      cargarUsuarios();
    }
  }, [token]);

  // Cargar roles para asignación
  useEffect(() => {
    if (token && (isSuperAdmin || hasPermission('usuarios', 'W'))) {
      cargarRoles();
    }
  }, [token]);

  const cargarUsuarios = async () => {
    setLoading(true);
    setError(null);
    
    try {
      let empresaId = '';
      if (isSuperAdmin) {
        // SUPERADMIN puede ver todos los usuarios
        empresaId = '';
      } else if (user?.empresa_id) {
        // Otros roles solo ven usuarios de su empresa
        empresaId = user.empresa_id;
      }

       const response = await usuariosApi.listarUsuarios(token!, empresaId);
       console.log('🔍 Respuesta de usuarios:', response);
       // Manejar tanto respuesta de lista paginada como array directo
       const usuariosData = Array.isArray(response) ? response : response?.items || [];
       console.log('🔍 usuariosData:', usuariosData.map(u => ({ username: u.username, rol_id: u.rol_id })));
       if (usuariosData.length > 0) {
         console.log('🔍 Primer usuario completo:', usuariosData[0]);
       }
       setUsuarios(usuariosData);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al cargar usuarios');
    } finally {
      setLoading(false);
    }
  };

  const cargarRoles = async () => {
    setLoadingRoles(true);
    try {
      const rolesData = await rolesApi.listarRoles(token!);
      setRoles(rolesData);
    } catch (err) {
      console.error('Error al cargar roles:', err);
    } finally {
      setLoadingRoles(false);
    }
  };

  const handleCrearUsuario = () => {
    setFormData({
      username: '',
      password: '',
      email: '',
      empresa_id: user?.empresa_id || '',
      nombres: '',
      apellidos: '',
      rol_codigo: 'USER',
      activo: true,
    });
    setShowCreateModal(true);
  };

  const handleEditarUsuario = (usuario: UsuarioResponse) => {
    setSelectedUsuario(usuario);
    setFormData({
      username: usuario.username,
      password: '', // No mostrar password
      email: usuario.email || '',
      empresa_id: usuario.empresa_id || '',
      nombres: usuario.nombres || '',
      apellidos: usuario.apellidos || '',
      rol_codigo: getRolCodigoFromId(usuario.rol_id),
      activo: usuario.activo,
    });
    setShowEditModal(true);
  };

  const handleDesactivarUsuario = async (usuarioId: number) => {
    if (!token || !confirm('¿Estás seguro de desactivar este usuario?')) return;
    
    try {
      await usuariosApi.desactivarUsuario(token, usuarioId);
      await cargarUsuarios();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al desactivar usuario');
    }
  };

  const handleActivarUsuario = async (usuarioId: number) => {
    if (!token || !confirm('¿Estás seguro de activar este usuario?')) return;
    
    try {
      await usuariosApi.actualizarUsuario(token, usuarioId, { activo: true });
      await cargarUsuarios();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al activar usuario');
    }
  };

  const handleSubmitCreate = async () => {
    if (!token) return;
    try {
      await usuariosApi.crearUsuario(token, formData);
      setShowCreateModal(false);
      await cargarUsuarios();
      toast.success('Usuario creado exitosamente', {
        description: `El usuario ${formData.username} ha sido creado`,
        duration: 4000,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al crear usuario');
      toast.error('Error al crear usuario', {
        description: err instanceof Error ? err.message : 'Error desconocido',
      });
    }
  };

  const handleSubmitEdit = async () => {
    if (!token || !selectedUsuario) return;
    try {
      // No enviar password si está vacío
      const { password, ...updateData } = formData;
      const dataToSend = password ? formData : updateData;
      await usuariosApi.actualizarUsuario(token, selectedUsuario.id, dataToSend);
      setShowEditModal(false);
      await cargarUsuarios();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al actualizar usuario');
    }
  };

  const handleAssignRole = (usuario: UsuarioResponse) => {
    console.log('🔍 Abriendo modal asignar rol para:', usuario);
    console.log('🔍 Usuario actual (user):', user);
    setSelectedUsuario(usuario);
    setShowAssignRoleModal(true);
  };

  const handleSubmitAssignRole = async (rolCodigo: string) => {
    console.log('🔍 Asignando rol', selectedUsuario, rolCodigo);
    console.log('🔍 Usuario actual (user):', user);
    if (selectedUsuario && user && selectedUsuario.id === user.id) {
      console.warn('⚠️ Asignando rol a sí mismo (SUPERADMIN self-assignment)');
    }
    if (!token || !selectedUsuario) return;
    try {
      console.log('🔍 Llamando API asignarRolUsuarioPorCodigo con usuarioId:', selectedUsuario.id, 'rolCodigo:', rolCodigo);
      await usuariosApi.asignarRolUsuarioPorCodigo(token, selectedUsuario.id, rolCodigo);
      setShowAssignRoleModal(false);
      await cargarUsuarios();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al asignar rol');
    }
  };

  // Filtrar usuarios - asegurar que usuarios sea array
  const usuariosArray = Array.isArray(usuarios) ? usuarios : [];
  const filteredUsuarios = usuariosArray.filter(usuario => {
    // Validar que usuario exista y tenga propiedades necesarias
    if (!usuario || !usuario.username) return false;
    
    const matchesSearch = 
      usuario.username.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (usuario.nombres && usuario.nombres.toLowerCase().includes(searchTerm.toLowerCase())) ||
      (usuario.apellidos && usuario.apellidos.toLowerCase().includes(searchTerm.toLowerCase())) ||
      (usuario.email && usuario.email.toLowerCase().includes(searchTerm.toLowerCase()));
    
    const matchesFilter = filterActivo === null || usuario.activo === filterActivo;
    
    return matchesSearch && matchesFilter;
  });

  // Verificar permisos - SUPERADMIN siempre tiene acceso
  const tienePermiso = isSuperAdmin || hasPermission('usuarios', 'R')
  console.log('🔍 UsuariosPage - tienePermiso usuarios R:', tienePermiso)
  console.log('🔍 UsuariosPage - isSuperAdmin:', isSuperAdmin)
  console.log('🔍 UsuariosPage - user rol_id:', user?.rol_id)
  console.log('🔍 UsuariosPage - user rol_codigo:', user?.rol_codigo)
  
  if (!tienePermiso) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Gestión de Usuarios</h1>
          <p className="text-muted-foreground">
            Administra los usuarios del sistema
          </p>
        </div>
        <Alert>
          <AlertDescription>
            No tienes permisos para acceder a la gestión de usuarios.
            Solo el Super Administrador puede gestionar usuarios.
            <br />
            <strong>Rol ID:</strong> {user?.rol_id} | 
            <strong> Rol Código:</strong> {user?.rol_codigo} |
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
          <h1 className="text-3xl font-bold tracking-tight">Gestión de Usuarios</h1>
          <p className="text-muted-foreground">
            Administra los usuarios del sistema
          </p>
        </div>
        {hasPermission('usuarios', 'W') && (
          <Button onClick={handleCrearUsuario} className="flex items-center gap-2">
            <UserPlus className="h-4 w-4" />
            Nuevo Usuario
          </Button>
        )}
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Lista de Usuarios</CardTitle>
          <CardDescription>
            {isSuperAdmin ? 'Todos los usuarios del sistema' : 'Usuarios de tu empresa'}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Filtros y búsqueda */}
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Buscar por nombre, usuario o email..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  cargarUsuarios();
                  toast.info('Lista de usuarios actualizada');
                }}
              >
                <RefreshCw className="h-4 w-4 mr-1" />
                Actualizar
              </Button>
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
              <p className="mt-2 text-muted-foreground">Cargando usuarios...</p>
            </div>
          ) : filteredUsuarios.length === 0 ? (
            <div className="text-center py-12 border rounded-lg">
              <Users className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
              <h3 className="text-lg font-semibold mb-2">
                {searchTerm || filterActivo !== null ? 'No se encontraron usuarios' : 'No hay usuarios'}
              </h3>
              <p className="text-muted-foreground mb-4">
                {searchTerm || filterActivo !== null 
                  ? 'Intenta con otros términos de búsqueda o filtros'
                  : 'Comienza creando tu primer usuario'}
              </p>
              {hasPermission('usuarios', 'W') && (
                <Button onClick={handleCrearUsuario} className="flex items-center gap-2 mx-auto">
                  <UserPlus className="h-4 w-4" />
                  Crear Primer Usuario
                </Button>
              )}
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b">
                    <th className="text-left py-3 px-4 font-medium">Usuario</th>
                    <th className="text-left py-3 px-4 font-medium">Nombre</th>
                    <th className="text-left py-3 px-4 font-medium">Contacto</th>
                    <th className="text-left py-3 px-4 font-medium">Rol</th>
                    <th className="text-left py-3 px-4 font-medium">Estado</th>
                    <th className="text-left py-3 px-4 font-medium">Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredUsuarios.map((usuario) => (
                    <tr key={usuario.id} className="border-b hover:bg-muted/50">
                      <td className="py-3 px-4">
                        <div className="font-medium">{usuario.username}</div>
                        {usuario.requiere_cambio_password && (
                          <Badge variant="destructive" className="text-xs mt-1">
                            Cambiar contraseña
                          </Badge>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <div>
                          <div className="font-medium">
                            {usuario.nombres} {usuario.apellidos}
                          </div>

                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <div className="space-y-1">
                          {usuario.email && (
                            <div className="flex items-center gap-2 text-sm">
                              <Mail className="h-3 w-3" />
                              {usuario.email}
                            </div>
                          )}
                          {usuario.ultimo_acceso && (
                            <div className="text-xs text-muted-foreground">
                              Último acceso: {new Date(usuario.ultimo_acceso).toLocaleDateString()}
                            </div>
                          )}
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        {console.log('🔍 usuario:', usuario.username, 'rol_id:', usuario.rol_id)}
                        <Badge variant="outline">
                           {getRolNombreFromId(usuario.rol_id)}
                        </Badge>
                      </td>
                      <td className="py-3 px-4">
                        <Badge variant={usuario.activo ? "default" : "secondary"}>
                          {usuario.activo ? 'Activo' : 'Inactivo'}
                        </Badge>
                        {usuario.bloqueado_hasta && (
                          <div className="text-xs text-destructive mt-1">
                            Bloqueado hasta: {new Date(usuario.bloqueado_hasta).toLocaleDateString()}
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <div className="flex gap-2">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleEditarUsuario(usuario)}
                            disabled={!hasPermission('usuarios', 'W')}
                          >
                            <Edit className="h-3 w-3" />
                          </Button>
                          {isSuperAdmin && (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleAssignRole(usuario)}
                              title="Asignar rol"
                            >
                              <Key className="h-3 w-3" />
                            </Button>
                          )}
                          {usuario.activo ? (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleDesactivarUsuario(usuario.id)}
                              disabled={!hasPermission('usuarios', 'D') || usuario.id === user?.id}
                            >
                              <Trash2 className="h-3 w-3" />
                            </Button>
                          ) : (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleActivarUsuario(usuario.id)}
                              disabled={!hasPermission('usuarios', 'W')}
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
          {!loading && filteredUsuarios.length > 0 && (
            <div className="pt-4 border-t">
              <div className="flex flex-wrap gap-4 text-sm text-muted-foreground">
                <div className="flex items-center gap-2">
                  <Users className="h-4 w-4" />
                   <span>Total: {usuariosArray.length} usuarios</span>
                </div>
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-green-500" />
                   <span>Activos: {usuariosArray.filter(u => u && u.activo).length}</span>
                </div>
                <div className="flex items-center gap-2">
                  <X className="h-4 w-4 text-red-500" />
                   <span>Inactivos: {usuariosArray.filter(u => u && !u.activo).length}</span>
                </div>
                {isSuperAdmin && (
                  <div className="flex items-center gap-2">
                    <Shield className="h-4 w-4 text-purple-500" />
                      <span>Super Admins: {usuariosArray.filter(u => u && u.rol_id === APP_CONFIG.ROLES.SUPERADMIN).length}</span>
                  </div>
                )}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Información adicional para SUPERADMIN */}
      {isSuperAdmin && (
        <div className="grid gap-6 md:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Shield className="h-5 w-5" />
                Permisos de Usuarios
              </CardTitle>
              <CardDescription>
                Resumen de permisos por rol
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex items-center justify-between p-3 rounded-lg border">
                  <div>
                    <h4 className="font-medium">Super Administradores</h4>
                    <p className="text-sm text-muted-foreground">Acceso total al sistema</p>
                  </div>
                   <Badge variant="default">{usuariosArray.filter(u => u && u.rol_id === APP_CONFIG.ROLES.SUPERADMIN).length}</Badge>
                </div>
                <div className="flex items-center justify-between p-3 rounded-lg border">
                  <div>
                    <h4 className="font-medium">Administradores</h4>
                    <p className="text-sm text-muted-foreground">Gestión empresarial</p>
                  </div>
                   <Badge variant="secondary">{usuariosArray.filter(u => u && u.rol_id === APP_CONFIG.ROLES.ADMIN).length}</Badge>
                </div>
                <div className="flex items-center justify-between p-3 rounded-lg border">
                  <div>
                    <h4 className="font-medium">Usuarios</h4>
                    <p className="text-sm text-muted-foreground">Operaciones básicas</p>
                  </div>
                   <Badge variant="outline">{usuariosArray.filter(u => u && u.rol_id === APP_CONFIG.ROLES.USER).length}</Badge>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Building className="h-5 w-5" />
                Distribución por Empresa
              </CardTitle>
              <CardDescription>
                Usuarios por empresa (solo SUPERADMIN)
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-sm">
                    <span>Empresa Principal</span>
                    <span className="font-medium">8 usuarios</span>
                  </div>
                  <div className="h-2 rounded-full bg-secondary">
                    <div className="h-full w-3/4 rounded-full bg-primary" />
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-sm">
                    <span>Empresa Secundaria</span>
                    <span className="font-medium">4 usuarios</span>
                  </div>
                  <div className="h-2 rounded-full bg-secondary">
                    <div className="h-full w-2/4 rounded-full bg-primary" />
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-sm">
                    <span>Otras Empresas</span>
                    <span className="font-medium">12 usuarios</span>
                  </div>
                  <div className="h-2 rounded-full bg-secondary">
                    <div className="h-full w-full rounded-full bg-primary" />
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Modal Crear Usuario */}
      <Sheet open={showCreateModal} onOpenChange={setShowCreateModal}>
        <SheetContent side="right" className="w-full sm:max-w-lg">
          <SheetHeader>
            <SheetTitle>Crear Nuevo Usuario</SheetTitle>
          </SheetHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="username">Nombre de usuario *</Label>
              <Input
                id="username"
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                placeholder="johndoe"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="password">Contraseña *</Label>
              <Input
                id="password"
                type="password"
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                placeholder="********"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                placeholder="usuario@empresa.com"
              />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="nombres">Nombres</Label>
                <Input
                  id="nombres"
                  value={formData.nombres}
                  onChange={(e) => setFormData({ ...formData, nombres: e.target.value })}
                  placeholder="Juan"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="apellidos">Apellidos</Label>
                <Input
                  id="apellidos"
                  value={formData.apellidos}
                  onChange={(e) => setFormData({ ...formData, apellidos: e.target.value })}
                  placeholder="Pérez"
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="rol_codigo">Rol</Label>
              <Select
                value={formData.rol_codigo}
                onValueChange={(value) => setFormData({ ...formData, rol_codigo: value })}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar rol" />
                </SelectTrigger>
                <SelectContent>
                  {roles.map((rol) => (
                    <SelectItem key={rol.id} value={rol.codigo}>
                      {rol.nombre} ({rol.codigo})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="empresa_id">ID Empresa (solo SUPERADMIN)</Label>
              <Input
                id="empresa_id"
                value={formData.empresa_id}
                onChange={(e) => setFormData({ ...formData, empresa_id: e.target.value })}
                placeholder="UUID de empresa"
                disabled={!isSuperAdmin}
              />
            </div>
          </div>
          <SheetFooter>
            <Button variant="outline" onClick={() => setShowCreateModal(false)}>
              Cancelar
            </Button>
            <Button onClick={handleSubmitCreate}>
              Crear Usuario
            </Button>
          </SheetFooter>
        </SheetContent>
      </Sheet>

      {/* Modal Editar Usuario */}
      <Sheet open={showEditModal} onOpenChange={setShowEditModal}>
        <SheetContent side="right" className="w-full sm:max-w-lg">
          <SheetHeader>
            <SheetTitle>Editar Usuario</SheetTitle>
          </SheetHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="edit-username">Nombre de usuario</Label>
              <Input
                id="edit-username"
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                disabled
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="edit-password">Nueva Contraseña (dejar en blanco para no cambiar)</Label>
              <Input
                id="edit-password"
                type="password"
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                placeholder="********"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="edit-email">Email</Label>
              <Input
                id="edit-email"
                type="email"
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                placeholder="usuario@empresa.com"
              />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="edit-nombres">Nombres</Label>
                <Input
                  id="edit-nombres"
                  value={formData.nombres}
                  onChange={(e) => setFormData({ ...formData, nombres: e.target.value })}
                  placeholder="Juan"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="edit-apellidos">Apellidos</Label>
                <Input
                  id="edit-apellidos"
                  value={formData.apellidos}
                  onChange={(e) => setFormData({ ...formData, apellidos: e.target.value })}
                  placeholder="Pérez"
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="edit-rol_codigo">Rol</Label>
              <Select
                value={formData.rol_codigo}
                onValueChange={(value) => setFormData({ ...formData, rol_codigo: value })}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar rol" />
                </SelectTrigger>
                <SelectContent>
                  {roles.map((rol) => (
                    <SelectItem key={rol.id} value={rol.codigo}>
                      {rol.nombre} ({rol.codigo})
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
              Guardar Cambios
            </Button>
          </SheetFooter>
        </SheetContent>
      </Sheet>

      {/* Modal Asignar Rol */}
      <Sheet open={showAssignRoleModal} onOpenChange={setShowAssignRoleModal}>
        <SheetContent side="right" className="w-full sm:max-w-md">
          <SheetHeader>
            <SheetTitle>Asignar Rol a {selectedUsuario?.username}</SheetTitle>
          </SheetHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Seleccionar Rol</Label>
              <Select onValueChange={handleSubmitAssignRole}>
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar rol" />
                </SelectTrigger>
                <SelectContent>
                  {roles.map((rol) => (
                    <SelectItem key={rol.id} value={rol.codigo}>
                      {rol.nombre} ({rol.codigo})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <p className="text-sm text-muted-foreground">
              Al seleccionar un rol se asignará inmediatamente al usuario.
            </p>
          </div>
          <SheetFooter>
            <Button variant="outline" onClick={() => setShowAssignRoleModal(false)}>
              Cancelar
            </Button>
          </SheetFooter>
        </SheetContent>
      </Sheet>
    </div>
  );
}