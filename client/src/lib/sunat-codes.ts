/**
 * Códigos SUNAT Perú - Sistema de Facturación Electrónica
 * Basado en normativa SUNAT vigente
 */

// Tipos de Comprobantes
export const TIPOS_COMPROBANTE = {
  FACTURA: { codigo: '01', nombre: 'Factura', descripcion: 'Comprobante de pago con IGV' },
  BOLETA: { codigo: '03', nombre: 'Boleta', descripcion: 'Comprobante de pago sin RUC obligatorio' },
  NOTA_CREDITO: { codigo: '07', nombre: 'Nota de Crédito', descripcion: 'Anulación o descuento' },
  NOTA_DEBITO: { codigo: '08', nombre: 'Nota de Débito', descripcion: 'Ajuste aumento de valor' },
} as const;

// Códigos de Afectación al IGV
export const CODIGOS_AFECTACION_IGV = {
  GRAVADO: { codigo: '10', nombre: 'Gravado - Operación Onerosa', tasa: 18, descripcion: 'Aplica IGV 18%' },
  EXONERADO: { codigo: '20', nombre: 'Exonerado - Operación Onerosa', tasa: 0, descripcion: 'No aplica IGV (medicamentos, libros)' },
  INAFECTO: { codigo: '30', nombre: 'Inafecto - Operación Onerosa', tasa: 0, descripcion: 'No aplica IGV (exportación)' },
} as const;

// Categorías de Gasto según NIIF
export const CATEGORIAS_GASTO = {
  ADMINISTRATIVOS: { 
    codigo: 'GASTOS_ADMINISTRATIVOS', 
    nombre: 'Gastos Administrativos',
    descripcion: 'Útiles de oficina, papelería, materiales de escritorio',
    ejemplos: ['Papel A4', 'Toner', 'Lapiceros', 'Folders'],
    color: 'blue'
  },
  VENTAS: { 
    codigo: 'GASTOS_VENTAS', 
    nombre: 'Gastos de Ventas',
    descripcion: 'Transporte, comisiones, publicidad, viáticos',
    ejemplos: ['Transporte', 'Comisiones', 'Publicidad', 'Viáticos'],
    color: 'green'
  },
  OPERACION: { 
    codigo: 'GASTOS_OPERACION', 
    nombre: 'Gastos de Operación',
    descripcion: 'Servicios básicos, alquiler, mantenimiento',
    ejemplos: ['Luz', 'Agua', 'Internet', 'Alquiler'],
    color: 'orange'
  },
  OTROS: { 
    codigo: 'OTROS_GASTOS', 
    nombre: 'Otros Gastos',
    descripcion: 'Otros gastos operativos no clasificados',
    ejemplos: ['Capacitaciones', 'Seguros', 'Gastos bancarios'],
    color: 'gray'
  },
} as const;

// Cuentas Contables del PCGE para Gastos
export const CUENTAS_PCGE_GASTOS = {
  // 60 COMPRAS
  MERCADERIAS: { codigo: '60111', nombre: 'Mercaderías', categoria: 'Inventario' },
  PRODUCTOS_TERMINADOS: { codigo: '60121', nombre: 'Productos Terminados', categoria: 'Inventario' },
  MATERIAS_PRIMAS: { codigo: '60211', nombre: 'Materias Primas', categoria: 'Inventario' },
  ENVASES_EMBALAJES: { codigo: '60311', nombre: 'Envases y Embalajes', categoria: 'Inventario' },
  SUMINISTROS: { codigo: '60411', nombre: 'Suministros Diversos', categoria: 'Gasto' },
  COSTOS_VINCULADOS: { codigo: '60911', nombre: 'Costos Vinculados', categoria: 'Gasto' },
  
  // 62 GASTOS DE PERSONAL
  SALARIOS: { codigo: '62111', nombre: 'Remuneraciones', categoria: 'Personal' },
  BONIFICACIONES: { codigo: '62211', nombre: 'Bonificaciones', categoria: 'Personal' },
  BENEFICIOS_SOCIALES: { codigo: '62711', nombre: 'Beneficios Sociales', categoria: 'Personal' },
  
  // 63 SERVICIOS PRESTADOS POR TERCEROS
  TRANSPORTE: { codigo: '63111', nombre: 'Transporte', categoria: 'Servicios' },
  CORREOS: { codigo: '63211', nombre: 'Correos y Telégrafos', categoria: 'Servicios' },
  ENERGIA_ELECTRICA: { codigo: '63311', nombre: 'Energía Eléctrica', categoria: 'Servicios' },
  AGUA: { codigo: '63411', nombre: 'Agua', categoria: 'Servicios' },
  TELECOMUNICACIONES: { codigo: '63511', nombre: 'Telecomunicaciones', categoria: 'Servicios' },
  ALQUILERES: { codigo: '63611', nombre: 'Alquileres', categoria: 'Servicios' },
  MANTENIMIENTO: { codigo: '63711', nombre: 'Mantenimiento', categoria: 'Servicios' },
  
  // 64 TRIBUTOS
  IMPUESTO_PREDIAL: { codigo: '64111', nombre: 'Impuesto Predial', categoria: 'Tributos' },
  ARBITRIOS: { codigo: '64211', nombre: 'Arbitrios Municipales', categoria: 'Tributos' },
  
  // 65 OTROS GASTOS
  PUBLICIDAD: { codigo: '65111', nombre: 'Publicidad', categoria: 'Gestión' },
  REPRESENTACION: { codigo: '65211', nombre: 'Gastos de Representación', categoria: 'Gestión' },
  SERVICIOS_BANCARIOS: { codigo: '65311', nombre: 'Servicios Bancarios', categoria: 'Gestión' },
  SEGUROS: { codigo: '65411', nombre: 'Seguros', categoria: 'Gestión' },
  LICENCIAS: { codigo: '65511', nombre: 'Licencias y Derechos', categoria: 'Gestión' },
  LABORATORIO: { codigo: '65611', nombre: 'Gastos de Laboratorio', categoria: 'Gestión' },
  CAPACITACION: { codigo: '65711', nombre: 'Gastos de Capacitación', categoria: 'Gestión' },
  
  // 66 GASTOS DE VENTAS
  GASTOS_VENTAS_SUELDOS: { codigo: '66111', nombre: 'Gastos de Ventas - Sueldos', categoria: 'Ventas' },
  GASTOS_VENTAS_COMISIONES: { codigo: '66211', nombre: 'Gastos de Ventas - Comisiones', categoria: 'Ventas' },
} as const;

