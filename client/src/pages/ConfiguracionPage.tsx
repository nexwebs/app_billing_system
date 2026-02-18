import { useState } from 'react';
import { Settings, Shield, Building, FileKey, Globe, Mail, Phone, Save, AlertCircle } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { useAuth } from '@/hooks/useAuth';

export function ConfiguracionPage() {
  const { hasPermission, isSuperAdmin } = useAuth();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Datos de empresa (ejemplo)
  const [empresaData, setEmpresaData] = useState({
    razon_social: 'Mi Empresa SAC',
    ruc: '20123456789',
    direccion: 'Av. Principal 123, Lima',
    telefono: '+51 987654321',
    email: 'contacto@miempresa.com',
    website: 'www.miempresa.com',
  });

  // Datos SUNAT (ejemplo)
  const [sunatData, setSunatData] = useState({
    usuario_sol: 'MODDATOS',
    clave_sol: '••••••••',
    endpoint: 'https://e-beta.sunat.gob.pe/ol-ti-itcpfegem-beta/billService',
    certificado: '',
  });

  const handleSaveEmpresa = async () => {
    setLoading(true);
    setError(null);
    setSuccess(null);

    try {
      // Simular guardado
      await new Promise(resolve => setTimeout(resolve, 1000));
      setSuccess('Datos de empresa guardados exitosamente');
    } catch (err) {
      setError('Error al guardar los datos de empresa');
    } finally {
      setLoading(false);
    }
  };

  const handleSaveSunat = async () => {
    setLoading(true);
    setError(null);
    setSuccess(null);

    try {
      // Simular guardado
      await new Promise(resolve => setTimeout(resolve, 1000));
      setSuccess('Configuración SUNAT guardada exitosamente');
    } catch (err) {
      setError('Error al guardar la configuración SUNAT');
    } finally {
      setLoading(false);
    }
  };

  // Verificar permisos
  if (!hasPermission('configuracion', 'R')) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Configuración</h1>
          <p className="text-muted-foreground">
            Administra la configuración de tu empresa y del sistema
          </p>
        </div>
        <Alert>
          <AlertDescription>
            No tienes permisos para acceder a la configuración del sistema.
          </AlertDescription>
        </Alert>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Configuración del Sistema</h1>
        <p className="text-muted-foreground">
          Administra la configuración de tu empresa y parámetros del sistema
        </p>
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {success && (
        <Alert className="bg-green-50 border-green-200 text-green-800">
          <AlertDescription>{success}</AlertDescription>
        </Alert>
      )}

      <Tabs defaultValue="empresa" className="space-y-6">
        <TabsList className="grid w-full grid-cols-1 sm:grid-cols-3">
          <TabsTrigger value="empresa" className="flex items-center gap-2">
            <Building className="h-4 w-4" />
            Empresa
          </TabsTrigger>
          <TabsTrigger value="sunat" className="flex items-center gap-2">
            <FileKey className="h-4 w-4" />
            SUNAT
          </TabsTrigger>
          <TabsTrigger value="sistema" className="flex items-center gap-2">
            <Settings className="h-4 w-4" />
            Sistema
          </TabsTrigger>
        </TabsList>

        {/* Pestaña Empresa */}
        <TabsContent value="empresa" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Building className="h-5 w-5" />
                Información de la Empresa
              </CardTitle>
              <CardDescription>
                Datos fiscales y de contacto de tu empresa
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="razon_social">Razón Social *</Label>
                  <Input
                    id="razon_social"
                    value={empresaData.razon_social}
                    onChange={(e) => setEmpresaData({ ...empresaData, razon_social: e.target.value })}
                    placeholder="Tu Empresa S.A.C."
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="ruc">RUC *</Label>
                  <Input
                    id="ruc"
                    value={empresaData.ruc}
                    onChange={(e) => setEmpresaData({ ...empresaData, ruc: e.target.value })}
                    placeholder="20123456789"
                  />
                </div>

                <div className="space-y-2 md:col-span-2">
                  <Label htmlFor="direccion">Dirección Fiscal *</Label>
                  <Input
                    id="direccion"
                    value={empresaData.direccion}
                    onChange={(e) => setEmpresaData({ ...empresaData, direccion: e.target.value })}
                    placeholder="Av. Principal 123, Lima"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="telefono">Teléfono</Label>
                  <div className="flex">
                    <span className="inline-flex items-center px-3 rounded-l-md border border-r-0 border-input bg-muted text-muted-foreground text-sm">
                      <Phone className="h-4 w-4" />
                    </span>
                    <Input
                      id="telefono"
                      value={empresaData.telefono}
                      onChange={(e) => setEmpresaData({ ...empresaData, telefono: e.target.value })}
                      className="rounded-l-none"
                      placeholder="+51 987654321"
                    />
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="email">Email</Label>
                  <div className="flex">
                    <span className="inline-flex items-center px-3 rounded-l-md border border-r-0 border-input bg-muted text-muted-foreground text-sm">
                      <Mail className="h-4 w-4" />
                    </span>
                    <Input
                      id="email"
                      type="email"
                      value={empresaData.email}
                      onChange={(e) => setEmpresaData({ ...empresaData, email: e.target.value })}
                      className="rounded-l-none"
                      placeholder="contacto@empresa.com"
                    />
                  </div>
                </div>

                <div className="space-y-2 md:col-span-2">
                  <Label htmlFor="website">Sitio Web</Label>
                  <div className="flex">
                    <span className="inline-flex items-center px-3 rounded-l-md border border-r-0 border-input bg-muted text-muted-foreground text-sm">
                      <Globe className="h-4 w-4" />
                    </span>
                    <Input
                      id="website"
                      value={empresaData.website}
                      onChange={(e) => setEmpresaData({ ...empresaData, website: e.target.value })}
                      className="rounded-l-none"
                      placeholder="www.empresa.com"
                    />
                  </div>
                </div>
              </div>

              <div className="flex justify-end">
                <Button onClick={handleSaveEmpresa} disabled={loading || !hasPermission('configuracion', 'W')}>
                  {loading ? (
                    <>
                      <div className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent mr-2" />
                      Guardando...
                    </>
                  ) : (
                    <>
                      <Save className="h-4 w-4 mr-2" />
                      Guardar Cambios
                    </>
                  )}
                </Button>
              </div>
            </CardContent>
          </Card>

          {isSuperAdmin && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Shield className="h-5 w-5" />
                  Configuración Avanzada
                </CardTitle>
                <CardDescription>
                  Parámetros del sistema (solo Super Administrador)
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                 <div className="space-y-2">
                   <Label htmlFor="api_url">URL de la API</Label>
                   <Input
                     id="api_url"
                     defaultValue={import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'}
                     placeholder="URL del backend"
                     readOnly
                   />
                   <p className="text-xs text-muted-foreground">
                     Configurado en variable de entorno VITE_API_URL
                   </p>
                 </div>
                <div className="space-y-2">
                  <Label htmlFor="timezone">Zona Horaria</Label>
                  <Input
                    id="timezone"
                    defaultValue="America/Lima"
                    placeholder="Zona horaria del sistema"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="currency">Moneda</Label>
                  <Input
                    id="currency"
                    defaultValue="PEN"
                    placeholder="Código de moneda"
                  />
                </div>
                <Button variant="outline" disabled={!hasPermission('configuracion', 'W')}>
                  Guardar Configuración Avanzada
                </Button>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Pestaña SUNAT */}
        <TabsContent value="sunat" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileKey className="h-5 w-5" />
                Configuración SUNAT
              </CardTitle>
              <CardDescription>
                Credenciales y parámetros para facturación electrónica
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <Alert>
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>
                  Esta configuración es crítica para la facturación electrónica. 
                  Asegúrate de que los datos sean correctos.
                </AlertDescription>
              </Alert>

              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="usuario_sol">Usuario SOL *</Label>
                  <Input
                    id="usuario_sol"
                    value={sunatData.usuario_sol}
                    onChange={(e) => setSunatData({ ...sunatData, usuario_sol: e.target.value })}
                    placeholder="MODDATOS"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="clave_sol">Clave SOL *</Label>
                  <Input
                    id="clave_sol"
                    type="password"
                    value={sunatData.clave_sol}
                    onChange={(e) => setSunatData({ ...sunatData, clave_sol: e.target.value })}
                    placeholder="••••••••"
                  />
                </div>

                <div className="space-y-2 md:col-span-2">
                  <Label htmlFor="endpoint">Endpoint SUNAT *</Label>
                  <Input
                    id="endpoint"
                    value={sunatData.endpoint}
                    onChange={(e) => setSunatData({ ...sunatData, endpoint: e.target.value })}
                    placeholder="https://e-beta.sunat.gob.pe/ol-ti-itcpfegem-beta/billService"
                  />
                  <p className="text-xs text-muted-foreground">
                    URL del servicio web de SUNAT
                  </p>
                </div>

                <div className="space-y-2 md:col-span-2">
                  <Label htmlFor="certificado">Certificado Digital (.pfx/.p12)</Label>
                  <div className="flex items-center gap-4">
                    <Input
                      id="certificado"
                      type="file"
                      accept=".pfx,.p12"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) {
                          setSunatData({ ...sunatData, certificado: file.name });
                        }
                      }}
                    />
                    {sunatData.certificado && (
                      <Badge variant="outline">{sunatData.certificado}</Badge>
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground">
                    Certificado digital emitido por SUNAT
                  </p>
                </div>
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <h4 className="font-medium">Estado de Conexión</h4>
                  <div className="flex items-center gap-2 mt-1">
                    <div className="h-2 w-2 rounded-full bg-green-500 animate-pulse" />
                    <span className="text-sm text-muted-foreground">Conectado a SUNAT</span>
                  </div>
                </div>
                <Button onClick={handleSaveSunat} disabled={loading || !hasPermission('configuracion', 'W')}>
                  {loading ? (
                    <>
                      <div className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent mr-2" />
                      Guardando...
                    </>
                  ) : (
                    <>
                      <Save className="h-4 w-4 mr-2" />
                      Guardar Configuración SUNAT
                    </>
                  )}
                </Button>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Prueba de Conexión</CardTitle>
              <CardDescription>
                Verifica que la conexión con SUNAT funcione correctamente
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between p-4 rounded-lg border">
                <div>
                  <h4 className="font-medium">Conexión al Servicio</h4>
                  <p className="text-sm text-muted-foreground">
                    Verifica conectividad con los servidores de SUNAT
                  </p>
                </div>
                <Button variant="outline" size="sm">
                  Probar Conexión
                </Button>
              </div>

              <div className="flex items-center justify-between p-4 rounded-lg border">
                <div>
                  <h4 className="font-medium">Validación de Credenciales</h4>
                  <p className="text-sm text-muted-foreground">
                    Verifica que el usuario y clave SOL sean correctos
                  </p>
                </div>
                <Button variant="outline" size="sm">
                  Validar Credenciales
                </Button>
              </div>

              <div className="flex items-center justify-between p-4 rounded-lg border">
                <div>
                  <h4 className="font-medium">Certificado Digital</h4>
                  <p className="text-sm text-muted-foreground">
                    Verifica que el certificado sea válido y no esté vencido
                  </p>
                </div>
                <Button variant="outline" size="sm">
                  Verificar Certificado
                </Button>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Pestaña Sistema */}
        <TabsContent value="sistema" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Settings className="h-5 w-5" />
                Configuración del Sistema
              </CardTitle>
              <CardDescription>
                Parámetros generales y preferencias del sistema
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="factura_serie">Serie por Defecto Facturas</Label>
                  <Input
                    id="factura_serie"
                    defaultValue="F001"
                    placeholder="Serie para facturas"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="boleta_serie">Serie por Defecto Boletas</Label>
                  <Input
                    id="boleta_serie"
                    defaultValue="B001"
                    placeholder="Serie para boletas"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="nota_credito_serie">Serie por Defecto Notas de Crédito</Label>
                  <Input
                    id="nota_credito_serie"
                    defaultValue="FC01"
                    placeholder="Serie para notas de crédito"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="nota_debito_serie">Serie por Defecto Notas de Débito</Label>
                  <Input
                    id="nota_debito_serie"
                    defaultValue="FD01"
                    placeholder="Serie para notas de débito"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="igv">Porcentaje IGV (%)</Label>
                  <Input
                    id="igv"
                    type="number"
                    defaultValue="18"
                    placeholder="Porcentaje de IGV"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="retencion">Porcentaje Retención (%)</Label>
                  <Input
                    id="retencion"
                    type="number"
                    defaultValue="3"
                    placeholder="Porcentaje de retención"
                  />
                </div>

                <div className="space-y-2 md:col-span-2">
                  <Label htmlFor="correo_notificaciones">Correo para Notificaciones</Label>
                  <Input
                    id="correo_notificaciones"
                    type="email"
                    defaultValue="notificaciones@empresa.com"
                    placeholder="Correo para notificaciones del sistema"
                  />
                </div>
              </div>

              <div className="space-y-4">
                <h4 className="font-medium">Opciones Adicionales</h4>
                <div className="space-y-3">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input type="checkbox" className="h-4 w-4 rounded border-gray-300" defaultChecked />
                    <span className="text-sm">Enviar notificaciones por email</span>
                  </label>
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input type="checkbox" className="h-4 w-4 rounded border-gray-300" defaultChecked />
                    <span className="text-sm">Generar backup automático diario</span>
                  </label>
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input type="checkbox" className="h-4 w-4 rounded border-gray-300" />
                    <span className="text-sm">Modo de mantenimiento</span>
                  </label>
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input type="checkbox" className="h-4 w-4 rounded border-gray-300" defaultChecked />
                    <span className="text-sm">Validación automática de RUC</span>
                  </label>
                </div>
              </div>

              <div className="flex justify-end">
                <Button disabled={!hasPermission('configuracion', 'W')}>
                  <Save className="h-4 w-4 mr-2" />
                  Guardar Configuración del Sistema
                </Button>
              </div>
            </CardContent>
          </Card>

          {isSuperAdmin && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Shield className="h-5 w-5" />
                  Seguridad y Auditoría
                </CardTitle>
                <CardDescription>
                  Configuración de seguridad y registro de auditoría
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="session_timeout">Tiempo de Sesión (minutos)</Label>
                  <Input
                    id="session_timeout"
                    type="number"
                    defaultValue="30"
                    placeholder="Tiempo de inactividad antes de cerrar sesión"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="max_login_attempts">Intentos Máximos de Login</Label>
                  <Input
                    id="max_login_attempts"
                    type="number"
                    defaultValue="3"
                    placeholder="Intentos antes de bloquear usuario"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="password_expiry">Expiración de Contraseña (días)</Label>
                  <Input
                    id="password_expiry"
                    type="number"
                    defaultValue="90"
                    placeholder="Días antes de requerir cambio de contraseña"
                  />
                </div>
                <Button variant="outline" disabled={!hasPermission('configuracion', 'W')}>
                  Guardar Configuración de Seguridad
                </Button>
              </CardContent>
            </Card>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}