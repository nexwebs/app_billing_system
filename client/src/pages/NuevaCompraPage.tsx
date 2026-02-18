import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectItem, SelectTrigger, SelectValue, SelectContent } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Search, Plus, Trash2, Save, ArrowLeft, Package, FileText, AlertCircle } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { toast } from '@/lib/toast';
import { proveedoresApi, productosApi, comprasApi, sucursalesApi, itemsGastoApi, type ProveedorResponse, type ProductoResponse, type ItemGastoResponse, empresasApi } from '@/lib/api';
import { APP_CONFIG } from '@/lib/config';

type TipoCompra = 'PRODUCTOS' | 'GASTOS';

const TIPOS_AFECTACION_IGV = [
  { value: '10', label: 'Gravado - Operación Onerosa', tasa: 0.18 },
  { value: '11', label: 'Gravado - Retiro por Premio', tasa: 0.18 },
  { value: '12', label: 'Gravado - Retiro por Donación', tasa: 0.18 },
  { value: '13', label: 'Gravado - Retiro por Convenios', tasa: 0.18 },
  { value: '14', label: 'Gravado - Retiro por Publicidad', tasa: 0.18 },
  { value: '15', label: 'Gravado - Transferencia Gratuita', tasa: 0.18 },
  { value: '20', label: 'Exonerado - Operación Onerosa', tasa: 0 },
  { value: '21', label: 'Exonerado - Inbound Tourism', tasa: 0 },
  { value: '30', label: 'Inafecto - Oper. Gratuitas', tasa: 0 },
  { value: '31', label: 'Inafeto - Cajón', tasa: 0 },
  { value: '32', label: 'Inafecto - Transferencia Gratuita', tasa: 0 },
  { value: '40', label: 'Exportación', tasa: 0 },
];

interface Producto {
  id: number;
  codigo: string;
  nombre: string;
  descripcion: string;
  precio_unitario: number;
  stock: number;
  unidad_medida: string;
}

interface ItemGasto {
  id: number;
  codigo: string;
  descripcion: string;
  categoria_gasto: string;
  precio_estimado: number;
  unidad_medida: string;
  cuenta_contable?: string;
  centro_costo?: string;
}

interface Proveedor {
  id: number;
  ruc: string;
  razon_social: string;
  direccion: string;
  telefono: string;
  email: string;
}

interface ItemCompra {
  id: string;
  tipo: 'PRODUCTO' | 'GASTO';
  referencia_id: number;
  codigo: string;
  nombre: string;
  cantidad: number;
  precio_unitario: number;
  valor_unitario: number;
  descuento: number;
  subtotal: number;
  igv: number;
  total: number;
  codigo_afectacion_igv: string;
  // Campos contables para gastos
  cuenta_contable?: string;
  centro_costo?: string;
  categoria_gasto?: string;
}

const getTasaIGV = (codigoAfectacion: string): number => {
  const afectacion = TIPOS_AFECTACION_IGV.find(a => a.value === codigoAfectacion);
  return afectacion ? afectacion.tasa : 0;
};

const calcularItem = (
  precioConIGV: number,
  cantidad: number,
  descuento: number,
  codigoAfectacion: string
): { valorUnitario: number; subtotal: number; igv: number; total: number } => {
  const tasa = getTasaIGV(codigoAfectacion);
  const valorUnitario = tasa > 0 ? precioConIGV / (1 + tasa) : precioConIGV;
  const subtotal = (valorUnitario * cantidad) - descuento;
  const igv = tasa > 0 ? subtotal * tasa : 0;
  const total = subtotal + igv;
  return { valorUnitario, subtotal, igv, total };
};

