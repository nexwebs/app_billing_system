import { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet';
import { 
  Wallet, 
  Plus, 
  ArrowUpCircle, 
  ArrowDownCircle, 
  Eye, 
  Lock, 
  Unlock,
  Save,
  X,
  RefreshCw,
  DollarSign,
  TrendingUp,
  TrendingDown,
  Calendar,
  Calculator,
  CheckCircle,
  Archive,
  ArchiveRestore,
  AlertCircle
} from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { toast } from '@/lib/toast';

interface Caja {
  id: number;
  codigo: string;
  nombre: string;
  estado: 'CERRADA' | 'ABIERTA';
  saldo_actual: number;
  saldo_inicial: number;
  total_ingresos: number;
  total_egresos: number;
  moneda: string;
  sucursal_id?: number;
  cuenta_contable?: string;
  cuenta_contable_nombre?: string;
  activo?: boolean;
  archivada?: boolean;
}

interface PlanCuenta {
  id: number;
  codigo: string;
  nombre: string;
  es_transaccional: boolean;
  tipo_cuenta: string;
}

interface MovimientoCaja {
  id: number;
  tipo_movimiento: 'INGRESO' | 'EGRESO' | 'APERTURA' | 'CIERRE';
  concepto: string;
  monto: number;
  fecha: string;
  saldo_actual: number;
  categoria_movimiento?: string;
  venta_id?: number;
  compra_id?: number;
}

interface CashFlowData {
  fecha: string;
  ingresos: number;
  egresos: number;
}

interface CajaFormData {
  codigo: string;
  nombre: string;
  moneda: string;
  sucursal_id: number;
  saldo_inicial: number;
  cuenta_contable: string;
}

interface MovimientoFormData {
  tipo_movimiento: 'INGRESO' | 'EGRESO';
  concepto: string;
  monto: number;
}

interface ArqueoFormData {
  billetes_200: number;
  billetes_100: number;
  billetes_50: number;
  billetes_20: number;
  monedas_10: number;
  monedas_5: number;
  monedas_1: number;
  monedas_050: number;
  monedas_020: number;
  monedas_010: number;
  observaciones: string;
}

const initialCajaForm: CajaFormData = {
  codigo: '',
  nombre: '',
  moneda: 'PEN',
  sucursal_id: 1,
  saldo_inicial: 0,
  cuenta_contable: '',
};

const initialMovimientoForm: MovimientoFormData = {
  tipo_movimiento: 'INGRESO',
  concepto: '',
  monto: 0,
};

const initialArqueoForm: ArqueoFormData = {
  billetes_200: 0,
  billetes_100: 0,
  billetes_50: 0,
  billetes_20: 0,
  monedas_10: 0,
  monedas_5: 0,
  monedas_1: 0,
  monedas_050: 0,
  monedas_020: 0,
  monedas_010: 0,
  observaciones: '',
};

const MONEDA_SYMBOL = 'S/';

export function CajaPage() {
  const { token, user, hasPermission } = useAuth();
  const [cajas, setCajas] = useState<Caja[]>([]);
  const [movimientos, setMovimientos] = useState<MovimientoCaja[]>([]);
  const [cashFlowData, setCashFlowData] = useState<CashFlowData[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedCaja, setSelectedCaja] = useState<Caja | null>(null);
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [isMovimientoModalOpen, setIsMovimientoModalOpen] = useState(false);
  const [isMovimientosSheetOpen, setIsMovimientosSheetOpen] = useState(false);
  const [isArqueoModalOpen, setIsArqueoModalOpen] = useState(false);
  const [isCashFlowOpen, setIsCashFlowOpen] = useState(false);
  const [cajaForm, setCajaForm] = useState<CajaFormData>(initialCajaForm);
  const [movimientoForm, setMovimientoForm] = useState<MovimientoFormData>(initialMovimientoForm);
  const [arqueoForm, setArqueoForm] = useState<ArqueoFormData>(initialArqueoForm);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [fechaFiltro, setFechaFiltro] = useState<string>(new Date().toISOString().split('T')[0]);
  const [cuentasContables, setCuentasContables] = useState<PlanCuenta[]>([]);
  const [mostrarArchivadas, setMostrarArchivadas] = useState(false);

  const canWrite = hasPermission('cajas', 'W') || hasPermission('all', 'W');

  useEffect(() => {
    fetchCajas();
    fetchCashFlow();
    fetchCuentasContables();
  }, [token, mostrarArchivadas]);

  const fetchCuentasContables = async () => {
    if (!token) return;

    try {
      const response = await fetch('http://localhost:8000/api/v1/plan-cuentas?es_transaccional=true', {
        headers: { 'Authorization': `Bearer ${token}` }
      });

      if (!response.ok) throw new Error('Error al cargar cuentas contables');

      const data = await response.json();
      setCuentasContables(data.items || data || []);
    } catch (error: any) {
      console.error('Error:', error);
    }
  };

  const fetchCajas = async () => {
    if (!token) return;
    
    try {
      setLoading(true);
      const url = `http://localhost:8000/api/v1/cajas?incluir_archivadas=${mostrarArchivadas}`;
      const response = await fetch(url, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (!response.ok) throw new Error('Error al cargar cajas');
      
      const data = await response.json();
      setCajas(data.items || []);
    } catch (error: any) {
      console.error('Error:', error);
      toast.error('Error al cargar cajas: ' + error.message);
    } finally {
      setLoading(false);
    }
  };

  const fetchMovimientos = async (cajaId: number, fecha?: string) => {
    if (!token) return;
    
    try {
      let url = `http://localhost:8000/api/v1/cajas/${cajaId}/movimientos`;
      if (fecha) {
        url += `?fecha=${fecha}`;
      }
      
      const response = await fetch(url, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (!response.ok) throw new Error('Error al cargar movimientos');
      
      const data = await response.json();
      setMovimientos(data.items || []);
    } catch (error: any) {
      console.error('Error:', error);
      toast.error('Error al cargar movimientos: ' + error.message);
    }
  };

  const fetchCashFlow = async () => {
    if (!token) return;
    
    try {
      const response = await fetch('http://localhost:8000/api/v1/cajas/estado-diario', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (!response.ok) throw new Error('Error al cargar cash flow');
      
      const data = await response.json();
      setCashFlowData(data.items || []);
    } catch (error: any) {
      console.error('Error:', error);
      // No mostrar error, esta funcionalidad puede no estar implementada
    }
  };

  const handleCreateCaja = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;

    if (!cajaForm.codigo || !cajaForm.nombre) {
      toast.error('Código y nombre son obligatorios');
      return;
    }

    if (!cajaForm.cuenta_contable) {
      toast.error('Debe seleccionar una cuenta contable');
      return;
    }

    try {
      setIsSubmitting(true);
      const response = await fetch('http://localhost:8000/api/v1/cajas', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          ...cajaForm,
          empresa_id: user?.empresa_id
        })
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Error al crear caja');
      }

      toast.success('Caja creada exitosamente');
      setCajaForm(initialCajaForm);
      setIsCreateModalOpen(false);
      fetchCajas();
    } catch (error: any) {
      toast.error('Error: ' + error.message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleAperturarCaja = async (cajaId: number) => {
    if (!token) return;
    
    try {
      const response = await fetch(`http://localhost:8000/api/v1/cajas/${cajaId}/aperturar`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
      });

      if (!response.ok) throw new Error('Error al aperturar caja');

      toast.success('Caja aperturada correctamente');
      fetchCajas();
    } catch (error: any) {
      toast.error('Error: ' + error.message);
    }
  };

  const handleCerrarCaja = async (caja: Caja) => {
    if (!token) return;

    let mensaje = '¿Está seguro de cerrar la caja?';
    if (caja.saldo_actual > 0) {
      mensaje = `⚠️ ADVERTENCIA: La caja tiene saldo de ${caja.moneda} ${caja.saldo_actual.toFixed(2)}.\n\n¿Está seguro de cerrarla? El saldo se mantendrá.`;
    }
    
    if (!confirm(mensaje)) return;

    try {
      const response = await fetch(`http://localhost:8000/api/v1/cajas/${caja.id}/cerrar`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
      });

      if (!response.ok) throw new Error('Error al cerrar caja');

      toast.success('Caja cerrada correctamente');
      fetchCajas();
    } catch (error: any) {
      toast.error('Error: ' + error.message);
    }
  };

  const handleArchivarCaja = async (caja: Caja) => {
    if (!token) return;

    if (!confirm(`¿Está seguro de archivar la caja "${caja.nombre}"?\n\nLas transacciones históricas se mantendrán, pero la caja no aparecerá en la lista principal.`)) return;

    try {
      const response = await fetch(`http://localhost:8000/api/v1/cajas/${caja.id}/archivar`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Error al archivar caja');
      }

      toast.success('Caja archivada correctamente');
      fetchCajas();
    } catch (error: any) {
      toast.error('Error: ' + error.message);
    }
  };

  const handleDesarchivarCaja = async (caja: Caja) => {
    if (!token) return;

    if (!confirm(`¿Está seguro de restaurar la caja "${caja.nombre}"?`)) return;

    try {
      const response = await fetch(`http://localhost:8000/api/v1/cajas/${caja.id}/desarchivar`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Error al restaurar caja');
      }

      toast.success('Caja restaurada correctamente');
      fetchCajas();
    } catch (error: any) {
      toast.error('Error: ' + error.message);
    }
  };

  const handleRegistrarMovimiento = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !selectedCaja) return;

    if (!movimientoForm.concepto || movimientoForm.monto <= 0) {
      toast.error('Concepto y monto son obligatorios');
      return;
    }

    try {
      setIsSubmitting(true);
      const response = await fetch(`http://localhost:8000/api/v1/cajas/${selectedCaja.id}/movimientos`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(movimientoForm)
      });

      if (!response.ok) throw new Error('Error al registrar movimiento');

      toast.success('Movimiento registrado correctamente');
      setMovimientoForm(initialMovimientoForm);
      setIsMovimientoModalOpen(false);
      fetchCajas();
      if (selectedCaja) {
        fetchMovimientos(selectedCaja.id, fechaFiltro);
      }
    } catch (error: any) {
      toast.error('Error: ' + error.message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleArqueo = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !selectedCaja) return;

    const totalFisico = calcularTotalArqueo();
    
    try {
      setIsSubmitting(true);
      const response = await fetch(`http://localhost:8000/api/v1/cajas/${selectedCaja.id}/arqueo`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          ...arqueoForm,
          dinero_fisico: totalFisico,
          saldo_sistema: selectedCaja.saldo_actual,
          diferencia: totalFisico - selectedCaja.saldo_actual
        })
      });

      if (!response.ok) throw new Error('Error al registrar arqueo');

      toast.success('Arqueo registrado correctamente');
      setArqueoForm(initialArqueoForm);
      setIsArqueoModalOpen(false);
    } catch (error: any) {
      toast.error('Error: ' + error.message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const calcularTotalArqueo = () => {
    return (
      arqueoForm.billetes_200 * 200 +
      arqueoForm.billetes_100 * 100 +
      arqueoForm.billetes_50 * 50 +
      arqueoForm.billetes_20 * 20 +
      arqueoForm.monedas_10 * 10 +
      arqueoForm.monedas_5 * 5 +
      arqueoForm.monedas_1 * 1 +
      arqueoForm.monedas_050 * 0.5 +
      arqueoForm.monedas_020 * 0.2 +
      arqueoForm.monedas_010 * 0.1
    );
  };

  const verMovimientos = (caja: Caja) => {
    setSelectedCaja(caja);
    fetchMovimientos(caja.id, fechaFiltro);
    setIsMovimientosSheetOpen(true);
  };

  const filtrarPorFecha = () => {
    if (selectedCaja) {
      fetchMovimientos(selectedCaja.id, fechaFiltro);
    }
  };

  const totalIngresos = movimientos
    .filter(m => m.tipo_movimiento === 'INGRESO')
    .reduce((sum, m) => sum + m.monto, 0);

  const totalEgresos = movimientos
    .filter(m => m.tipo_movimiento === 'EGRESO')
    .reduce((sum, m) => sum + m.monto, 0);

  const maxCashFlow = Math.max(
    ...cashFlowData.map(d => Math.max(d.ingresos, d.egresos)),
    1
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
            <Wallet className="h-8 w-8" />
            Caja y Bancos
          </h1>
          <p className="text-muted-foreground mt-1">
            Gestión de flujo de efectivo y movimientos
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => setIsCashFlowOpen(true)}>
            <TrendingUp className="h-4 w-4 mr-2" />
            Cash Flow
          </Button>
          {canWrite && (
            <Sheet open={isCreateModalOpen} onOpenChange={setIsCreateModalOpen}>
              <SheetTrigger asChild>
                <Button className="flex items-center gap-2">
                  <Plus className="h-4 w-4" />
                  Nueva Caja
                </Button>
              </SheetTrigger>
              <SheetContent side="right" className="w-full sm:max-w-md overflow-y-auto">
                <SheetHeader>
                  <SheetTitle>Crear Nueva Caja</SheetTitle>
                  <SheetDescription>
                    Configure una nueva caja para la empresa
                  </SheetDescription>
                </SheetHeader>
                <form onSubmit={handleCreateCaja} className="space-y-4 py-4">
                  <div className="space-y-2">
                    <Label htmlFor="codigo">Código *</Label>
                    <Input
                      id="codigo"
                      value={cajaForm.codigo}
                      onChange={(e) => setCajaForm({...cajaForm, codigo: e.target.value.toUpperCase()})}
                      placeholder="CAJA-001"
                      required
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="nombre">Nombre *</Label>
                    <Input
                      id="nombre"
                      value={cajaForm.nombre}
                      onChange={(e) => setCajaForm({...cajaForm, nombre: e.target.value})}
                      placeholder="Caja Principal"
                      required
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="moneda">Moneda</Label>
                    <select
                      className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                      value={cajaForm.moneda}
                      onChange={(e) => setCajaForm({...cajaForm, moneda: e.target.value})}
                    >
                      <option value="PEN">PEN - Soles</option>
                      <option value="USD">USD - Dólares</option>
                      <option value="EUR">EUR - Euros</option>
                    </select>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="saldo_inicial">Saldo Inicial</Label>
                    <Input
                      id="saldo_inicial"
                      type="number"
                      step="0.01"
                      value={cajaForm.saldo_inicial}
                      onChange={(e) => setCajaForm({...cajaForm, saldo_inicial: parseFloat(e.target.value) || 0})}
                      placeholder="0.00"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="cuenta_contable">Cuenta Contable *</Label>
                    <select
                      id="cuenta_contable"
                      className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                      value={cajaForm.cuenta_contable}
                      onChange={(e) => setCajaForm({...cajaForm, cuenta_contable: e.target.value})}
                      required
                    >
                      <option value="">Seleccione una cuenta contable</option>
                      {cuentasContables.map((cuenta) => (
                        <option key={cuenta.id} value={cuenta.codigo}>
                          {cuenta.codigo} - {cuenta.nombre}
                        </option>
                      ))}
                    </select>
                  </div>
                  <SheetFooter className="pt-4">
                    <Button type="button" variant="outline" onClick={() => setIsCreateModalOpen(false)}>
                      <X className="h-4 w-4 mr-2" />
                      Cancelar
                    </Button>
                    <Button type="submit" disabled={isSubmitting}>
                      <Save className="h-4 w-4 mr-2" />
                      {isSubmitting ? 'Guardando...' : 'Crear Caja'}
                    </Button>
                  </SheetFooter>
                </form>
              </SheetContent>
            </Sheet>
          )}
        </div>
      </div>

      {/* Resumen */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Cajas</CardTitle>
            <Wallet className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{cajas.length}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Cajas Abiertas</CardTitle>
            <Unlock className="h-4 w-4 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">
              {cajas.filter(c => c.estado === 'ABIERTA').length}
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Cajas Cerradas</CardTitle>
            <Lock className="h-4 w-4 text-red-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-600">
              {cajas.filter(c => c.estado === 'CERRADA').length}
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Saldo Total</CardTitle>
            <DollarSign className="h-4 w-4 text-blue-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-blue-600">
              {MONEDA_SYMBOL} {cajas.reduce((sum, c) => sum + c.saldo_actual, 0).toFixed(2)}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Lista de Cajas */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <CardTitle>Cajas Registradas</CardTitle>
            <CardDescription>Gestione sus cajas y sus movimientos</CardDescription>
          </div>
          <div className="flex items-center gap-2">
            <label className="flex items-center gap-2 text-sm cursor-pointer">
              <input
                type="checkbox"
                checked={mostrarArchivadas}
                onChange={(e) => setMostrarArchivadas(e.target.checked)}
                className="rounded border-gray-300"
              />
              <span className="text-muted-foreground">Mostrar archivadas</span>
            </label>
            <Button variant="outline" size="sm" onClick={fetchCajas}>
              <RefreshCw className="h-4 w-4 mr-2" />
              Actualizar
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="text-center py-8">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary mx-auto"></div>
              <p className="mt-2 text-muted-foreground">Cargando cajas...</p>
            </div>
          ) : cajas.length === 0 ? (
            <div className="text-center py-8">
              <Wallet className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
              <h3 className="text-lg font-medium">No hay cajas registradas</h3>
              <p className="text-muted-foreground mt-1">Cree una nueva caja para comenzar</p>
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {cajas.map((caja) => (
                <Card 
                  key={caja.id} 
                  className={`${caja.estado === 'ABIERTA' ? 'border-green-500' : 'border-red-200'} ${caja.archivada ? 'opacity-60 bg-gray-50' : ''}`}
                >
                  <CardHeader className="pb-3">
                    <div className="flex justify-between items-start">
                      <div>
                        <CardTitle className="text-lg flex items-center gap-2">
                          {caja.nombre}
                          {caja.archivada && (
                            <Badge variant="outline" className="text-xs">Archivada</Badge>
                          )}
                        </CardTitle>
                        <CardDescription>{caja.codigo}</CardDescription>
                      </div>
                      <Badge variant={caja.estado === 'ABIERTA' ? 'default' : 'secondary'}>
                        {caja.estado === 'ABIERTA' ? 'Abierta' : 'Cerrada'}
                      </Badge>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    {/* Saldo de Apertura - Destacado */}
                    <div className="bg-blue-50 border border-blue-200 p-3 rounded-lg">
                      <div className="flex items-center gap-2 mb-1">
                        <Unlock className="h-4 w-4 text-blue-600" />
                        <span className="text-sm font-medium text-blue-800">Apertura de Caja</span>
                      </div>
                      <p className="text-2xl font-bold text-blue-900">
                        {caja.moneda} {(caja.saldo_inicial || 0).toFixed(2)}
                      </p>
                      <p className="text-xs text-blue-600 mt-1">
                        Monto con el que se aperturó esta caja
                      </p>
                    </div>

                    <div className="flex items-center gap-2">
                      <DollarSign className="h-5 w-5 text-muted-foreground" />
                      <div>
                        <p className="text-sm text-muted-foreground">Saldo Actual</p>
                        <p className="text-2xl font-bold">
                          {caja.moneda} {caja.saldo_actual.toFixed(2)}
                        </p>
                      </div>
                    </div>

                    {/* Información de Apertura */}
                    <div className="bg-slate-50 p-3 rounded-lg space-y-2">
                      {caja.total_ingresos !== undefined && (
                        <div className="flex justify-between items-center">
                          <span className="text-sm text-green-600">+ Ingresos:</span>
                          <span className="font-medium text-green-600">
                            +{caja.moneda} {caja.total_ingresos.toFixed(2)}
                          </span>
                        </div>
                      )}
                      
                      {caja.total_egresos !== undefined && (
                        <div className="flex justify-between items-center">
                          <span className="text-sm text-red-600">- Egresos:</span>
                          <span className="font-medium text-red-600">
                            -{caja.moneda} {caja.total_egresos.toFixed(2)}
                          </span>
                        </div>
                      )}
                      
                      <div className="border-t pt-2 mt-2">
                        <div className="flex justify-between items-center">
                          <span className="text-sm font-medium">Variación desde apertura:</span>
                          <span className={`font-bold ${(caja.saldo_actual - (caja.saldo_inicial || 0)) >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                            {(caja.saldo_actual - (caja.saldo_inicial || 0)) >= 0 ? '+' : ''}
                            {caja.moneda} {(caja.saldo_actual - (caja.saldo_inicial || 0)).toFixed(2)}
                          </span>
                        </div>
                      </div>
                    </div>

                    {caja.cuenta_contable && (
                      <div className="text-sm">
                        <p className="text-muted-foreground">Cuenta Contable:</p>
                        <p className="font-medium">{caja.cuenta_contable} - {caja.cuenta_contable_nombre || 'N/A'}</p>
                      </div>
                    )}

                    {/* Advertencia de inconsistencia */}
                    {caja.estado === 'CERRADA' && caja.saldo_actual > 0 && (
                      <Alert variant="destructive" className="py-2 text-xs">
                        <AlertCircle className="h-4 w-4" />
                        <AlertDescription>
                          Caja cerrada con saldo. Requiere apertura.
                        </AlertDescription>
                      </Alert>
                    )}
                    {caja.estado === 'ABIERTA' && caja.saldo_actual === 0 && (
                      <Alert variant="warning" className="py-2 text-xs">
                        <AlertCircle className="h-4 w-4" />
                        <AlertDescription>
                          Caja abierta sin saldo.
                        </AlertDescription>
                      </Alert>
                    )}

                    <div className="flex gap-2 flex-wrap">
                      <Button 
                        variant="outline" 
                        size="sm" 
                        className="flex-1"
                        onClick={() => verMovimientos(caja)}
                      >
                        <Eye className="h-4 w-4 mr-2" />
                        Ver
                      </Button>
                      
                      {!caja.archivada && canWrite && caja.estado === 'CERRADA' && (
                        <Button 
                          size="sm" 
                          className="flex-1"
                          onClick={() => handleAperturarCaja(caja.id)}
                        >
                          <Unlock className="h-4 w-4 mr-2" />
                          {caja.saldo_actual > 0 ? 'Reabrir' : 'Abrir'}
                        </Button>
                      )}
                      
                      {!caja.archivada && canWrite && caja.estado === 'ABIERTA' && (
                        <>
                          <Button 
                            variant="outline"
                            size="sm"
                            onClick={() => {
                              setSelectedCaja(caja);
                              setIsMovimientoModalOpen(true);
                            }}
                          >
                            <ArrowUpCircle className="h-4 w-4" />
                          </Button>
                          <Button 
                            variant="outline"
                            size="sm"
                            onClick={() => {
                              setSelectedCaja(caja);
                              setIsArqueoModalOpen(true);
                            }}
                          >
                            <Calculator className="h-4 w-4" />
                          </Button>
                          <Button 
                            variant="destructive"
                            size="sm"
                            onClick={() => handleCerrarCaja(caja)}
                          >
                            <Lock className="h-4 w-4 mr-2" />
                            Cerrar
                          </Button>
                        </>
                      )}

                      {/* Botón Archivar/Desarchivar */}
                      {!caja.archivada && canWrite && caja.estado === 'CERRADA' && (
                        <Button 
                          variant="outline"
                          size="sm"
                          className="flex-1 text-orange-600 border-orange-200 hover:bg-orange-50"
                          onClick={() => handleArchivarCaja(caja)}
                        >
                          <Archive className="h-4 w-4 mr-2" />
                          Archivar
                        </Button>
                      )}

                      {caja.archivada && canWrite && (
                        <Button 
                          variant="outline"
                          size="sm"
                          className="flex-1 text-green-600 border-green-200 hover:bg-green-50"
                          onClick={() => handleDesarchivarCaja(caja)}
                        >
                          <ArchiveRestore className="h-4 w-4 mr-2" />
                          Restaurar
                        </Button>
                      )}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Sheet de Movimientos con Filtro por Fecha */}
      <Sheet open={isMovimientosSheetOpen} onOpenChange={setIsMovimientosSheetOpen}>
        <SheetContent side="right" className="w-full sm:max-w-lg overflow-y-auto">
          <SheetHeader>
            <SheetTitle>Movimientos: {selectedCaja?.nombre}</SheetTitle>
            <SheetDescription>
              Historial de ingresos y egresos
            </SheetDescription>
          </SheetHeader>
          
          {selectedCaja && (
            <div className="py-4 space-y-4">
              {/* Filtro por fecha */}
              <div className="flex gap-2 items-end">
                <div className="flex-1">
                  <Label htmlFor="fecha-filtro">Filtrar por fecha</Label>
                  <Input
                    id="fecha-filtro"
                    type="date"
                    value={fechaFiltro}
                    onChange={(e) => setFechaFiltro(e.target.value)}
                  />
                </div>
                <Button onClick={filtrarPorFecha} size="sm">
                  <Calendar className="h-4 w-4 mr-2" />
                  Filtrar
                </Button>
              </div>

              {/* Resumen de movimientos */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <Card className="bg-green-50">
                  <CardContent className="pt-4">
                    <div className="flex items-center gap-2">
                      <TrendingUp className="h-4 w-4 text-green-600" />
                      <span className="text-sm text-green-600">Ingresos</span>
                    </div>
                    <p className="text-xl font-bold text-green-700 mt-1">
                      {MONEDA_SYMBOL} {totalIngresos.toFixed(2)}
                    </p>
                  </CardContent>
                </Card>
                <Card className="bg-red-50">
                  <CardContent className="pt-4">
                    <div className="flex items-center gap-2">
                      <TrendingDown className="h-4 w-4 text-red-600" />
                      <span className="text-sm text-red-600">Egresos</span>
                    </div>
                    <p className="text-xl font-bold text-red-700 mt-1">
                      {MONEDA_SYMBOL} {totalEgresos.toFixed(2)}
                    </p>
                  </CardContent>
                </Card>
              </div>

              {/* Lista de movimientos */}
              <div className="space-y-2">
                {movimientos.length === 0 ? (
                  <p className="text-center text-muted-foreground py-4">No hay movimientos registrados</p>
                ) : (
                  movimientos.map((mov) => (
                    <div 
                      key={mov.id} 
                      className={`flex items-center justify-between p-3 rounded-lg border ${
                        mov.tipo_movimiento === 'INGRESO' ? 'bg-green-50 border-green-200' : 
                        mov.tipo_movimiento === 'EGRESO' ? 'bg-red-50 border-red-200' :
                        'bg-blue-50 border-blue-200'
                      }`}
                    >
                      <div className="flex items-center gap-3">
                        {mov.tipo_movimiento === 'INGRESO' ? (
                          <ArrowUpCircle className="h-5 w-5 text-green-600" />
                        ) : mov.tipo_movimiento === 'EGRESO' ? (
                          <ArrowDownCircle className="h-5 w-5 text-red-600" />
                        ) : (
                          <Calculator className="h-5 w-5 text-blue-600" />
                        )}
                        <div>
                          <div className="flex items-center gap-2">
                            <p className="font-medium">{mov.concepto}</p>
                            {mov.categoria_movimiento && (
                              <Badge variant="outline" className="text-xs">
                                {mov.categoria_movimiento === 'VENTA' ? '📦 Venta' :
                                 mov.categoria_movimiento === 'COMPRA_PRODUCTO' ? '🛒 Compra Producto' :
                                 mov.categoria_movimiento === 'GASTO_SERVICIO' ? '💼 Gasto Servicio' :
                                 mov.categoria_movimiento === 'APERTURA' ? '🔓 Apertura' :
                                 mov.categoria_movimiento === 'CIERRE' ? '🔒 Cierre' :
                                 mov.categoria_movimiento}
                              </Badge>
                            )}
                          </div>
                          <p className="text-xs text-muted-foreground">
                            {new Date(mov.fecha).toLocaleDateString('es-PE')}
                            {mov.venta_id && ` • Venta #${mov.venta_id}`}
                            {mov.compra_id && ` • Compra #${mov.compra_id}`}
                          </p>
                        </div>
                      </div>
                      <span className={`font-bold ${
                        mov.tipo_movimiento === 'INGRESO' ? 'text-green-700' : 
                        mov.tipo_movimiento === 'EGRESO' ? 'text-red-700' :
                        'text-blue-700'
                      }`}>
                        {mov.tipo_movimiento === 'INGRESO' ? '+' : mov.tipo_movimiento === 'EGRESO' ? '-' : ''} {MONEDA_SYMBOL} {mov.monto.toFixed(2)}
                      </span>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </SheetContent>
      </Sheet>

      {/* Sheet de Cash Flow */}
      <Sheet open={isCashFlowOpen} onOpenChange={setIsCashFlowOpen}>
        <SheetContent side="right" className="w-full sm:max-w-2xl overflow-y-auto">
          <SheetHeader>
            <SheetTitle>Cash Flow</SheetTitle>
            <SheetDescription>
              Flujo de caja - Ingresos vs Egresos
            </SheetDescription>
          </SheetHeader>
          
          <div className="py-4 space-y-6">
            {cashFlowData.length === 0 ? (
              <p className="text-center text-muted-foreground py-4">No hay datos de cash flow disponibles</p>
            ) : (
              <>
                {/* Gráfico de barras simple */}
                <div className="space-y-4">
                  {cashFlowData.slice(-10).map((data, index) => (
                    <div key={index} className="space-y-1">
                      <div className="flex justify-between text-sm">
                        <span>{new Date(data.fecha).toLocaleDateString('es-PE')}</span>
                      </div>
                      <div className="flex gap-2 h-8">
                        <div 
                          className="bg-green-500 rounded"
                          style={{ width: `${(data.ingresos / maxCashFlow) * 50}%` }}
                        />
                        <div 
                          className="bg-red-500 rounded"
                          style={{ width: `${(data.egresos / maxCashFlow) * 50}%` }}
                        />
                      </div>
                      <div className="flex justify-between text-xs text-muted-foreground">
                        <span className="text-green-600">{MONEDA_SYMBOL} {data.ingresos.toFixed(2)}</span>
                        <span className="text-red-600">{MONEDA_SYMBOL} {data.egresos.toFixed(2)}</span>
                      </div>
                    </div>
                  ))}
                </div>

                {/* Leyenda */}
                <div className="flex gap-4 justify-center pt-4 border-t">
                  <div className="flex items-center gap-2">
                    <div className="w-4 h-4 bg-green-500 rounded"></div>
                    <span className="text-sm">Ingresos</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-4 h-4 bg-red-500 rounded"></div>
                    <span className="text-sm">Egresos</span>
                  </div>
                </div>
              </>
            )}
          </div>
        </SheetContent>
      </Sheet>

      {/* Modal de Nuevo Movimiento */}
      <Sheet open={isMovimientoModalOpen} onOpenChange={setIsMovimientoModalOpen}>
        <SheetContent side="right" className="w-full sm:max-w-md">
          <SheetHeader>
            <SheetTitle>Registrar Movimiento</SheetTitle>
            <SheetDescription>
              {selectedCaja?.nombre}
            </SheetDescription>
          </SheetHeader>
          <form onSubmit={handleRegistrarMovimiento} className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Tipo de Movimiento</Label>
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant={movimientoForm.tipo_movimiento === 'INGRESO' ? 'default' : 'outline'}
                  className="flex-1"
                  onClick={() => setMovimientoForm({...movimientoForm, tipo_movimiento: 'INGRESO'})}
                >
                  <ArrowUpCircle className="h-4 w-4 mr-2" />
                  Ingreso
                </Button>
                <Button
                  type="button"
                  variant={movimientoForm.tipo_movimiento === 'EGRESO' ? 'destructive' : 'outline'}
                  className="flex-1"
                  onClick={() => setMovimientoForm({...movimientoForm, tipo_movimiento: 'EGRESO'})}
                >
                  <ArrowDownCircle className="h-4 w-4 mr-2" />
                  Egreso
                </Button>
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="concepto">Concepto *</Label>
              <Input
                id="concepto"
                value={movimientoForm.concepto}
                onChange={(e) => setMovimientoForm({...movimientoForm, concepto: e.target.value})}
                placeholder="Ej: Venta de productos"
                required
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="monto">Monto *</Label>
              <Input
                id="monto"
                type="number"
                step="0.01"
                min="0.01"
                value={movimientoForm.monto}
                onChange={(e) => setMovimientoForm({...movimientoForm, monto: parseFloat(e.target.value) || 0})}
                placeholder="0.00"
                required
              />
            </div>
            <SheetFooter className="pt-4">
              <Button type="button" variant="outline" onClick={() => setIsMovimientoModalOpen(false)}>
                <X className="h-4 w-4 mr-2" />
                Cancelar
              </Button>
              <Button type="submit" disabled={isSubmitting}>
                <Save className="h-4 w-4 mr-2" />
                {isSubmitting ? 'Guardando...' : 'Registrar'}
              </Button>
            </SheetFooter>
          </form>
        </SheetContent>
      </Sheet>

      {/* Modal de Arqueo */}
      <Sheet open={isArqueoModalOpen} onOpenChange={setIsArqueoModalOpen}>
        <SheetContent side="right" className="w-full sm:max-w-md overflow-y-auto">
          <SheetHeader>
            <SheetTitle>Arqueo de Caja</SheetTitle>
            <SheetDescription>
              {selectedCaja?.nombre} - Conteo físico de dinero
            </SheetDescription>
          </SheetHeader>
          <form onSubmit={handleArqueo} className="space-y-4 py-4">
            <div className="space-y-2">
              <Label className="text-lg font-semibold">Billetes</Label>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <Label htmlFor="b200">S/ 200</Label>
                  <Input
                    id="b200"
                    type="number"
                    min="0"
                    value={arqueoForm.billetes_200}
                    onChange={(e) => setArqueoForm({...arqueoForm, billetes_200: parseInt(e.target.value) || 0})}
                  />
                </div>
                <div>
                  <Label htmlFor="b100">S/ 100</Label>
                  <Input
                    id="b100"
                    type="number"
                    min="0"
                    value={arqueoForm.billetes_100}
                    onChange={(e) => setArqueoForm({...arqueoForm, billetes_100: parseInt(e.target.value) || 0})}
                  />
                </div>
                <div>
                  <Label htmlFor="b50">S/ 50</Label>
                  <Input
                    id="b50"
                    type="number"
                    min="0"
                    value={arqueoForm.billetes_50}
                    onChange={(e) => setArqueoForm({...arqueoForm, billetes_50: parseInt(e.target.value) || 0})}
                  />
                </div>
                <div>
                  <Label htmlFor="b20">S/ 20</Label>
                  <Input
                    id="b20"
                    type="number"
                    min="0"
                    value={arqueoForm.billetes_20}
                    onChange={(e) => setArqueoForm({...arqueoForm, billetes_20: parseInt(e.target.value) || 0})}
                  />
                </div>
              </div>
            </div>

            <div className="space-y-2">
              <Label className="text-lg font-semibold">Monedas</Label>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <Label htmlFor="m10">S/ 10</Label>
                  <Input
                    id="m10"
                    type="number"
                    min="0"
                    value={arqueoForm.monedas_10}
                    onChange={(e) => setArqueoForm({...arqueoForm, monedas_10: parseInt(e.target.value) || 0})}
                  />
                </div>
                <div>
                  <Label htmlFor="m5">S/ 5</Label>
                  <Input
                    id="m5"
                    type="number"
                    min="0"
                    value={arqueoForm.monedas_5}
                    onChange={(e) => setArqueoForm({...arqueoForm, monedas_5: parseInt(e.target.value) || 0})}
                  />
                </div>
                <div>
                  <Label htmlFor="m1">S/ 1</Label>
                  <Input
                    id="m1"
                    type="number"
                    min="0"
                    value={arqueoForm.monedas_1}
                    onChange={(e) => setArqueoForm({...arqueoForm, monedas_1: parseInt(e.target.value) || 0})}
                  />
                </div>
                <div>
                  <Label htmlFor="m050">S/ 0.50</Label>
                  <Input
                    id="m050"
                    type="number"
                    min="0"
                    value={arqueoForm.monedas_050}
                    onChange={(e) => setArqueoForm({...arqueoForm, monedas_050: parseInt(e.target.value) || 0})}
                  />
                </div>
                <div>
                  <Label htmlFor="m020">S/ 0.20</Label>
                  <Input
                    id="m020"
                    type="number"
                    min="0"
                    value={arqueoForm.monedas_020}
                    onChange={(e) => setArqueoForm({...arqueoForm, monedas_020: parseInt(e.target.value) || 0})}
                  />
                </div>
                <div>
                  <Label htmlFor="m010">S/ 0.10</Label>
                  <Input
                    id="m010"
                    type="number"
                    min="0"
                    value={arqueoForm.monedas_010}
                    onChange={(e) => setArqueoForm({...arqueoForm, monedas_010: parseInt(e.target.value) || 0})}
                  />
                </div>
              </div>
            </div>

            {/* Resumen del arqueo */}
            <Card className="bg-blue-50">
              <CardContent className="pt-4">
                <div className="space-y-2">
                  <div className="flex justify-between">
                    <span className="text-sm text-muted-foreground">Total Físico:</span>
                    <span className="font-bold">{MONEDA_SYMBOL} {calcularTotalArqueo().toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-sm text-muted-foreground">Saldo Sistema:</span>
                    <span className="font-bold">{MONEDA_SYMBOL} {selectedCaja?.saldo_actual.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between border-t pt-2">
                    <span className="text-sm font-semibold">Diferencia:</span>
                    <span className={`font-bold ${
                      calcularTotalArqueo() - (selectedCaja?.saldo_actual || 0) === 0 
                        ? 'text-green-600' 
                        : 'text-red-600'
                    }`}>
                      {MONEDA_SYMBOL} {(calcularTotalArqueo() - (selectedCaja?.saldo_actual || 0)).toFixed(2)}
                    </span>
                  </div>
                </div>
              </CardContent>
            </Card>

            <div className="space-y-2">
              <Label htmlFor="observaciones">Observaciones</Label>
              <Input
                id="observaciones"
                value={arqueoForm.observaciones}
                onChange={(e) => setArqueoForm({...arqueoForm, observaciones: e.target.value})}
                placeholder="Observaciones del arqueo..."
              />
            </div>

            <SheetFooter className="pt-4">
              <Button type="button" variant="outline" onClick={() => setIsArqueoModalOpen(false)}>
                <X className="h-4 w-4 mr-2" />
                Cancelar
              </Button>
              <Button type="submit" disabled={isSubmitting}>
                <CheckCircle className="h-4 w-4 mr-2" />
                {isSubmitting ? 'Guardando...' : 'Confirmar Arqueo'}
              </Button>
            </SheetFooter>
          </form>
        </SheetContent>
      </Sheet>
    </div>
  );
}

export default CajaPage;
