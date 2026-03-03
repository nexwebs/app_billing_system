import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectItem, SelectTrigger, SelectValue, SelectContent } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { Search, Plus, Trash2, Save, Printer, ArrowLeft } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { toast } from '@/lib/toast';
import { clientesApi, productosApi, comprobantesApi, sucursalesApi, seriesComprobantesApi, type SerieResponse, type SerieComprobanteResponse } from '@/lib/api';
import { APP_CONFIG } from '@/lib/config';
import { PDFViewer } from '@/components/PDFViewer';

interface Producto {
  id: number;
  codigo: string;
  nombre: string;
  descripcion: string;
  precio_unitario: number;
  stock: number;
  unidad_medida: string;
}

interface Cliente {
  id: number;
  numero_documento: string;
  razon_social: string;
  tipo_documento: string;
  direccion: string;
  telefono: string;
  email: string;
}

interface ItemFactura {
  id: string;
  producto_id: number;
  codigo: string;
  nombre: string;
  cantidad: number;
  precio_unitario: number;
  descuento: number;
  subtotal: number;
}

interface Pago {
  metodo: string;
  monto: number;
  referencia?: string;
}

interface Caja {
  id: number;
  codigo: string;
  nombre: string;
  estado: string;
  saldo_actual: number;
  moneda: string;
}