export function NuevaCompraPage() {
  const navigate = useNavigate();
  const { user, token, hasPermission, isAuthenticated } = useAuth();
  
  // Tipo de compra: PRODUCTOS o GASTOS
  const [tipoCompra, setTipoCompra] = useState<TipoCompra>('PRODUCTOS');
  
  const [proveedor, setProveedor] = useState<Proveedor | null>(null);
  const [busquedaProveedor, setBusquedaProveedor] = useState('');
  const [proveedores, setProveedores] = useState<Proveedor[]>([]);
  const [mostrarBusquedaProveedores, setMostrarBusquedaProveedores] = useState(false);
  
  // Estados para productos
  const [productos, setProductos] = useState<Producto[]>([]);
  const [busquedaProducto, setBusquedaProducto] = useState('');
  const [mostrarBusquedaProductos, setMostrarBusquedaProductos] = useState(false);
  
  // Estados para items de gasto
  const [itemsGasto, setItemsGasto] = useState<ItemGasto[]>([]);
  const [busquedaItemGasto, setBusquedaItemGasto] = useState('');
  const [mostrarBusquedaItemsGasto, setMostrarBusquedaItemsGasto] = useState(false);
  
  const [items, setItems] = useState<ItemCompra[]>([]);
  
  const [tipoComprobante, setTipoComprobante] = useState<string>('01');
  const [serie, setSerie] = useState('F001');
  const [numero, setNumero] = useState('');

  const formatNumeroComprobante = (num: string) => num.replace(/\D/g, '').slice(0, 8).padStart(8, '0');
  const [fechaEmision, setFechaEmision] = useState(new Date().toISOString().split('T')[0]);
  const [fechaVencimiento, setFechaVencimiento] = useState(new Date().toISOString().split('T')[0]);
  const [moneda, setMoneda] = useState<string>(APP_CONFIG.CURRENCY.CODE);
  const [formaPago, setFormaPago] = useState<string>('CONTADO');
  const [observaciones, setObservaciones] = useState('');
  const [ordenCompra, setOrdenCompra] = useState('');
  const [guiaRemision, setGuiaRemision] = useState('');
  
  const [sucursales, setSucursales] = useState<any[]>([]);
  const [sucursalId, setSucursalId] = useState<number>(1);
  
  // Estados para caja
  const [cajas, setCajas] = useState<any[]>([]);
  const [cajaId, setCajaId] = useState<number | null>(null);
  const [cajaSeleccionada, setCajaSeleccionada] = useState<any>(null);
  const [errorCaja, setErrorCaja] = useState<string | null>(null);
  
  const [cargando, setCargando] = useState(false);
  
  // Cálculos separados por tipo de afectación IGV
  const totalGravado = items
    .filter(item => item.codigo_afectacion_igv && ['10', '11', '12', '13', '14', '15'].includes(item.codigo_afectacion_igv))
    .reduce((sum, item) => sum + (item.subtotal || 0), 0);
  
  const totalExonerado = items
    .filter(item => item.codigo_afectacion_igv && ['20', '21'].includes(item.codigo_afectacion_igv))
    .reduce((sum, item) => sum + (item.subtotal || 0), 0);
  
  const totalInafecto = items
    .filter(item => item.codigo_afectacion_igv && ['30', '31', '32'].includes(item.codigo_afectacion_igv))
    .reduce((sum, item) => sum + (item.subtotal || 0), 0);
  
  const igv = items.reduce((sum, item) => sum + (item.igv || 0), 0);
  const total = items.reduce((sum, item) => sum + (item.total || 0), 0);

  // Detracción: aplica si el total >= S/ 700 (umbral SUNAT)
  const DETRACCION_UMBRAL = 700;
  const DETRACCION_PORCENTAJE = 0.10;
  const aplicaDetraccion = total >= DETRACCION_UMBRAL;
  const montoDetraccion = aplicaDetraccion ? total * DETRACCION_PORCENTAJE : 0;

  // Atajo F11 para mostrar/ocultar listados
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'F11') {
        e.preventDefault();
        if (tipoCompra === 'PRODUCTOS') {
          setMostrarBusquedaProductos(!mostrarBusquedaProductos);
          if (!mostrarBusquedaProductos) {
            // Limpiar búsqueda y mostrar todos si está vacío
            if (!busquedaProducto.trim()) {
              buscarTodosProductos();
            }
          }
        } else {
          setMostrarBusquedaItemsGasto(!mostrarBusquedaItemsGasto);
          if (!mostrarBusquedaItemsGasto) {
            if (!busquedaItemGasto.trim()) {
              buscarTodosItemsGasto();
            }
          }
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [tipoCompra, mostrarBusquedaProductos, mostrarBusquedaItemsGasto, busquedaProducto, busquedaItemGasto]);

  // Buscar todos los productos (para F11)
  const buscarTodosProductos = async () => {
    if (!user?.empresa_id || !token) return;
    try {
      const response = await productosApi.listarProductos(token, user.empresa_id, 1, 50, '');
      const productosMapeados: Producto[] = (response || []).map((p: any) => ({
        id: p.id,
        codigo: p.codigo,
        nombre: p.descripcion || '',
        descripcion: p.descripcion,
        precio_unitario: Number(p.precio_venta),
        stock: Number(p.stock_actual),
        unidad_medida: p.unidad_medida || 'NIU',
      }));
      setProductos(productosMapeados);
      setMostrarBusquedaProductos(true);
    } catch (error) {
      console.error('Error buscando productos:', error);
    }
  };

  // Buscar todos los items de gasto (para F11)
  const buscarTodosItemsGasto = async () => {
    if (!user?.empresa_id || !token) return;
    try {
      const response = await itemsGastoApi.listarItemsGasto(token, user.empresa_id, 1, 50, true, '');
      const itemsData = response.data || response.items || [];
      const itemsMapeados: ItemGasto[] = (itemsData).map((item: any) => ({
        id: item.id,
        codigo: item.codigo,
        descripcion: item.descripcion,
        categoria_gasto: item.categoria_gasto,
        precio_estimado: item.precio_estimado || 0,
        unidad_medida: item.unidad_medida || 'NIU',
        cuenta_contable: item.cuenta_contable,
        centro_costo: item.centro_costo,
      }));
      setItemsGasto(itemsMapeados);
      setMostrarBusquedaItemsGasto(true);
    } catch (error) {
      console.error('Error buscando items de gasto:', error);
    }
  };
  
  // Cargar sucursales al iniciar
  useEffect(() => {
    const cargarSucursales = async () => {
      if (!isAuthenticated || !token) return;
      
      try {
        const sucursalesData = await sucursalesApi.listarSucursales(token);
        setSucursales(sucursalesData);
        if (sucursalesData.length > 0) {
          setSucursalId(sucursalesData[0].id);
        }
      } catch (error) {
        console.error('Error cargando sucursales:', error);
      }
    };
    
    cargarSucursales();
  }, [isAuthenticated, token]);

  // Cargar cajas cuando la forma de pago es CONTADO
  useEffect(() => {
    const cargarCajas = async () => {
      if (!token || formaPago !== 'CONTADO') {
        setCajas([]);
        setCajaId(null);
        setCajaSeleccionada(null);
        return;
      }

      try {
        const response = await fetch('http://localhost:8000/api/v1/cajas?estado=ABIERTA', {
          headers: { 'Authorization': `Bearer ${token}` }
        });

        if (response.ok) {
          const data = await response.json();
          const cajasAbiertas = data.items || [];
          setCajas(cajasAbiertas);

          // Auto-seleccionar la primera caja si solo hay una
          if (cajasAbiertas.length === 1) {
            setCajaId(cajasAbiertas[0].id);
            setCajaSeleccionada(cajasAbiertas[0]);
          }

          if (cajasAbiertas.length === 0) {
            setErrorCaja('No hay cajas abiertas. Por favor, apertura una caja primero.');
          } else {
            setErrorCaja(null);
          }
        }
      } catch (error) {
        console.error('Error cargando cajas:', error);
        setErrorCaja('Error al cargar las cajas');
      }
    };

    cargarCajas();
  }, [token, formaPago]);

  // Verificar autenticación primero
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
  if (!hasPermission('compras', 'W') && !hasPermission('all', 'W')) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Nueva Compra</h1>
          <p className="text-muted-foreground">No tienes permisos para registrar compras</p>
        </div>
        <Card>
          <CardContent className="py-8">
            <p className="text-center text-muted-foreground">
              Contacta al administrador para solicitar permisos de escritura en compras.
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }
  
  const buscarProveedores = async () => {
    if (!busquedaProveedor.trim() || !user?.empresa_id || !token) return;
    
    try {
      const response = await proveedoresApi.listarProveedores(token, user.empresa_id, 1, 20, busquedaProveedor);
      const proveedoresMapeados: Proveedor[] = (response || []).map((p: any) => ({
        id: p.id,
        ruc: p.numero_documento || p.ruc,
        razon_social: p.razon_social,
        direccion: p.direccion || '',
        telefono: p.telefono || '',
        email: p.email || '',
      }));
      setProveedores(proveedoresMapeados);
      setMostrarBusquedaProveedores(true);
    } catch (error) {
      console.error('Error buscando proveedores:', error);
      toast.error('Error al buscar proveedores');
    }
  };
  
  const buscarItems = async () => {
    if (!user?.empresa_id || !token) return;
    
    if (tipoCompra === 'PRODUCTOS') {
      if (!busquedaProducto.trim()) return;
      try {
        const response = await productosApi.listarProductos(token, user.empresa_id, 1, 20, busquedaProducto);
        const productosMapeados: Producto[] = (response || []).map((p: ProductoResponse) => ({
          id: p.id,
          codigo: p.codigo,
          nombre: p.descripcion || '',
          descripcion: p.descripcion,
          precio_unitario: Number(p.precio_venta),
          stock: Number(p.stock_actual),
          unidad_medida: p.unidad_medida || 'NIU',
        }));
        setProductos(productosMapeados);
        setMostrarBusquedaProductos(true);
      } catch (error) {
        console.error('Error buscando productos:', error);
        toast.error('Error al buscar productos');
      }
    } else {
      // Buscar items de gasto
      if (!busquedaItemGasto.trim()) return;
      try {
        const response = await itemsGastoApi.listarItemsGasto(token, user.empresa_id, 1, 20, undefined, busquedaItemGasto);
        const itemsData = response.data || response.items || [];
        const itemsMapeados: ItemGasto[] = (itemsData).map((item: any) => ({
          id: item.id,
          codigo: item.codigo,
          descripcion: item.descripcion,
          categoria_gasto: item.categoria_gasto,
          precio_estimado: Number(item.precio_estimado) || 0,
          unidad_medida: item.unidad_medida || 'NIU',
          cuenta_contable: item.cuenta_contable || null,
          centro_costo: item.centro_costo || null,
        }));
        setItemsGasto(itemsMapeados);
        setMostrarBusquedaItemsGasto(true);
      } catch (error) {
        console.error('Error buscando items de gasto:', error);
        toast.error('Error al buscar items de gasto');
      }
    }
  };

  const agregarProducto = (producto: Producto, codigoAfectacion: string = '10') => {
    const calculos = calcularItem(producto.precio_unitario, 1, 0, codigoAfectacion);
    
    const nuevoItem: ItemCompra = {
      id: Date.now().toString(),
      tipo: 'PRODUCTO',
      referencia_id: producto.id,
      codigo: producto.codigo,
      nombre: producto.nombre,
      cantidad: 1,
      precio_unitario: producto.precio_unitario,
      valor_unitario: calculos.valorUnitario,
      descuento: 0,
      subtotal: calculos.subtotal,
      igv: calculos.igv,
      total: calculos.total,
      codigo_afectacion_igv: codigoAfectacion
    };
    
    setItems([...items, nuevoItem]);
    setMostrarBusquedaProductos(false);
    setBusquedaProducto('');
  };

  const agregarItemGasto = (itemGasto: ItemGasto, codigoAfectacion: string = '10') => {
    const precioUnitario = Number(itemGasto.precio_estimado) || 0;
    if (precioUnitario <= 0) {
      toast.error('El precio estimado del gasto no es válido');
      return;
    }
    const calculos = calcularItem(precioUnitario, 1, 0, codigoAfectacion);

    const nuevoItem: ItemCompra = {
      id: Date.now().toString(),
      tipo: 'GASTO',
      referencia_id: itemGasto.id,
      codigo: itemGasto.codigo,
      nombre: itemGasto.descripcion,
      cantidad: 1,
      precio_unitario: precioUnitario,
      valor_unitario: calculos.valorUnitario,
      descuento: 0,
      subtotal: calculos.subtotal,
      igv: calculos.igv,
      total: calculos.total,
      codigo_afectacion_igv: codigoAfectacion,
      cuenta_contable: itemGasto.cuenta_contable || '63411',
      centro_costo: itemGasto.centro_costo || 'ADMINISTRACION',
      categoria_gasto: itemGasto.categoria_gasto
    };

    setItems([...items, nuevoItem]);
    setMostrarBusquedaItemsGasto(false);
    setBusquedaItemGasto('');
  };
  
  const actualizarCantidad = (id: string, cantidad: number) => {
    if (cantidad < 1) return;
    
    setItems(items.map(item => {
      if (item.id === id) {
        const calculos = calcularItem(item.precio_unitario, cantidad, item.descuento, item.codigo_afectacion_igv);
        return { ...item, cantidad, ...calculos };
      }
      return item;
    }));
  };
  
  const actualizarPrecio = (id: string, precio: number) => {
    if (precio < 0) return;
    
    setItems(items.map(item => {
      if (item.id === id) {
        const calculos = calcularItem(precio, item.cantidad, item.descuento, item.codigo_afectacion_igv);
        return { ...item, precio_unitario: precio, ...calculos };
      }
      return item;
    }));
  };
  
  const eliminarItem = (id: string) => {
    setItems(items.filter(item => item.id !== id));
  };

  const actualizarCuentaContable = (id: string, cuenta: string) => {
    setItems(items.map(item => {
      if (item.id === id) {
        return { ...item, cuenta_contable: cuenta };
      }
      return item;
    }));
  };

  const actualizarAfectacionIGV = (id: string, codigoAfectacion: string) => {
    setItems(items.map(item => {
      if (item.id === id) {
        const calculos = calcularItem(item.precio_unitario, item.cantidad, item.descuento, codigoAfectacion);
        return { ...item, codigo_afectacion_igv: codigoAfectacion, ...calculos };
      }
      return item;
    }));
  };

  const actualizarCentroCosto = (id: string, centro: string) => {
    setItems(items.map(item => {
      if (item.id === id) {
        return { ...item, centro_costo: centro };
      }
      return item;
    }));
  };

  const crearCompra = async () => {
    if (!proveedor) {
      toast.error('Seleccione un proveedor');
      return;
    }

    if (items.length === 0) {
      toast.error(tipoCompra === 'PRODUCTOS' ? 'Agregue al menos un producto' : 'Agregue al menos un gasto o servicio');
      return;
    }

    if (!numero.trim()) {
      toast.error('Ingrese el número de comprobante');
      return;
    }

    // Validar caja para pagos en contado
    if (formaPago === 'CONTADO' && !cajaId) {
      toast.error('Debe seleccionar una caja para registrar el pago en efectivo');
      return;
    }

    if (!token || !user?.empresa_id) {
      toast.error('No hay información de autenticación');
      return;
    }

    setCargando(true);
    
    try {
      const compraData: any = {
        empresa_id: user.empresa_id,
        sucursal_id: sucursalId,
        proveedor_id: proveedor.id,
        tipo_comprobante: tipoComprobante,
        serie: serie,
        numero: formatNumeroComprobante(numero),
        fecha_emision: fechaEmision.split('T')[0],
        fecha_vencimiento: fechaVencimiento ? fechaVencimiento.split('T')[0] : undefined,
        total_gravado: Number(totalGravado.toFixed(2)),
        total_igv: Number(igv.toFixed(2)),
        importe_total: Number(total.toFixed(2)),
        items: items.map(item => ({
          tipo_item: item.tipo,
          producto_id: item.tipo === 'PRODUCTO' ? item.referencia_id : undefined,
          referencia_id: item.referencia_id,
          cantidad: item.cantidad,
          precio_unitario: Number(item.precio_unitario.toFixed(4)),
          valor_unitario: Number(item.valor_unitario.toFixed(4)),
          descripcion: item.nombre,
          codigo_afectacion_igv: item.codigo_afectacion_igv,
          descuento: Number(item.descuento.toFixed(2)),
          cuenta_contable: item.tipo === 'GASTO' ? item.cuenta_contable : undefined,
          centro_costo: item.tipo === 'GASTO' ? item.centro_costo : undefined
        })),
        detraccion_aplicable: aplicaDetraccion,
        moneda: moneda,
        tipo_cambio: 1.0,
        forma_pago: formaPago,
        observaciones: observaciones || `Compra/Gasto - Total: ${APP_CONFIG.CURRENCY.SYMBOL} ${total.toFixed(2)}`,
        orden_compra: ordenCompra || undefined,
        guia_remision: guiaRemision || undefined,
      };

      // Agregar caja_id si es contado
      if (formaPago === 'CONTADO' && cajaId) {
        compraData.caja_id = cajaId;
      }
      
      // Mapear tipo_compra del frontend al enum del backend
      // Frontend: 'PRODUCTOS' | 'GASTOS' → Backend: 'PRODUCTO' | 'UTILES' | 'SERVICIO'
      const tipoCompraMapeado = tipoCompra === 'GASTOS' ? 'SERVICIO' : 'PRODUCTO';
      compraData.tipo_compra = tipoCompraMapeado;
      
      console.log('[DEBUG] Enviando compra:', JSON.stringify(compraData, null, 2));
      const response = await comprasApi.crearCompra(token, compraData);
      console.log('[DEBUG] Compra creada:', response);
      toast.success('Compra registrada exitosamente');
      navigate('/compras');
    } catch (error: any) {
      console.error('Error creando compra:', error);
      toast.error(error.message || 'Error al registrar la compra');
    } finally {
      setCargando(false);
    }
  };
  
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Nueva Compra</h1>
          <p className="text-muted-foreground">Registrar factura de compra de proveedor</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => navigate('/compras')}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Volver
          </Button>
          <Button 
            onClick={crearCompra} 
            disabled={cargando || (formaPago === 'CONTADO' && (!cajaId || cajas.length === 0))}
          >
            <Save className="mr-2 h-4 w-4" />
            {cargando ? 'Guardando...' : 'Guardar Compra'}
          </Button>
        </div>
      </div>
      
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Columna izquierda - Información del proveedor y cabecera */}
        <div className="lg:col-span-2 space-y-6">
          {/* Información del Proveedor */}
          <Card>
            <CardHeader>
              <CardTitle>Información del Proveedor</CardTitle>
              <CardDescription>Seleccione o busque un proveedor</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex gap-2">
                <div className="flex-1">
                  <Label htmlFor="buscar-proveedor">Buscar Proveedor (RUC o Razón Social)</Label>
                  <div className="flex gap-2">
                    <Input
                      id="buscar-proveedor"
                      placeholder="Ingrese RUC o nombre del proveedor"
                      value={busquedaProveedor}
                      onChange={(e) => setBusquedaProveedor(e.target.value)}
                      onKeyPress={(e) => e.key === 'Enter' && buscarProveedores()}
                    />
                    <Button onClick={buscarProveedores}>
                      <Search className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </div>
              
              {mostrarBusquedaProveedores && (
                <div className="border rounded-md p-2 max-h-60 overflow-y-auto">
                  {proveedores.length === 0 ? (
                    <p className="text-sm text-muted-foreground p-2">No se encontraron proveedores</p>
                  ) : (
                    proveedores.map(proveedorItem => (
                      <div
                        key={proveedorItem.id}
                        className="p-2 hover:bg-accent cursor-pointer rounded-sm"
                        onClick={() => {
                          setProveedor(proveedorItem);
                          setMostrarBusquedaProveedores(false);
                          setBusquedaProveedor('');
                        }}
                      >
                        <div className="flex justify-between items-center">
                          <div>
                            <p className="font-medium">{proveedorItem.razon_social}</p>
                            <p className="text-sm text-muted-foreground">
                              RUC: {proveedorItem.ruc}
                            </p>
                          </div>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              )}
              
              {proveedor && (
                <div className="border rounded-md p-4 bg-muted/50">
                  <div className="flex justify-between items-start">
                    <div>
                      <h3 className="font-semibold">{proveedor.razon_social}</h3>
                      <p className="text-sm">
                        <span className="font-medium">RUC:</span> {proveedor.ruc}
                      </p>
                      <p className="text-sm">
                        <span className="font-medium">Dirección:</span> {proveedor.direccion}
                      </p>
                      <p className="text-sm">
                        <span className="font-medium">Teléfono:</span> {proveedor.telefono}
                      </p>
                      {proveedor.email && (
                        <p className="text-sm">
                          <span className="font-medium">Email:</span> {proveedor.email}
                        </p>
                      )}
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setProveedor(null)}
                    >
                      Cambiar
                    </Button>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
          
          {/* Detalle de Productos o Gastos */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>
                    {tipoCompra === 'PRODUCTOS' ? 'Detalle de Productos' : 'Detalle de Gastos/Servicios'}
                  </CardTitle>
                  <CardDescription>
                    {tipoCompra === 'PRODUCTOS' 
                      ? 'Agregue productos a la compra (generan inventario)' 
                      : 'Registre gastos operativos - Se asignarán a cuentas de resultado (60x, 63x)'}
                  </CardDescription>
                  {tipoCompra === 'GASTOS' && (
                    <div className="flex gap-2 mt-2">
                      <Badge variant="outline" className="text-xs bg-blue-50 text-blue-700">
                        Cuenta PCGE asignada automáticamente
                      </Badge>
                      <Badge variant="outline" className="text-xs bg-green-50 text-green-700">
                        Centro de Costo asignado
                      </Badge>
                    </div>
                  )}
                </div>
                <div className="flex gap-2">
                  <Button
                    variant={tipoCompra === 'PRODUCTOS' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setTipoCompra('PRODUCTOS')}
                  >
                    <Package className="h-4 w-4 mr-2" />
                    Productos
                  </Button>
                  <Button
                    variant={tipoCompra === 'GASTOS' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setTipoCompra('GASTOS')}
                  >
                    <FileText className="h-4 w-4 mr-2" />
                    Gastos
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              {tipoCompra === 'PRODUCTOS' ? (
                <>
                  <div className="flex gap-2">
                    <div className="flex-1">
                      <Label htmlFor="buscar-producto">Buscar Producto (Código o Nombre)</Label>
                      <div className="flex gap-2">
                        <Input
                          id="buscar-producto"
                          placeholder="Ingrese código o nombre del producto"
                          value={busquedaProducto}
                          onChange={(e) => setBusquedaProducto(e.target.value)}
                          onKeyPress={(e) => e.key === 'Enter' && buscarItems()}
                        />
                        <Button onClick={buscarItems}>
                          <Search className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  </div>

                  {mostrarBusquedaProductos && (
                    <div className="border rounded-md p-2 max-h-60 overflow-y-auto">
                      {productos.length === 0 ? (
                        <p className="text-sm text-muted-foreground p-2">No se encontraron productos</p>
                      ) : (
                        productos.map(producto => (
                          <div
                            key={producto.id}
                            className="p-2 hover:bg-accent cursor-pointer rounded-sm"
                            onClick={() => agregarProducto(producto)}
                          >
                            <div className="flex justify-between items-center">
                              <div>
                                <p className="font-medium">{producto.nombre}</p>
                                <p className="text-sm text-muted-foreground">
                                  Código: {producto.codigo} | Precio: S/ {producto.precio_unitario.toFixed(2)} | Stock: {producto.stock}
                                </p>
                              </div>
                              <Button size="sm" variant="ghost">
                                <Plus className="h-4 w-4" />
                              </Button>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  )}
                </>
              ) : (
                <>
                  <div className="flex gap-2">
                    <div className="flex-1">
                      <Label htmlFor="buscar-item-gasto">Buscar Gasto/Servicio (Código o Descripción)</Label>
                      <div className="flex gap-2">
                        <Input
                          id="buscar-item-gasto"
                          placeholder="Ej: Análisis de mercado, Honorarios, Papelería..."
                          value={busquedaItemGasto}
                          onChange={(e) => setBusquedaItemGasto(e.target.value)}
                          onKeyPress={(e) => e.key === 'Enter' && buscarItems()}
                        />
                        <Button onClick={buscarItems}>
                          <Search className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  </div>

                  {mostrarBusquedaItemsGasto && (
                    <div className="border rounded-md p-2 max-h-60 overflow-y-auto">
                      {itemsGasto.length === 0 ? (
                        <p className="text-sm text-muted-foreground p-2">No se encontraron items de gasto</p>
                      ) : (
                        itemsGasto.map(item => (
                          <div
                            key={item.id}
                            className="p-2 hover:bg-accent cursor-pointer rounded-sm"
                            onClick={() => agregarItemGasto(item)}
                          >
                            <div className="flex justify-between items-center">
                              <div>
                                <p className="font-medium">{item.descripcion}</p>
                                <p className="text-sm text-muted-foreground">
                                  Código: {item.codigo} | Categoría: {item.categoria_gasto} | Precio Est.: S/ {item.precio_estimado.toFixed(2)}
                                </p>
                                <div className="flex gap-1 mt-1">
                                  {item.cuenta_contable && (
                                    <span className="text-xs bg-blue-100 text-blue-800 px-2 py-0.5 rounded">
                                      Cta: {item.cuenta_contable}
                                    </span>
                                  )}
                                  {item.centro_costo && (
                                    <span className="text-xs bg-green-100 text-green-800 px-2 py-0.5 rounded">
                                      CC: {item.centro_costo}
                                    </span>
                                  )}
                                </div>
                              </div>
                              <Button size="sm" variant="ghost">
                                <Plus className="h-4 w-4" />
                              </Button>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  )}
                </>
              )}
              
              <div className="border rounded-md">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead className="w-[80px]">Tipo</TableHead>
                      <TableHead className="w-[100px]">Código</TableHead>
                      <TableHead className="w-[100px]">Afectación</TableHead>
                      <TableHead>Descripción</TableHead>
                      <TableHead className="w-[120px]">Cuenta PCGE</TableHead>
                      <TableHead className="w-[100px]">Centro Costo</TableHead>
                      <TableHead className="w-[80px] text-right">Cant</TableHead>
                      <TableHead className="w-[100px] text-right">P. Unitario</TableHead>
                      <TableHead className="w-[80px] text-right">Subtotal</TableHead>
                      <TableHead className="w-[60px] text-right">IGV</TableHead>
                      <TableHead className="w-[80px] text-right">Total</TableHead>
                      <TableHead className="w-[40px]"></TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {items.length === 0 ? (
                      <TableRow>
                        <TableCell colSpan={13} className="text-center text-muted-foreground py-8">
                          No hay {tipoCompra === 'PRODUCTOS' ? 'productos' : 'gastos/servicios'} agregados
                          <div className="text-xs mt-2 text-muted-foreground">
                            Presiona F11 para ver el listado completo
                          </div>
                        </TableCell>
                      </TableRow>
                    ) : (
                      items.map((item) => (
                        <TableRow key={item.id}>
                          <TableCell>
                            <Badge variant={item.tipo === 'PRODUCTO' ? 'default' : 'secondary'}>
                              {item.tipo === 'PRODUCTO' ? 'PROD' : 'GASTO'}
                            </Badge>
                          </TableCell>
                          <TableCell className="font-mono text-xs">{item.codigo}</TableCell>
                          <TableCell>
                            <Select
                              value={item.codigo_afectacion_igv}
                              onValueChange={(value) => actualizarAfectacionIGV(item.id, value)}
                            >
                              <SelectTrigger className="w-[130px] h-8 text-xs">
                                <SelectValue />
                              </SelectTrigger>
                              <SelectContent>
                                {TIPOS_AFECTACION_IGV.map((afectacion) => (
                                  <SelectItem key={afectacion.value} value={afectacion.value}>
                                    {afectacion.value} - {afectacion.label.substring(0, 15)}...
                                  </SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          </TableCell>
                          <TableCell>
                            <div className="font-medium">{item.nombre}</div>
                            {item.tipo === 'GASTO' && (
                              <div className="flex gap-1 mt-1 flex-wrap">
                                {item.cuenta_contable && (
                                  <Badge variant="outline" className="text-xs bg-blue-50 text-blue-700 border-blue-200">
                                    {item.cuenta_contable}
                                  </Badge>
                                )}
                                {item.centro_costo && (
                                  <Badge variant="outline" className="text-xs bg-green-50 text-green-700 border-green-200">
                                    {item.centro_costo}
                                  </Badge>
                                )}
                              </div>
                            )}
                          </TableCell>
                          <TableCell>
                            {item.tipo === 'GASTO' ? (
                              <Input
                                value={item.cuenta_contable || ''}
                                onChange={(e) => actualizarCuentaContable(item.id, e.target.value)}
                                className="w-full text-xs font-mono h-8"
                                placeholder="63411"
                              />
                            ) : (
                              <span className="text-muted-foreground text-xs">-</span>
                            )}
                          </TableCell>
                          <TableCell>
                            {item.tipo === 'GASTO' ? (
                              <Input
                                value={item.centro_costo || ''}
                                onChange={(e) => actualizarCentroCosto(item.id, e.target.value)}
                                className="w-full text-xs h-8"
                                placeholder="ADMIN"
                              />
                            ) : (
                              <span className="text-muted-foreground text-xs">-</span>
                            )}
                          </TableCell>
                          <TableCell className="text-right">
                            <Input
                              type="number"
                              min="1"
                              value={item.cantidad}
                              onChange={(e) => actualizarCantidad(item.id, parseInt(e.target.value) || 1)}
                              className="w-16 text-right h-8"
                            />
                          </TableCell>
                          <TableCell className="text-right">
                            <Input
                              type="number"
                              min="0"
                              step="0.01"
                              value={item.precio_unitario}
                              onChange={(e) => actualizarPrecio(item.id, parseFloat(e.target.value) || 0)}
                              className="w-20 text-right h-8"
                            />
                          </TableCell>
                          <TableCell className="text-right text-xs">
                            S/ {item.subtotal.toFixed(2)}
                          </TableCell>
                          <TableCell className="text-right text-xs">
                            <Badge variant={item.igv > 0 ? 'default' : 'outline'} className="text-xs">
                              {item.igv > 0 ? `S/ ${item.igv.toFixed(2)}` : 'EXO/INA'}
                            </Badge>
                          </TableCell>
                          <TableCell className="text-right font-medium text-sm">
                            S/ {item.total.toFixed(2)}
                          </TableCell>
                          <TableCell>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => eliminarItem(item.id)}
                            >
                              <Trash2 className="h-4 w-4 text-destructive" />
                            </Button>
                          </TableCell>
                        </TableRow>
                      ))
                    )}
                  </TableBody>
                </Table>
              </div>
            </CardContent>
          </Card>
        </div>
        
        {/* Columna derecha - Configuración y totales */}
        <div className="space-y-6">
          {/* Configuración de Compra */}
          <Card>
            <CardHeader>
              <CardTitle>Configuración</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="tipo-comprobante">Tipo de Comprobante</Label>
                <Select 
                  value={tipoComprobante} 
                  onValueChange={(value) => setTipoComprobante(value)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Seleccionar tipo" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="01">Factura</SelectItem>
                    <SelectItem value="03">Boleta</SelectItem>
                    <SelectItem value="07">Nota de Crédito</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="serie">Serie</Label>
                  <Input
                    id="serie"
                    value={serie}
                    onChange={(e) => setSerie(e.target.value.toUpperCase())}
                    placeholder="F001"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="numero">Número *</Label>
                  <Input
                    id="numero"
                    value={numero}
                    onChange={(e) => setNumero(e.target.value.replace(/\D/g, '').slice(0, 8))}
                    onBlur={() => setNumero(numero.replace(/\D/g, '').padStart(8, '0'))}
                    placeholder="00000001"
                    maxLength={8}
                  />
                </div>
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="sucursal">Sucursal</Label>
                <Select value={sucursalId.toString()} onValueChange={(value) => setSucursalId(parseInt(value))}>
                  <SelectTrigger>
                    <SelectValue placeholder="Seleccionar sucursal" />
                  </SelectTrigger>
                  <SelectContent>
                    {sucursales.map((s) => (
                      <SelectItem key={s.id} value={s.id.toString()}>{s.nombre}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="fecha-emision">Fecha Emisión *</Label>
                  <Input
                    id="fecha-emision"
                    type="date"
                    value={fechaEmision}
                    onChange={(e) => setFechaEmision(e.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="fecha-vencimiento">Fecha Vencimiento</Label>
                  <Input
                    id="fecha-vencimiento"
                    type="date"
                    value={fechaVencimiento}
                    onChange={(e) => setFechaVencimiento(e.target.value)}
                  />
                </div>
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="moneda">Moneda</Label>
                <Select value={moneda} onValueChange={setMoneda}>
                  <SelectTrigger>
                    <SelectValue placeholder="Seleccionar moneda" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="PEN">Soles (PEN)</SelectItem>
                    <SelectItem value="USD">Dólares (USD)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="forma-pago">Forma de Pago</Label>
                <Select value={formaPago} onValueChange={setFormaPago}>
                  <SelectTrigger>
                    <SelectValue placeholder="Seleccionar forma de pago" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="CONTADO">Contado</SelectItem>
                    <SelectItem value="CREDITO">Crédito</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {/* Selector de Caja - Solo cuando es CONTADO */}
              {formaPago === 'CONTADO' && (
                <div className="space-y-2">
                  <Label htmlFor="caja">Caja *</Label>
                  {errorCaja ? (
                    <Alert variant="destructive" className="py-2">
                      <AlertCircle className="h-4 w-4" />
                      <AlertDescription className="text-xs">{errorCaja}</AlertDescription>
                    </Alert>
                  ) : cajas.length === 0 ? (
                    <div className="text-sm text-muted-foreground">Cargando cajas...</div>
                  ) : (
                    <Select
                      value={cajaId?.toString() || ''}
                      onValueChange={(value) => {
                        const id = parseInt(value);
                        setCajaId(id);
                        const caja = cajas.find(c => c.id === id);
                        setCajaSeleccionada(caja || null);
                      }}
                    >
                      <SelectTrigger id="caja">
                        <SelectValue placeholder="Seleccionar caja" />
                      </SelectTrigger>
                      <SelectContent>
                        {cajas.map((caja) => (
                          <SelectItem key={caja.id} value={caja.id.toString()}>
                            {caja.nombre} (Saldo: {caja.moneda} {caja.saldo_actual?.toFixed(2)})
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                </div>
              )}

              <div className="space-y-2">
                <Label htmlFor="orden-compra">Orden de Compra</Label>
                <Input
                  id="orden-compra"
                  value={ordenCompra}
                  onChange={(e) => setOrdenCompra(e.target.value)}
                  placeholder="OC-2024-001"
                />
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="guia-remision">Guía de Remisión</Label>
                <Input
                  id="guia-remision"
                  value={guiaRemision}
                  onChange={(e) => setGuiaRemision(e.target.value)}
                  placeholder="T001-00000001"
                />
              </div>
            </CardContent>
          </Card>
          
          {/* Totales */}
          <Card>
            <CardHeader>
              <CardTitle>Totales</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                {totalGravado > 0 && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Total Gravado:</span>
                    <span className="font-medium">S/ {totalGravado.toFixed(2)}</span>
                  </div>
                )}
                {totalExonerado > 0 && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Total Exonerado:</span>
                    <span className="font-medium">S/ {totalExonerado.toFixed(2)}</span>
                  </div>
                )}
                {totalInafecto > 0 && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Total Inafecto:</span>
                    <span className="font-medium">S/ {totalInafecto.toFixed(2)}</span>
                  </div>
                )}
                <div className="flex justify-between">
                  <span className="text-muted-foreground">IGV (18%):</span>
                  <span className="font-medium">S/ {igv.toFixed(2)}</span>
                </div>
                <Separator />
                <div className="flex justify-between text-lg font-bold">
                  <span>Total:</span>
                  <span>S/ {total.toFixed(2)}</span>
                </div>
                
                {/* Indicador de Detracción */}
                {aplicaDetraccion && (
                  <>
                    <Separator className="border-red-200" />
                    <div className="bg-red-50 border border-red-200 rounded-md p-3 space-y-2">
                      <div className="flex items-center gap-2">
                        <AlertCircle className="h-4 w-4 text-red-600" />
                        <span className="font-semibold text-red-700 text-sm">DETRACCIÓN APLICA</span>
                      </div>
                      <p className="text-xs text-red-600">
                        Total ≥ S/ {DETRACCION_UMBRAL} requiere detracción 10%
                      </p>
                      <div className="flex justify-between text-sm">
                        <span className="text-red-700">Monto Detracción (10%):</span>
                        <span className="font-bold text-red-700">S/ {montoDetraccion.toFixed(2)}</span>
                      </div>
                      <div className="flex justify-between text-sm">
                        <span className="text-muted-foreground">Neto a Pagar (90%):</span>
                        <span className="font-medium">S/ {(total - montoDetraccion).toFixed(2)}</span>
                      </div>
                    </div>
                  </>
                )}
              </div>
            </CardContent>
          </Card>
          
          {/* Observaciones */}
          <Card>
            <CardHeader>
              <CardTitle>Observaciones</CardTitle>
            </CardHeader>
            <CardContent>
              <textarea
                className="w-full min-h-[100px] p-3 rounded-md border border-input bg-background text-sm"
                placeholder="Ingrese observaciones adicionales..."
                value={observaciones}
                onChange={(e) => setObservaciones(e.target.value)}
              />
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
