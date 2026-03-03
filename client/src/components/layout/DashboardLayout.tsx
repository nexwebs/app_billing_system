import { useState, useEffect } from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import { 
  LayoutDashboard, 
  FileText, 
  Users, 
  Settings, 
  Menu, 
  LogOut,
  Receipt,
  Shield,
  UserCheck,
  BarChart3,
  Bell,
  Package,
  Store,
  UserCog,
  Crown,
  PlusCircle,
  Briefcase,
  Wallet,
  XCircle,
  Clock,
  AlertTriangle,
  CheckCircle,
  Info,
  ChevronDown,
  ChevronRight,
  ShoppingCart,
  TrendingUp
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { ThemeToggle } from '@/components/ui/theme-toggle';
import { Badge } from '@/components/ui/badge';
import { Sheet, SheetContent, SheetTrigger } from '@/components/ui/sheet';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { useAuth, type UserRole } from '@/hooks/useAuth';
import { cn } from '@/lib/utils';
import { dashboardApi, type NotificacionResponse } from '@/lib/api';
import { toast } from 'sonner';

interface NavItem {
  name: string;
  href: string;
  icon: React.ElementType;
  badge?: string;
}

interface NavSection {
  id: string;
  name: string;
  icon: React.ElementType;
  defaultOpen: boolean;
  items: NavItem[];
}

const getNavSections = (role: UserRole | undefined, hasPermission: (resource: string, action: 'R' | 'W' | 'D') => boolean): { sections: NavSection[], standaloneItems: NavItem[] } => {
  const sections: NavSection[] = [];
  const standaloneItems: NavItem[] = [];

  // Sección: Gestión Facturas (por defecto expandida)
  const facturacionItems: NavItem[] = [];
  
  if (hasPermission('ventas', 'R') || !role) {
    facturacionItems.push({ name: 'Facturas', href: '/facturas', icon: FileText });
  }
  
  if (hasPermission('ventas', 'W')) {
    facturacionItems.push({ name: 'Nueva Factura', href: '/nueva-factura', icon: PlusCircle, badge: 'Nuevo' });
  }
  
  if (facturacionItems.length > 0) {
    sections.push({
      id: 'facturacion',
      name: 'Gestión Facturas',
      icon: TrendingUp,
      defaultOpen: true,
      items: facturacionItems
    });
  }

  // Stakeholders (enlace directo)
  if (hasPermission('clientes', 'R') || hasPermission('proveedores', 'R')) {
    standaloneItems.push({ name: 'Stakeholders', href: '/stakeholders', icon: Briefcase });
  }

  // Productos (enlace directo)
  if (hasPermission('productos', 'R')) {
    standaloneItems.push({ name: 'Productos', href: '/productos', icon: Package });
  }

  // Sección: Gestión Compras
  const comprasItems: NavItem[] = [];
  
  if (hasPermission('compras', 'R')) {
    comprasItems.push({ name: 'Compras', href: '/compras', icon: Store });
  }
  
  if (hasPermission('compras', 'W')) {
    comprasItems.push({ name: 'Nueva Compra', href: '/nueva-compra', icon: PlusCircle });
  }
  
  if (comprasItems.length > 0) {
    sections.push({
      id: 'compras',
      name: 'Gestión Compras',
      icon: ShoppingCart,
      defaultOpen: false,
      items: comprasItems
    });
  }

  // Caja y Bancos (enlace directo)
  if (hasPermission('cajas', 'R')) {
    standaloneItems.push({ name: 'Caja y Bancos', href: '/caja', icon: Wallet });
  }

  // Reportes (enlace directo - solo Admin)
  if (role === 'ADMIN' || role === 'SUPERADMIN') {
    standaloneItems.push({ name: 'Reportes', href: '/reportes', icon: BarChart3, badge: 'Admin' });
  }

  // Configuración (enlace directo)
  if (hasPermission('configuracion', 'R')) {
    standaloneItems.push({ name: 'Configuración', href: '/configuracion', icon: Settings });
  }

  // Sección: Administración (solo SuperAdmin)
  if (role === 'SUPERADMIN') {
    sections.push({
      id: 'admin',
      name: 'Administración',
      icon: Shield,
      defaultOpen: false,
      items: [
        { name: 'Usuarios', href: '/usuarios', icon: UserCog, badge: 'SuperAdmin' },
        { name: 'Empresas', href: '/empresas', icon: Store, badge: 'SuperAdmin' },
        { name: 'Roles', href: '/roles', icon: Shield, badge: 'SuperAdmin' }
      ]
    });
  }

  return { sections, standaloneItems };
};

function SidebarContent({ 
  sections, 
  standaloneItems,
  location, 
  user, 
  userName, 
  userInitial, 
  roleName, 
  RoleIcon, 
  isAdmin, 
  isSuperAdmin, 
  onLogout 
}: { 
  sections: NavSection[];
  standaloneItems: NavItem[];
  location: any;
  user: any;
  userName: string;
  userInitial: string;
  roleName: string;
  RoleIcon: any;
  isAdmin: boolean;
  isSuperAdmin: boolean;
  onLogout: () => void;
}) {
  const [openSections, setOpenSections] = useState<Record<string, boolean>>(() => {
    const initial: Record<string, boolean> = {};
    sections.forEach(s => {
      initial[s.id] = s.defaultOpen;
    });
    return initial;
  });

  const toggleSection = (sectionId: string) => {
    setOpenSections(prev => ({
      ...prev,
      [sectionId]: !prev[sectionId]
    }));
  };

  return (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center gap-2 px-6 border-b border-border">
        <Receipt className="h-6 w-6 text-primary" />
        <span className="text-lg font-semibold">Nexwebs</span>
      </div>

      <nav className="flex-1 space-y-1 p-4 overflow-y-auto">
        {/* Dashboard - siempre visible sin sección */}
        <Link
          to="/"
          className={cn(
            "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors group",
            location.pathname === "/" 
              ? "bg-primary text-primary-foreground" 
              : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
          )}
        >
          <LayoutDashboard className={cn(
            "h-4 w-4 transition-transform group-hover:scale-110",
            location.pathname === "/" && "text-primary-foreground"
          )} />
          Dashboard
        </Link>

        {/* Items standalone (Stakeholders, Productos, Caja y Bancos, Reportes, Configuración) */}
        {standaloneItems.map((item) => {
          const itemIsActive = location.pathname === item.href;
          return (
            <Link
              key={item.name}
              to={item.href}
              className={cn(
                "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors group",
                itemIsActive 
                  ? "bg-primary text-primary-foreground" 
                  : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
              )}
            >
              <item.icon className={cn(
                "h-4 w-4 transition-transform group-hover:scale-110",
                itemIsActive && "text-primary-foreground"
              )} />
              {item.name}
              {item.badge && (
                <Badge 
                  variant="outline" 
                  className={cn(
                    "ml-auto text-xs",
                    itemIsActive 
                      ? "bg-primary-foreground/20 text-primary-foreground border-primary-foreground/30" 
                      : item.badge === 'Nuevo' 
                      ? 'bg-green-100 text-green-800 border-green-300 dark:bg-green-900 dark:text-green-100 dark:border-green-700'
                      : 'bg-red-100 text-red-800 border-red-300 dark:bg-red-900 dark:text-red-100 dark:border-red-700'
                  )}
                >
                  {item.badge}
                </Badge>
              )}
            </Link>
          );
        })}

        {sections.map((section) => {
          const isOpen = openSections[section.id];
          const isActive = section.items.some(item => 
            location.pathname === item.href || location.pathname.startsWith(`${item.href}/`)
          );

          return (
            <div key={section.id} className="space-y-1">
              {/* Section Header */}
              <button
                onClick={() => toggleSection(section.id)}
                className={cn(
                  "flex items-center justify-between w-full px-3 py-2 text-sm font-medium rounded-md transition-colors",
                  isActive 
                    ? "bg-primary/10 text-primary" 
                    : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                )}
              >
                <div className="flex items-center gap-3">
                  <section.icon className="h-4 w-4" />
                  <span>{section.name}</span>
                </div>
                {section.items.length > 1 && (
                  isOpen ? (
                    <ChevronDown className="h-4 w-4" />
                  ) : (
                    <ChevronRight className="h-4 w-4" />
                  )
                )}
              </button>

              {/* Section Items */}
              {isOpen && section.items.length > 0 && (
                <div className="ml-4 space-y-1 mt-1">
                  {section.items.map((item) => {
                    const itemIsActive = location.pathname === item.href;
                    return (
                      <Link
                        key={item.name}
                        to={item.href}
                        className={cn(
                          "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors group",
                          itemIsActive 
                            ? "bg-primary text-primary-foreground" 
                            : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                        )}
                      >
                        <item.icon className={cn(
                          "h-4 w-4 transition-transform group-hover:scale-110",
                          itemIsActive && "text-primary-foreground"
                        )} />
                        {item.name}
                        {item.badge && (
                          <Badge 
                            variant="outline" 
                            className={cn(
                              "ml-auto text-xs",
                              itemIsActive 
                                ? "bg-primary-foreground/20 text-primary-foreground border-primary-foreground/30" 
                                : item.badge === 'Nuevo' 
                                ? 'bg-green-100 text-green-800 border-green-300 dark:bg-green-900 dark:text-green-100 dark:border-green-700'
                                : 'bg-red-100 text-red-800 border-red-300 dark:bg-red-900 dark:text-red-100 dark:border-red-700'
                            )}
                          >
                            {item.badge}
                          </Badge>
                        )}
                      </Link>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}
      </nav>

      <div className="border-t border-border p-4">
        <div className="flex items-center gap-3">
          <Avatar>
            <AvatarFallback className={cn(
              "text-white font-semibold",
              isSuperAdmin && "bg-red-600",
              isAdmin && !isSuperAdmin && "bg-blue-600",
              !isAdmin && "bg-gray-600"
            )}>
              {userInitial}
            </AvatarFallback>
          </Avatar>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium truncate">{userName}</p>
            <p className="text-xs text-muted-foreground truncate">{roleName}</p>
          </div>
          <Button 
            variant="ghost" 
            size="icon" 
            onClick={onLogout}
            title="Cerrar sesión"
          >
            <LogOut className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  );
}

function getRoleIcon(role: UserRole | undefined) {
  switch (role) {
    case 'SUPERADMIN':
      return Crown;
    case 'ADMIN':
      return Shield;
    default:
      return UserCheck;
  }
}

export function DashboardLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notificaciones, setNotificaciones] = useState<NotificacionResponse['data'] | null>(null);
  const [loadingNotif, setLoadingNotif] = useState(false);
  const location = useLocation();
  const { user, logout, hasPermission, roleName, isSuperAdmin, isAdmin, token } = useAuth();
  
  const { sections, standaloneItems } = getNavSections(user?.rol_codigo, hasPermission);
  const userName = user?.nombres ? `${user.nombres} ${user.apellidos || ''}`.trim() : user?.username || 'Usuario';
  const userInitial = userName.charAt(0).toUpperCase();
  const RoleIcon = getRoleIcon(user?.rol_codigo);

  // Cargar notificaciones
  const cargarNotificaciones = async () => {
    if (!token) return;
    
    setLoadingNotif(true);
    try {
      const response = await dashboardApi.obtenerNotificaciones(token);
      if (response.success) {
        setNotificaciones(response.data);
      }
    } catch (error) {
      console.error('Error cargando notificaciones:', error);
    } finally {
      setLoadingNotif(false);
    }
  };

  useEffect(() => {
    cargarNotificaciones();
    // Recargar cada 5 minutos
    const interval = setInterval(cargarNotificaciones, 300000);
    return () => clearInterval(interval);
  }, [token]);

  const getIconoNotificacion = (icono: string) => {
    switch (icono) {
      case 'XCircle': return XCircle;
      case 'Clock': return Clock;
      case 'Package': return Package;
      case 'AlertTriangle': return AlertTriangle;
      case 'Users': return Users;
      case 'CheckCircle': return CheckCircle;
      default: return Info;
    }
  };

  const handleLogout = () => {
    logout();
    window.location.href = '/login';
  };

  const sidebarProps = {
    sections,
    standaloneItems,
    location,
    user,
    userName,
    userInitial,
    roleName,
    RoleIcon,
    isAdmin,
    isSuperAdmin,
    onLogout: handleLogout
  };
  
  return (
    <div className="min-h-screen bg-background">
      <div className="hidden lg:block fixed inset-y-0 left-0 z-50 w-64 bg-card border-r border-border">
        <SidebarContent {...sidebarProps} />
      </div>

      <div className="lg:pl-64">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-2 border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-2">
            <Sheet open={sidebarOpen} onOpenChange={setSidebarOpen}>
              <SheetTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  className="lg:hidden h-10 w-10"
                >
                  <Menu className="h-5 w-5" />
                  <span className="sr-only">Abrir menú</span>
                </Button>
              </SheetTrigger>
              <SheetContent side="left" className="w-64 p-0 bg-card border-r border-border">
                <SidebarContent 
                  {...sidebarProps}
                  onLogout={() => {
                    handleLogout();
                    setSidebarOpen(false);
                  }}
                />
              </SheetContent>
            </Sheet>
            
            <div className="flex items-center gap-2">
              <Receipt className="h-6 w-6 text-primary lg:hidden" />
              <span className="text-lg font-semibold lg:hidden">Nexwebs</span>
            </div>
          </div>

          <div className="flex items-center gap-1 sm:gap-2">
            {hasPermission('ventas', 'W') && (
              <Button 
                variant="default" 
                size="sm"
                onClick={() => window.location.href = '/nueva-factura'}
                className="hidden sm:flex"
              >
                <PlusCircle className="mr-2 h-4 w-4" />
                Nueva Factura
              </Button>
            )}
            
            {(isAdmin || isSuperAdmin) && (
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button 
                    variant="ghost" 
                    size="icon" 
                    className="relative h-10 w-10"
                    disabled={loadingNotif}
                  >
                    <Bell className="h-5 w-5" />
                    {notificaciones && notificaciones.conteo > 0 && (
                      <span className="absolute top-1 right-1 h-4 w-4 sm:h-5 sm:w-5 rounded-full bg-destructive text-destructive-foreground text-[10px] sm:text-xs flex items-center justify-center animate-pulse">
                        {notificaciones.conteo > 99 ? '99+' : notificaciones.conteo}
                      </span>
                    )}
                    <span className="sr-only">Notificaciones</span>
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-80">
                  <DropdownMenuLabel className="flex items-center justify-between">
                    <span>Notificaciones</span>
                    {notificaciones && notificaciones.conteo > 0 && (
                      <Badge variant="destructive" className="text-xs">
                        {notificaciones.conteo} pendientes
                      </Badge>
                    )}
                  </DropdownMenuLabel>
                  <DropdownMenuSeparator />
                  <div className="h-[300px] overflow-y-auto">
                    {notificaciones && notificaciones.notificaciones.length > 0 ? (
                      notificaciones.notificaciones.map((notif) => {
                        const Icon = getIconoNotificacion(notif.icono);
                        return (
                          <DropdownMenuItem
                            key={notif.id}
                            className="flex flex-col items-start gap-1 p-3 cursor-pointer"
                            onClick={() => {
                              window.location.href = notif.link;
                              toast.info(`Navegando a: ${notif.titulo}`);
                            }}
                          >
                            <div className="flex items-center gap-2 w-full">
                              <div className={`p-1.5 rounded-full ${
                                notif.tipo === 'error' ? 'bg-red-100 text-red-600' :
                                notif.tipo === 'warning' ? 'bg-yellow-100 text-yellow-600' :
                                notif.tipo === 'success' ? 'bg-green-100 text-green-600' :
                                'bg-blue-100 text-blue-600'
                              }`}>
                                <Icon className="h-4 w-4" />
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-sm font-medium truncate">{notif.titulo}</p>
                                <p className="text-xs text-muted-foreground line-clamp-2">{notif.mensaje}</p>
                              </div>
                              {notif.conteo > 1 && (
                                <Badge variant="outline" className="text-xs shrink-0">
                                  {notif.conteo}
                                </Badge>
                              )}
                            </div>
                          </DropdownMenuItem>
                        );
                      })
                    ) : (
                      <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
                        <CheckCircle className="h-8 w-8 mb-2 opacity-50" />
                        <p className="text-sm">No hay notificaciones</p>
                      </div>
                    )}
                  </div>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem 
                    className="justify-center text-sm text-muted-foreground cursor-pointer"
                    onClick={() => {
                      cargarNotificaciones();
                      toast.success('Actualizado');
                    }}
                  >
                    Actualizar
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            )}
              
            <ThemeToggle className="h-10 w-10" />
          </div>
        </header>

        <main className="p-4 sm:p-6 lg:p-8 space-y-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default DashboardLayout;
