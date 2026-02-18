import { Navigate, useLocation } from 'react-router-dom';
import { useAuth, type UserRole } from '@/hooks/useAuth';
import { Loader2 } from 'lucide-react';

interface ProtectedRouteProps {
  children: React.ReactNode;
  adminOnly?: boolean;
  superAdminOnly?: boolean;
  allowedRoles?: UserRole[];
  requiredPermission?: {
    resource: string;
    action: 'R' | 'W' | 'D';
  };
}

export function ProtectedRoute({ 
  children, 
  adminOnly = false, 
  superAdminOnly = false,
  allowedRoles,
  requiredPermission 
}: ProtectedRouteProps) {
  const location = useLocation();
  const { user, isAuthenticated, isLoading, isSuperAdmin, isAdmin, hasPermission, roleName } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  // Validación de SUPERADMIN
  if (superAdminOnly && !isSuperAdmin) {
    return (
      <div className="min-h-screen flex items-center justify-center p-4">
        <div className="text-center">
          <h2 className="text-2xl font-bold mb-2">Acceso Restringido</h2>
          <p className="text-muted-foreground">
            Esta sección requiere permisos de Super Administrador.
          </p>
          <p className="text-sm text-muted-foreground mt-2">
            Tu rol actual: {roleName}
          </p>
        </div>
      </div>
    );
  }

  // Validación de ADMIN (incluye SUPERADMIN)
  if (adminOnly && !isAdmin) {
    return (
      <div className="min-h-screen flex items-center justify-center p-4">
        <div className="text-center">
          <h2 className="text-2xl font-bold mb-2">Acceso Restringido</h2>
          <p className="text-muted-foreground">
            Esta sección requiere permisos de Administrador.
          </p>
          <p className="text-sm text-muted-foreground mt-2">
            Tu rol actual: {roleName}
          </p>
        </div>
      </div>
    );
  }

  // Validación de roles específicos
  if (allowedRoles && user?.rol_codigo) {
    if (!allowedRoles.includes(user.rol_codigo)) {
      return (
        <div className="min-h-screen flex items-center justify-center p-4">
          <div className="text-center">
            <h2 className="text-2xl font-bold mb-2">Acceso Restringido</h2>
            <p className="text-muted-foreground">
              Esta sección requiere uno de los siguientes roles: {allowedRoles.join(', ')}
            </p>
            <p className="text-sm text-muted-foreground mt-2">
              Tu rol actual: {roleName}
            </p>
          </div>
        </div>
      );
    }
  }

  // Validación de permisos específicos
  if (requiredPermission) {
    if (!hasPermission(requiredPermission.resource, requiredPermission.action)) {
      return (
        <div className="min-h-screen flex items-center justify-center p-4">
          <div className="text-center">
            <h2 className="text-2xl font-bold mb-2">Permiso Denegado</h2>
            <p className="text-muted-foreground">
              No tienes permiso para {requiredPermission.action === 'R' ? 'ver' : 
                requiredPermission.action === 'W' ? 'modificar' : 'eliminar'} este recurso.
            </p>
            <p className="text-sm text-muted-foreground mt-2">
              Recurso: {requiredPermission.resource}
            </p>
          </div>
        </div>
      );
    }
  }

  return <>{children}</>;
}