// Tipos de Detracción SUNAT
export const TIPOS_DETRACCION = {
  ADQUISICION_BIENES: { codigo: '001', descripcion: 'Adquisición de bienes', tasa: 12, montoMinimo: 700 },
  SERVICIOS_TRANSPORTE: { codigo: '002', descripcion: 'Servicios de transporte', tasa: 12, montoMinimo: 700 },
  SERVICIOS_TELECOM: { codigo: '003', descripcion: 'Servicios de telecomunicaciones', tasa: 12, montoMinimo: 700 },
  SERVICIOS_CONSTRUCCION: { codigo: '004', descripcion: 'Servicios de construcción', tasa: 12, montoMinimo: 700 },
  SERVICIOS_LIMPIEZA: { codigo: '005', descripcion: 'Servicios de limpieza', tasa: 12, montoMinimo: 700 },
  SERVICIOS_VIGILANCIA: { codigo: '006', descripcion: 'Servicios de vigilancia', tasa: 12, montoMinimo: 700 },
  SERVICIOS_ASESORIA: { codigo: '007', descripcion: 'Servicios de asesoría', tasa: 12, montoMinimo: 700 },
  SERVICIOS_MANTENIMIENTO: { codigo: '008', descripcion: 'Servicios de mantenimiento', tasa: 12, montoMinimo: 700 },
  SERVICIOS_PUBLICIDAD: { codigo: '009', descripcion: 'Servicios de publicidad', tasa: 12, montoMinimo: 700 },
  SERVICIOS_ALMACENAMIENTO: { codigo: '010', descripcion: 'Servicios de almacenamiento', tasa: 12, montoMinimo: 700 },
} as const;

// Funciones auxiliares
export const getCategoriaGastoLabel = (codigo: string): string => {
  const categoria = Object.values(CATEGORIAS_GASTO).find(c => c.codigo === codigo);
  return categoria?.nombre || codigo;
};

export const getCategoriaGastoColor = (codigo: string): string => {
  const categoria = Object.values(CATEGORIAS_GASTO).find(c => c.codigo === codigo);
  return categoria?.color || 'gray';
};

export const getCuentaPCGELabel = (codigo: string): string => {
  const cuenta = Object.values(CUENTAS_PCGE_GASTOS).find(c => c.codigo === codigo);
  return cuenta ? `${cuenta.codigo} - ${cuenta.nombre}` : codigo;
};

export const calcularDetraccion = (monto: number, codigoTipo: string = '001'): { aplicable: boolean; montoDetraccion: number; montoNeto: number } => {
  const tipo = Object.values(TIPOS_DETRACCION).find(t => t.codigo === codigoTipo);
  if (!tipo || monto < tipo.montoMinimo) {
    return { aplicable: false, montoDetraccion: 0, montoNeto: monto };
  }
  const montoDetraccion = monto * (tipo.tasa / 100);
  return {
    aplicable: true,
    montoDetraccion: Math.round(montoDetraccion * 100) / 100,
    montoNeto: Math.round((monto - montoDetraccion) * 100) / 100,
  };
};