export function NuevaFacturaPage() {
  const navigate = useNavigate();
  const { user, token } = useAuth();
  
  const [cliente, setCliente] = useState<Cliente | null>(null);
  const [busquedaCliente, setBusquedaCliente] = useState('');
  const [clientes, setClientes] = useState<Cliente[]>([]);
  const [mostrarBusquedaClientes, setMostrarBusquedaClientes] = useState(false);
  
  const [productos, setProductos] = useState<Producto[]>([]);
  const [busquedaProducto, setBusquedaProducto] = useState('');
  const [mostrarBusquedaProductos, setMostrarBusquedaProductos] = useState(false);
  
  const [items, setItems] = useState<ItemFactura[]>([]);
  
  const [tipoComprobante, setTipoComprobante] = useState<string>(APP_CONFIG.COMPROBANTE_TYPES.FACTURA);
  const [serie, setSerie] = useState('F001');
  const [series, setSeries] = useState<string[]>(['F001']);
  const [seriesData, setSeriesData] = useState<SerieComprobanteResponse[]>([]);
  const [sucursales, setSucursales] = useState<any[]>([]);
  const [sucursalId, setSucursalId] = useState<number>(1);
  const [numero, setNumero] = useState('');
  const [numeroSiguiente, setNumeroSiguiente] = useState<number>(1);
  const [fechaEmision, setFechaEmision] = useState(new Date().toISOString().split('T')[0]);
  const [fechaVencimiento, setFechaVencimiento] = useState(new Date().toISOString().split('T')[0]);
  const [moneda, setMoneda] = useState<string>(APP_CONFIG.CURRENCY.CODE);
  const [formaPago, setFormaPago] = useState<string>(APP_CONFIG.PAYMENT_METHODS.CONTADO);
  
  const [pagos, setPagos] = useState<Pago[]>([
    { metodo: 'EFECTIVO', monto: 0, referencia: '' }
  ]);
  const [montoPagado, setMontoPagado] = useState(0);
  const [vuelto, setVuelto] = useState(0);

  // Estado para cajas
  const [cajas, setCajas] = useState<Caja[]>([]);
  const [cajaSeleccionada, setCajaSeleccionada] = useState<number | null>(null);
  const [cargandoCajas, setCargandoCajas] = useState(false);
  
  const [cargando, setCargando] = useState(false);
  const [facturaCreada, setFacturaCreada] = useState<{id: number, pdf_url?: string} | null>(null);
  
  // Estados para el visor de PDF
  const [pdfViewerOpen, setPdfViewerOpen] = useState(false);
  const [pdfUrl, setPdfUrl] = useState<string>('');
  const [pdfFileName, setPdfFileName] = useState<string>('');
  
  // El precio unitario mostrado es CON IGV (precio venta al público)
  // Por eso calculamos: valor = precio / 1.18, igv = valor * 0.18
  const IGV_TASA = 0.18;
  
  const subtotal = items.reduce((sum, item) => {
    // Valor sin IGV = precio_con_igv / 1.18
    const valorSinIgv = item.subtotal / (1 + IGV_TASA);
    return sum + valorSinIgv;
  }, 0);
  
  const igv = items.reduce((sum, item) => {
    // IGV = subtotal * 0.18
    const valorSinIgv = item.subtotal / (1 + IGV_TASA);
    return sum + (valorSinIgv * IGV_TASA);
  }, 0);
  
  const total = items.reduce((sum, item) => sum + item.subtotal, 0);
  
  // Cargar cajas abiertas cuando el método de pago es efectivo/contado
  useEffect(() => {
    const cargarCajasAbiertas = async () => {
      if (!token) return;

      // Verificar si hay algún pago en efectivo o es contado
      const tieneEfectivo = pagos.some(p => p.metodo === 'EFECTIVO') || formaPago === 'CONTADO';

      if (tieneEfectivo && cajas.length === 0) {
        setCargandoCajas(true);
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
              setCajaSeleccionada(cajasAbiertas[0].id);
            }
          }
        } catch (error) {
          console.error('Error cargando cajas:', error);
        } finally {
          setCargandoCajas(false);
        }
      }
    };

    cargarCajasAbiertas();
  }, [token, formaPago, pagos]);

  // Actualizar monto de pago automáticamente al total (para contado)
  useEffect(() => {
    if (formaPago === 'CONTADO' && total > 0) {
      setPagos([{ metodo: 'EFECTIVO', monto: total, referencia: '' }]);
      setMontoPagado(total);
      setVuelto(0);
    }
  }, [total, formaPago]);
  
  const verVistaPrevia = () => {
    if (!token) {
      toast.error('Debe crear la factura primero');
      return;
    }
    
    if (facturaCreada && facturaCreada.id) {
      // Abrir el PDF real del backend en nueva pestaña
      const pdfUrl = comprobantesApi.descargarPDF(token, facturaCreada.id);
      window.open(pdfUrl, '_blank');
    } else {
      // Si no se ha creado la factura aún, mostrar resumen simple
      const resumen = `
RESUMEN DE FACTURA:

Cliente: ${cliente?.razon_social || 'No seleccionado'}
Tipo: ${tipoComprobante === '01' ? 'Factura' : 'Boleta'}
Serie: ${serie}-${numero}

Items:
${items.map(item => `- ${item.nombre} x${item.cantidad} = S/ ${item.subtotal.toFixed(2)}`).join('\n')}

Subtotal: S/ ${subtotal.toFixed(2)}
IGV (18%): S/ ${igv.toFixed(2)}
Total: S/ ${total.toFixed(2)}

Pago: ${formaPago}
Monto pagado: S/ ${montoPagado.toFixed(2)}
Vuelto: S/ ${vuelto.toFixed(2)}

Presione "Guardar Factura" primero para generar el PDF oficial.
      `.trim();
      
      alert(resumen);
    }
  };
  
  useEffect(() => {
    calcularVuelto();
  }, [pagos, total]);

  useEffect(() => {
    const cargarSucursalesYSeries = async () => {
      if (!token || !user?.empresa_id) return;
      
      try {
        const sucursalesData = await sucursalesApi.listarSucursales(token);
        setSucursales(sucursalesData);
        
        if (sucursalesData.length > 0) {
          const primeraSucursal = sucursalesData[0];
          setSucursalId(primeraSucursal.id);
          
          // Cargar series para el tipo de comprobante actual
          await cargarSeries(primeraSucursal.id);
        }
      } catch (error) {
        console.error('Error cargando sucursales y series:', error);
      }
    };
    
    cargarSucursalesYSeries();
  }, [token, user?.empresa_id]);

  // Cargar series cuando cambia el tipo de comprobante
  const cargarSeries = async (sucursalIdNum?: number) => {
    if (!token || !user?.empresa_id) return;
    
    const sucId = sucursalIdNum || sucursalId;
    
    try {
      const seriesData = await seriesComprobantesApi.listarSeries(
        token,
        user.empresa_id,
        tipoComprobante,
        sucId,
        true
      );
      
      setSeriesData(seriesData);
      
      if (seriesData.length > 0) {
        // Auto-seleccionar la primera serie disponible
        const seriesDisponibles = seriesData.map((s) => s.serie);
        setSeries(seriesDisponibles);
        setSerie(seriesData[0].serie);
        const siguienteNum = seriesData[0].numero_actual + 1;
        setNumeroSiguiente(siguienteNum);
        setNumero(siguienteNum.toString().padStart(8, '0'));
      } else {
        // Fallback si no hay series
        setSeries([]);
        setSerie('');
        setNumero('');
        toast.warning(`No hay series configuradas para ${tipoComprobante === '01' ? 'Factura' : 'Boleta'}`);
      }
    } catch (error) {
      console.error('Error cargando series:', error);
    }
  };

  // Actualizar series cuando cambia el tipo de comprobante
  useEffect(() => {
    if (sucursalId && tipoComprobante) {
      cargarSeries();
    }
  }, [tipoComprobante]);
  
  // Actualizar número cuando cambia la serie seleccionada
  useEffect(() => {
    if (seriesData.length > 0 && serie) {
      const serieSeleccionada = seriesData.find(s => s.serie === serie);
      if (serieSeleccionada) {
        const siguienteNum = serieSeleccionada.numero_actual + 1;
        setNumeroSiguiente(siguienteNum);
        setNumero(siguienteNum.toString().padStart(8, '0'));
      }
    }
  }, [serie, seriesData]);
  
  const calcularVuelto = () => {
    const totalPagado = pagos.reduce((sum, pago) => sum + pago.monto, 0);
    setMontoPagado(totalPagado);
    setVuelto(Math.max(0, totalPagado - total));
  };
  
  const buscarClientes = async () => {
    if (!busquedaCliente.trim() || !user?.empresa_id || !token) return;
    
    try {
      const response = await clientesApi.listarClientes(token, user.empresa_id, 1, 20, busquedaCliente);
      // Mapear ClienteResponse a la interfaz Cliente local
      const clientesMapeados: Cliente[] = (response || []).map((c: any) => ({
        id: c.id,
        numero_documento: c.numero_documento,
        razon_social: c.razon_social,
        tipo_documento: c.tipo_documento,
        direccion: c.direccion || '',
        telefono: c.telefono || '',
        email: c.email || '',
      }));
      setClientes(clientesMapeados);
      setMostrarBusquedaClientes(true);
    } catch (error) {
      console.error('Error buscando clientes:', error);
      toast.error('Error al buscar clientes');
    }
  };
  
  const buscarProductos = async () => {
    if (!busquedaProducto.trim() || !user?.empresa_id || !token) return;
    
    try {
      const response = await productosApi.listarProductos(token, user.empresa_id, 1, 20, busquedaProducto);
      // Mapear campos del backend a la interfaz del frontend
      const productosMapeados: Producto[] = (response || []).map((p: any) => ({
        id: p.id,
        codigo: p.codigo,
        nombre: p.descripcion || '',  // Backend usa 'descripcion'
        descripcion: p.descripcion,
        precio_unitario: Number(p.precio_venta),  // Backend usa 'precio_venta'
        stock: Number(p.stock_actual),  // Backend usa 'stock_actual'
        unidad_medida: p.unidad_medida || 'NIU',
      }));
      setProductos(productosMapeados);
      setMostrarBusquedaProductos(true);
    } catch (error) {
      console.error('Error buscando productos:', error);
      toast.error('Error al buscar productos');
    }
  };
  
  const agregarProducto = (producto: Producto) => {
    const nuevoItem: ItemFactura = {
      id: Date.now().toString(),
      producto_id: producto.id,
      codigo: producto.codigo,
      nombre: producto.nombre,
      cantidad: 1,
      precio_unitario: producto.precio_unitario,
      descuento: 0,
      subtotal: producto.precio_unitario
    };
    
    setItems([...items, nuevoItem]);
    setMostrarBusquedaProductos(false);
    setBusquedaProducto('');
  };
  
  const actualizarCantidad = (id: string, cantidad: number) => {
    if (cantidad < 1) return;
    
    setItems(items.map(item => {
      if (item.id === id) {
        const subtotal = (item.precio_unitario * cantidad) - item.descuento;
        return { ...item, cantidad, subtotal };
      }
      return item;
    }));
  };
  
  const actualizarDescuento = (id: string, descuento: number) => {
    setItems(items.map(item => {
      if (item.id === id) {
        const subtotal = (item.precio_unitario * item.cantidad) - descuento;
        return { ...item, descuento, subtotal };
      }
      return item;
    }));
  };
  
  const eliminarItem = (id: string) => {
    setItems(items.filter(item => item.id !== id));
  };
  
  const agregarMetodoPago = () => {
    setPagos([...pagos, { metodo: 'EFECTIVO', monto: 0, referencia: '' }]);
  };
  
  const actualizarPago = (index: number, campo: keyof Pago, valor: any) => {
    const nuevosPagos = [...pagos];
    nuevosPagos[index] = { ...nuevosPagos[index], [campo]: valor };
    setPagos(nuevosPagos);
  };
  
  const eliminarPago = (index: number) => {
    if (pagos.length === 1) return;
    setPagos(pagos.filter((_, i) => i !== index));
  };
  
  const crearFactura = async () => {
    console.log('[crearFactura] Iniciando creación de factura...');
    console.log('[crearFactura] Cliente:', cliente);
    console.log('[crearFactura] Items:', items);
    console.log('[crearFactura] Total:', total, 'MontoPagado:', montoPagado);
    
    if (!cliente) {
      console.log('[crearFactura] ERROR: No hay cliente seleccionado');
      toast.error('Seleccione un cliente');
      return;
    }
    
    if (items.length === 0) {
      console.log('[crearFactura] ERROR: No hay items');
      toast.error('Agregue al menos un producto');
      return;
    }
    
    if (montoPagado < total) {
      console.log('[crearFactura] ERROR: Monto pagado insuficiente');
      toast.error('El monto pagado es menor al total');
      return;
    }

    // Validar que se haya seleccionado una caja para pagos en efectivo/contado
    const tieneEfectivo = pagos.some(p => p.metodo === 'EFECTIVO') || formaPago === 'CONTADO';
    if (tieneEfectivo && !cajaSeleccionada) {
      console.log('[crearFactura] ERROR: No hay caja seleccionada');
      toast.error('Debe seleccionar una caja para registrar el pago en efectivo');
      return;
    }

    if (!token) {
      console.log('[crearFactura] ERROR: No hay token');
      toast.error('No hay token de autenticación');
      return;
    }

    setCargando(true);
    
    try {
      // Usar la sucursal del estado que se cargó desde series
      let sucursalIdValor = sucursalId;
      
      if (!sucursalIdValor) {
        console.log('[crearFactura] Buscando sucursal...');
        const sucursalesData = await sucursalesApi.listarSucursales(token);
        if (sucursalesData.length > 0) {
          sucursalIdValor = sucursalesData[0].id;
          setSucursalId(sucursalIdValor);
        } else {
          toast.error('No hay sucursales configuradas');
          setCargando(false);
          return;
        }
      }
      
      const facturaData: any = {
        tipo_comprobante: tipoComprobante,
        cliente_id: cliente.id,
        sucursal_id: sucursalIdValor,
        items: items.map(item => ({
          producto_id: item.producto_id,
          cantidad: item.cantidad,
          precio_unitario: item.precio_unitario,
          descripcion: item.nombre
        })),
        forma_pago: '01', // Contado por defecto
        tipo_pago: formaPago,
        observaciones: `Factura creada desde frontend - Total: ${APP_CONFIG.CURRENCY.SYMBOL} ${total.toFixed(APP_CONFIG.CURRENCY.DECIMALS)}`
      };

      // Agregar caja_id si hay pago en efectivo
      if (cajaSeleccionada) {
        facturaData.caja_id = cajaSeleccionada;
      }
      
      console.log('[crearFactura] Enviando datos:', facturaData);
      const response = await comprobantesApi.crearComprobante(token, facturaData);
      console.log('[crearFactura] Respuesta:', response);
      
      if (response && response.success) {
        const serieNumero = response.data.serie_numero;
        const facturaId = response.data.id;
        const estadoSunat = response.data.estado_sunat;
        
        // Notificación detallada de factura creada
        if (estadoSunat === 'ACEPTADO') {
          toast.success(`Comprobante ${serieNumero} emitido y aceptado por SUNAT`, {
            description: `Total: ${APP_CONFIG.CURRENCY.SYMBOL} ${total.toLocaleString('es-PE', { minimumFractionDigits: 2 })} | Cliente: ${cliente?.razon_social || cliente?.nombre}`,
            duration: 6000,
            action: {
              label: 'Ver PDF',
              onClick: () => {
                // Abrir el visor de PDF si está disponible
                if (pdfViewerOpen) {
                  document.getElementById('pdf-viewer-dialog')?.click();
                }
              }
            }
          });
        } else if (estadoSunat === 'PENDIENTE') {
          toast.info(`Comprobante ${serieNumero} generado`, {
            description: `Pendiente de envío a SUNAT. Total: ${APP_CONFIG.CURRENCY.SYMBOL} ${total.toLocaleString('es-PE', { minimumFractionDigits: 2 })}`,
            duration: 5000
          });
        } else {
          toast.success(`Factura ${serieNumero} creada exitosamente`, {
            description: `Total: ${APP_CONFIG.CURRENCY.SYMBOL} ${total.toLocaleString('es-PE', { minimumFractionDigits: 2 })}`,
            duration: 5000
          });
        }
        
        // Descargar PDF con autenticación y mostrar en visor embebido
        try {
          const baseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
          const pdfResponse = await fetch(`${baseUrl}/api/v1/comprobantes/${facturaId}/descargar-pdf`, {
            headers: {
              'Authorization': `Bearer ${token}`
            }
          });
          
          if (pdfResponse.ok) {
            const pdfBlob = await pdfResponse.blob();
            const pdfObjectUrl = window.URL.createObjectURL(pdfBlob);
            
            // Guardar URL y abrir visor embebido (sin salir de la app)
            setPdfUrl(pdfObjectUrl);
            setPdfFileName(`${serieNumero}.pdf`);
            setPdfViewerOpen(true);
            
            // Guardar referencia para limpieza posterior
            setFacturaCreada({
              id: facturaId,
              pdf_url: pdfObjectUrl
            });
          } else {
            console.error('Error descargando PDF:', pdfResponse.status);
            toast.error('No se pudo descargar el PDF automáticamente');
          }
        } catch (pdfError) {
          console.error('Error descargando PDF:', pdfError);
          toast.error('Error al descargar el PDF');
        }
      } else {
        throw new Error('Respuesta inesperada del servidor');
      }
    } catch (error: any) {
      console.error('[crearFactura] Error:', error);
      toast.error(error.message || 'Error al crear la factura');
    } finally {
      setCargando(false);
    }
  };
  
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Nueva Factura</h1>
          <p className="text-muted-foreground">Crear nueva factura o boleta electrónica</p>
        </div>
        <div className="flex gap-2">
           <Button variant="outline" onClick={() => navigate('/facturas')}>
             <ArrowLeft className="mr-2 h-4 w-4" />
             Cancelar
           </Button>
           <Button 
             onClick={crearFactura} 
             disabled={cargando || !cliente || items.length === 0 || montoPagado < total || ((pagos.some(p => p.metodo === 'EFECTIVO') || formaPago === 'CONTADO') && !cajaSeleccionada)}
             className="bg-green-600 hover:bg-green-700"
           >
             <Save className="mr-2 h-4 w-4" />
             {cargando ? 'Creando...' : 'Crear Factura'}
           </Button>
        </div>
      </div>
      
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Columna izquierda - Información del cliente y cabecera */}
        <div className="lg:col-span-2 space-y-6">
          {/* Información del Cliente */}
          <Card>
            <CardHeader>
              <CardTitle>Información del Cliente</CardTitle>
              <CardDescription>Seleccione o busque un cliente</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex gap-2">
                <div className="flex-1">
                  <Label htmlFor="buscar-cliente">Buscar Cliente (RUC/DNI o Razón Social)</Label>
                  <div className="flex gap-2">
                    <Input
                      id="buscar-cliente"
                      placeholder="Ingrese RUC, DNI o nombre del cliente"
                      value={busquedaCliente}
                      onChange={(e) => setBusquedaCliente(e.target.value)}
                      onKeyPress={(e) => e.key === 'Enter' && buscarClientes()}
                    />
                    <Button onClick={buscarClientes}>
                      <Search className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </div>
              
              {mostrarBusquedaClientes && (
                <div className="border rounded-md p-2 max-h-60 overflow-y-auto">
                  {clientes.length === 0 ? (
                    <p className="text-sm text-muted-foreground p-2">No se encontraron clientes</p>
                  ) : (
                    clientes.map(clienteItem => (
                      <div
                        key={clienteItem.id}
                        className="p-2 hover:bg-accent cursor-pointer rounded-sm"
                        onClick={() => {
                          setCliente(clienteItem);
                          setMostrarBusquedaClientes(false);
                          setBusquedaCliente('');
                        }}
                      >
                        <div className="flex justify-between items-center">
                          <div>
                            <p className="font-medium">{clienteItem.razon_social}</p>
                            <p className="text-sm text-muted-foreground">
                              {clienteItem.tipo_documento === '6' ? 'RUC' : 'DNI'}: {clienteItem.numero_documento}
                            </p>
                          </div>
                          <Badge variant="outline">
                            {clienteItem.tipo_documento === '6' ? 'Empresa' : 'Persona'}
                          </Badge>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              )}
              
              {cliente && (
                <div className="border rounded-md p-4 bg-muted/50">
                  <div className="flex justify-between items-start">
                    <div>
                      <h3 className="font-semibold">{cliente.razon_social}</h3>
                      <p className="text-sm">
                        <span className="font-medium">Documento:</span> {cliente.tipo_documento === '6' ? 'RUC' : 'DNI'} {cliente.numero_documento}
                      </p>
                      <p className="text-sm">
                        <span className="font-medium">Dirección:</span> {cliente.direccion}
                      </p>
                      <p className="text-sm">
                        <span className="font-medium">Teléfono:</span> {cliente.telefono}
                      </p>
                      {cliente.email && (
                        <p className="text-sm">
                          <span className="font-medium">Email:</span> {cliente.email}
                        </p>
                      )}
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setCliente(null)}
                    >
                      Cambiar
                    </Button>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
          
          {/* Detalle de Productos */}
          <Card>
            <CardHeader>
              <CardTitle>Detalle de Productos</CardTitle>
              <CardDescription>Agregue productos a la factura</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex gap-2">
                <div className="flex-1">
                  <Label htmlFor="buscar-producto">Buscar Producto (Código o Nombre)</Label>
                  <div className="flex gap-2">
                    <Input
                      id="buscar-producto"
                      placeholder="Ingrese código o nombre del producto"
                      value={busquedaProducto}
                      onChange={(e) => setBusquedaProducto(e.target.value)}
                      onKeyPress={(e) => e.key === 'Enter' && buscarProductos()}
                    />
                    <Button onClick={buscarProductos}>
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
              
              <div className="border rounded-md">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Código</TableHead>
                      <TableHead>Producto</TableHead>
                      <TableHead className="text-right">Cantidad</TableHead>
                      <TableHead className="text-right">Precio Unit.</TableHead>
                      <TableHead className="text-right">Descuento</TableHead>
                      <TableHead className="text-right">Subtotal</TableHead>
                      <TableHead className="w-[50px]"></TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {items.length === 0 ? (
                      <TableRow>
                        <TableCell colSpan={7} className="text-center text-muted-foreground py-8">
                          No hay productos agregados
                        </TableCell>
                      </TableRow>
                    ) : (
                      items.map((item) => (
                        <TableRow key={item.id}>
                          <TableCell className="font-medium">{item.codigo}</TableCell>
                          <TableCell>{item.nombre}</TableCell>
                          <TableCell className="text-right">
                            <Input
                              type="number"
                              min="1"
                              value={item.cantidad}
                              onChange={(e) => actualizarCantidad(item.id, parseInt(e.target.value) || 1)}
                              className="w-20 text-right"
                            />
                          </TableCell>
                          <TableCell className="text-right">
                            S/ {item.precio_unitario.toFixed(2)}
                          </TableCell>
                          <TableCell className="text-right">
                            <Input
                              type="number"
                              min="0"
                              max={item.precio_unitario * item.cantidad}
                              value={item.descuento}
                              onChange={(e) => actualizarDescuento(item.id, parseFloat(e.target.value) || 0)}
                              className="w-24 text-right"
                            />
                          </TableCell>
                          <TableCell className="text-right font-medium">
                            S/ {item.subtotal.toFixed(2)}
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
          {/* Configuración de Factura */}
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
                  <SelectTrigger id="tipo-comprobante">
                    <SelectValue placeholder="Seleccionar tipo" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="01">Factura Electrónica</SelectItem>
                    <SelectItem value="03">Boleta Electrónica</SelectItem>
                    <SelectItem value="07">Nota de Crédito</SelectItem>
                    <SelectItem value="08">Nota de Débito</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="serie">Serie</Label>
                    <Select value={serie} onValueChange={setSerie}>
                      <SelectTrigger id="serie">
                        <SelectValue placeholder="Seleccionar serie" />
                      </SelectTrigger>
                      <SelectContent>
                        {series.map((s) => (
                          <SelectItem key={s} value={s}>{s}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="numero">Número</Label>
                  <Input
                    id="numero"
                    value={numero}
                    onChange={(e) => setNumero(e.target.value)}
                    placeholder="000001"
                  />
                </div>
              </div>
              
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="fecha-emision">Fecha Emisión</Label>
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
                  <SelectTrigger id="moneda">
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
                  <SelectTrigger id="forma-pago">
                    <SelectValue placeholder="Seleccionar forma de pago" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="CONTADO">Contado</SelectItem>
                    <SelectItem value="CREDITO">Crédito</SelectItem>
                  </SelectContent>
                </Select>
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
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Subtotal:</span>
                  <span className="font-medium">S/ {subtotal.toFixed(2)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">IGV (18%):</span>
                  <span className="font-medium">S/ {igv.toFixed(2)}</span>
                </div>
                <Separator />
                <div className="flex justify-between text-lg font-bold">
                  <span>Total:</span>
                  <span>S/ {total.toFixed(2)}</span>
                </div>
              </div>
            </CardContent>
          </Card>
          
          {/* Métodos de Pago */}
          <Card>
            <CardHeader>
              <div className="flex justify-between items-center">
                <CardTitle>Métodos de Pago</CardTitle>
                <Button variant="ghost" size="sm" onClick={agregarMetodoPago}>
                  <Plus className="h-4 w-4" />
                </Button>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              {pagos.map((pago, index) => (
                <div key={index} className="space-y-2 border rounded-md p-3">
                  <div className="flex justify-between items-center">
                    <Label>Método {index + 1}</Label>
                    {pagos.length > 1 && (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => eliminarPago(index)}
                      >
                        <Trash2 className="h-4 w-4 text-destructive" />
                      </Button>
                    )}
                  </div>
                  
                  <Select value={pago.metodo} onValueChange={(value) => actualizarPago(index, 'metodo', value)}>
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccionar método" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="EFECTIVO">Efectivo</SelectItem>
                      <SelectItem value="TARJETA">Tarjeta</SelectItem>
                      <SelectItem value="TRANSFERENCIA">Transferencia</SelectItem>
                      <SelectItem value="YAPE">Yape</SelectItem>
                      <SelectItem value="PLIN">Plin</SelectItem>
                    </SelectContent>
                  </Select>
                  
                  <div className="space-y-2">
                    <Label htmlFor={`monto-${index}`}>Monto</Label>
                    <Input
                      id={`monto-${index}`}
                      type="number"
                      min="0"
                      step="0.01"
                      value={pago.monto}
                      onChange={(e) => actualizarPago(index, 'monto', parseFloat(e.target.value) || 0)}
                      placeholder="0.00"
                    />
                  </div>
                  
                  {pago.metodo !== 'EFECTIVO' && (
                    <div className="space-y-2">
                      <Label htmlFor={`referencia-${index}`}>Referencia</Label>
                      <Input
                        id={`referencia-${index}`}
                        value={pago.referencia || ''}
                        onChange={(e) => actualizarPago(index, 'referencia', e.target.value)}
                        placeholder="Número de operación"
                      />
                    </div>
                  )}
                </div>
              ))}
              
              <div className="space-y-2 pt-4 border-t">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Total Pagado:</span>
                  <span className="font-medium">S/ {montoPagado.toFixed(2)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Vuelto:</span>
                  <span className="font-medium text-green-600">S/ {vuelto.toFixed(2)}</span>
                </div>
              </div>

              {/* Selector de Caja - Solo cuando hay pagos en efectivo */}
              {(pagos.some(p => p.metodo === 'EFECTIVO') || formaPago === 'CONTADO') && (
                <div className="space-y-2 pt-4 border-t">
                  <Label htmlFor="caja">Caja *</Label>
                  {cargandoCajas ? (
                    <div className="text-sm text-muted-foreground">Cargando cajas...</div>
                  ) : cajas.length === 0 ? (
                    <div className="text-sm text-red-600">
                      No hay cajas abiertas. Por favor, apertura una caja primero.
                    </div>
                  ) : (
                    <Select
                      value={cajaSeleccionada?.toString() || ''}
                      onValueChange={(value) => setCajaSeleccionada(parseInt(value))}
                    >
                      <SelectTrigger id="caja">
                        <SelectValue placeholder="Seleccionar caja" />
                      </SelectTrigger>
                      <SelectContent>
                        {cajas.map((caja) => (
                          <SelectItem key={caja.id} value={caja.id.toString()}>
                            {caja.nombre} (Saldo: {caja.moneda} {caja.saldo_actual.toFixed(2)})
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                </div>
              )}

              <div className="space-y-2 pt-4 border-t">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Total Pagado:</span>
                  <span className="font-medium">S/ {montoPagado.toFixed(2)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Vuelto:</span>
                  <span className="font-medium text-green-600">S/ {vuelto.toFixed(2)}</span>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Visor de PDF Embebido - Tipo SUNAT/Clave SOL */}
      <PDFViewer 
        pdfUrl={pdfUrl}
        fileName={pdfFileName}
        isOpen={pdfViewerOpen}
        onClose={() => {
          setPdfViewerOpen(false);
          // Limpiar URL del blob
          if (pdfUrl) {
            window.URL.revokeObjectURL(pdfUrl);
            setPdfUrl('');
          }
          // Redirigir a lista de facturas después de cerrar
          navigate('/facturas');
        }}
      />
    </div>
  );
}