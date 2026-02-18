import { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet';
import { Search, Building, Plus, Edit, Trash2, Eye, Save, X } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { empresasApi } from '@/lib/api';
import { toast } from '@/lib/toast';

interface Empresa {
  id: string;
  ruc: string;
  razon_social: string;
  nombre_comercial: string;
  direccion_fiscal: string;
  telefono: string;
  email: string;
  activo: boolean;
  created_at: string;
}

interface EmpresaFormData {
  ruc: string;
  razon_social: string;
  nombre_comercial: string;
  direccion_fiscal: string;
  ubigeo: string;
  departamento: string;
  provincia: string;
  distrito: string;
  telefono: string;
  email: string;
  web: string;
  usuario_sol: string;
  clave_sol: string;
  regimen_sunat: string;
  representante_legal: string;
}

const initialFormData: EmpresaFormData = {
  ruc: '',
  razon_social: '',
  nombre_comercial: '',
  direccion_fiscal: '',
  ubigeo: '',
  departamento: '',
  provincia: '',
  distrito: '',
  telefono: '',
  email: '',
  web: '',
  usuario_sol: '',
  clave_sol: '',
  regimen_sunat: 'GENERAL',
  representante_legal: '',
};

export function EmpresasPage() {
  const { token, hasPermission } = useAuth();
  const [empresas, setEmpresas] = useState<Empresa[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [formData, setFormData] = useState<EmpresaFormData>(initialFormData);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const limit = 10;

  useEffect(() => {
    fetchEmpresas();
  }, [page, search]);

  const fetchEmpresas = async () => {
    if (!token) return;
    
    try {
      setLoading(true);
      const response = await empresasApi.listarEmpresas(token, page, limit, search);
      setEmpresas(response.items || []);
      setTotal(response.total || 0);
    } catch (error: any) {
      console.error('Error fetching empresas:', error);
      toast.error('Error al cargar empresas: ' + (error.message || 'Error desconocido'));
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchEmpresas();
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;

    // Validaciones básicas
    if (!formData.ruc || formData.ruc.length !== 11) {
      toast.error('El RUC debe tener 11 dígitos');
      return;
    }
    if (!formData.razon_social) {
      toast.error('La razón social es obligatoria');
      return;
    }

    try {
      setIsSubmitting(true);
      await empresasApi.crearEmpresa(token, formData);
      toast.success('Empresa creada exitosamente');
      setFormData(initialFormData);
      setIsCreateModalOpen(false);
      fetchEmpresas();
    } catch (error: any) {
      console.error('Error creating empresa:', error);
      toast.error('Error al crear empresa: ' + (error.message || 'Error desconocido'));
    } finally {
      setIsSubmitting(false);
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('es-PE', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric'
    });
  };

  const canCreate = hasPermission('empresas', 'W') || hasPermission('all', 'W');

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Gestión de Empresas</h1>
          <p className="text-muted-foreground">
            Administración de empresas del sistema
          </p>
        </div>
        {canCreate && (
          <Sheet open={isCreateModalOpen} onOpenChange={setIsCreateModalOpen}>
            <SheetTrigger asChild>
              <Button className="flex items-center gap-2">
                <Plus className="h-4 w-4" />
                Nueva Empresa
              </Button>
            </SheetTrigger>
            <SheetContent side="right" className="w-full sm:max-w-lg overflow-y-auto">
              <SheetHeader>
                <SheetTitle>Crear Nueva Empresa</SheetTitle>
                <SheetDescription>
                  Complete los datos de la empresa. Los campos marcados con * son obligatorios.
                </SheetDescription>
              </SheetHeader>
              <form onSubmit={handleSubmit} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="ruc">RUC *</Label>
                    <Input
                      id="ruc"
                      name="ruc"
                      value={formData.ruc}
                      onChange={handleInputChange}
                      placeholder="20123456789"
                      maxLength={11}
                      required
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="razon_social">Razón Social *</Label>
                    <Input
                      id="razon_social"
                      name="razon_social"
                      value={formData.razon_social}
                      onChange={handleInputChange}
                      placeholder="EMPRESA S.A.C."
                      required
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="nombre_comercial">Nombre Comercial</Label>
                    <Input
                      id="nombre_comercial"
                      name="nombre_comercial"
                      value={formData.nombre_comercial}
                      onChange={handleInputChange}
                      placeholder="Mi Empresa"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="representante_legal">Representante Legal</Label>
                    <Input
                      id="representante_legal"
                      name="representante_legal"
                      value={formData.representante_legal}
                      onChange={handleInputChange}
                      placeholder="Juan Pérez"
                    />
                  </div>
                  <div className="space-y-2 md:col-span-2">
                    <Label htmlFor="direccion_fiscal">Dirección Fiscal</Label>
                    <Input
                      id="direccion_fiscal"
                      name="direccion_fiscal"
                      value={formData.direccion_fiscal}
                      onChange={handleInputChange}
                      placeholder="Av. Principal 123"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="departamento">Departamento</Label>
                    <Input
                      id="departamento"
                      name="departamento"
                      value={formData.departamento}
                      onChange={handleInputChange}
                      placeholder="Lima"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="provincia">Provincia</Label>
                    <Input
                      id="provincia"
                      name="provincia"
                      value={formData.provincia}
                      onChange={handleInputChange}
                      placeholder="Lima"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="distrito">Distrito</Label>
                    <Input
                      id="distrito"
                      name="distrito"
                      value={formData.distrito}
                      onChange={handleInputChange}
                      placeholder="Miraflores"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="ubigeo">Ubigeo</Label>
                    <Input
                      id="ubigeo"
                      name="ubigeo"
                      value={formData.ubigeo}
                      onChange={handleInputChange}
                      placeholder="150101"
                      maxLength={6}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="telefono">Teléfono</Label>
                    <Input
                      id="telefono"
                      name="telefono"
                      value={formData.telefono}
                      onChange={handleInputChange}
                      placeholder="01-234-5678"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="email">Email</Label>
                    <Input
                      id="email"
                      name="email"
                      type="email"
                      value={formData.email}
                      onChange={handleInputChange}
                      placeholder="contacto@empresa.com"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="web">Página Web</Label>
                    <Input
                      id="web"
                      name="web"
                      value={formData.web}
                      onChange={handleInputChange}
                      placeholder="www.empresa.com"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="regimen_sunat">Régimen SUNAT</Label>
                    <Input
                      id="regimen_sunat"
                      name="regimen_sunat"
                      value={formData.regimen_sunat}
                      onChange={handleInputChange}
                      placeholder="GENERAL"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="usuario_sol">Usuario SOL</Label>
                    <Input
                      id="usuario_sol"
                      name="usuario_sol"
                      value={formData.usuario_sol}
                      onChange={handleInputChange}
                      placeholder="USUARIO"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="clave_sol">Clave SOL</Label>
                    <Input
                      id="clave_sol"
                      name="clave_sol"
                      type="password"
                      value={formData.clave_sol}
                      onChange={handleInputChange}
                      placeholder="••••••••"
                    />
                  </div>
                </div>
                <SheetFooter className="pt-4">
                  <Button type="button" variant="outline" onClick={() => setIsCreateModalOpen(false)}>
                    <X className="h-4 w-4 mr-2" />
                    Cancelar
                  </Button>
                  <Button type="submit" disabled={isSubmitting}>
                    <Save className="h-4 w-4 mr-2" />
                    {isSubmitting ? 'Guardando...' : 'Guardar Empresa'}
                  </Button>
                </SheetFooter>
              </form>
            </SheetContent>
          </Sheet>
        )}
      </div>

      <Card>
        <CardHeader>
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
            <div>
              <CardTitle>Empresas Registradas</CardTitle>
              <CardDescription>
                Total: {total} empresas • Página {page} de {Math.ceil(total / limit)}
              </CardDescription>
            </div>
            <form onSubmit={handleSearch} className="flex items-center gap-2 w-full sm:w-auto">
              <div className="relative flex-1 sm:flex-initial">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Buscar por RUC o razón social..."
                  className="pl-10"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </div>
              <Button type="submit" variant="secondary">
                Buscar
              </Button>
            </form>
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="text-center py-8">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary mx-auto"></div>
              <p className="mt-2 text-muted-foreground">Cargando empresas...</p>
            </div>
          ) : empresas.length === 0 ? (
            <div className="text-center py-8">
              <Building className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
              <h3 className="text-lg font-medium">No hay empresas registradas</h3>
              <p className="text-muted-foreground mt-1">
                {search ? 'No se encontraron resultados para tu búsqueda' : 'Comienza agregando una nueva empresa'}
              </p>
            </div>
          ) : (
            <div className="rounded-md border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>RUC</TableHead>
                    <TableHead>Razón Social</TableHead>
                    <TableHead>Nombre Comercial</TableHead>
                    <TableHead>Contacto</TableHead>
                    <TableHead>Estado</TableHead>
                    <TableHead>Registro</TableHead>
                    <TableHead className="text-right">Acciones</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {empresas.map((empresa) => (
                    <TableRow key={empresa.id}>
                      <TableCell className="font-mono font-medium">{empresa.ruc}</TableCell>
                      <TableCell className="font-medium">{empresa.razon_social}</TableCell>
                      <TableCell>{empresa.nombre_comercial}</TableCell>
                      <TableCell>
                        <div className="space-y-1">
                          <div className="text-sm">{empresa.email}</div>
                          <div className="text-xs text-muted-foreground">{empresa.telefono}</div>
                        </div>
                      </TableCell>
                      <TableCell>
                        <Badge variant={empresa.activo ? "default" : "secondary"}>
                          {empresa.activo ? 'Activo' : 'Inactivo'}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <div className="text-sm">{formatDate(empresa.created_at)}</div>
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-2">
                          <Button variant="ghost" size="icon">
                            <Eye className="h-4 w-4" />
                          </Button>
                          <Button variant="ghost" size="icon">
                            <Edit className="h-4 w-4" />
                          </Button>
                          <Button variant="ghost" size="icon" className="text-destructive">
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}

          {total > limit && (
            <div className="flex items-center justify-between mt-4">
              <div className="text-sm text-muted-foreground">
                Mostrando {(page - 1) * limit + 1} - {Math.min(page * limit, total)} de {total} empresas
              </div>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setPage(p => Math.max(1, p - 1))}
                  disabled={page === 1}
                >
                  Anterior
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setPage(p => p + 1)}
                  disabled={page * limit >= total}
                >
                  Siguiente
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export default EmpresasPage;
