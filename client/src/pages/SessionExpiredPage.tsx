import { useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Lock, AlertCircle, LogIn } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

export function SessionExpiredPage() {
  const navigate = useNavigate();
  const location = useLocation();
  
  // Obtener el mensaje de error de la URL si existe
  const searchParams = new URLSearchParams(location.search);
  const reason = searchParams.get('reason') || 'expired';
  
  const messages = {
    expired: {
      title: 'Sesión Expirada',
      description: 'Tu sesión ha expirado por inactividad. Por seguridad, debes iniciar sesión nuevamente.',
      icon: Lock
    },
    invalid: {
      title: 'Sesión Inválida',
      description: 'Tu sesión no es válida o ha sido cerrada desde otro dispositivo.',
      icon: AlertCircle
    }
  };
  
  const { title, description, icon: Icon } = messages[reason as keyof typeof messages] || messages.expired;
  
  // Limpiar cualquier token residual
  useEffect(() => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    localStorage.removeItem('permisos');
  }, []);

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-br from-background via-muted/20 to-muted/10 p-4">
      <Card className="w-full max-w-md border-border/40 shadow-lg">
        <CardHeader className="text-center space-y-4">
          <div className="mx-auto w-16 h-16 rounded-full bg-orange-100 dark:bg-orange-900 flex items-center justify-center">
            <Icon className="h-8 w-8 text-orange-600 dark:text-orange-300" />
          </div>
          <div>
            <CardTitle className="text-2xl">{title}</CardTitle>
            <CardDescription className="mt-2 text-base">
              {description}
            </CardDescription>
          </div>
        </CardHeader>
        
        <CardContent className="space-y-4">
          <div className="bg-muted/50 rounded-lg p-4 text-sm text-muted-foreground">
            <p className="font-medium text-foreground mb-1">¿Por qué sucede esto?</p>
            <ul className="space-y-1 list-disc list-inside">
              <li>Por seguridad, las sesiones expiran después de 8 horas</li>
              <li>También pueden expirar si no hay actividad prolongada</li>
              <li>O si inicias sesión desde otro dispositivo</li>
            </ul>
          </div>
          
          <Button 
            className="w-full" 
            size="lg"
            onClick={() => navigate('/login')}
          >
            <LogIn className="mr-2 h-4 w-4" />
            Iniciar Sesión Nuevamente
          </Button>
        </CardContent>
      </Card>
      
      <p className="mt-6 text-sm text-muted-foreground">
        © {new Date().getFullYear()} Sistema de Facturación
      </p>
    </div>
  );
}
