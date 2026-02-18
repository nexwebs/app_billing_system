// Modelos TypeScript basados en API_RESTFUL_ACTUAL.md

// ==================== AUTENTICACIÓN ====================
export interface UsuarioLoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  usuario: Usuario;
}

export interface Usuario {
  id: number;
  username: string;
  email: string | null;
  nombres: string | null;
  apellidos: string | null;
  activo: boolean;
  empresa_id: string | null;
  rol_id: number | null;
  requiere_cambio_password?: boolean;
  intentos_fallidos?: number;
  bloqueado_hasta?: string | null;
  ultimo_acceso?: string | null;
  created_at?: string;
  updated_at?: string | null;
}

// ==================== PERMISOS ====================
export interface PermisosUsuario {
  all?: string;
  ventas?: string;
  productos?: string;
  clientes?: string;
  configuracion?: string;
  usuarios?: string;
  roles?: string;
  reportes?: string;
  [key: string]: string | undefined;
}

// ==================== ROLES ====================
export interface Rol {
  id: number;
  codigo: string;
  nombre: string;
  descripcion: string | null;
  permisos: PermisosUsuario;
  nivel_acceso: number;
  activo: boolean;
}

// ==================== EMPRESAS ====================
export interface Empresa {
  id: string;
  ruc: string;
  razon_social: string;
  nombre_comercial: string;
  direccion: string;
  telefono: string;
  email: string;
  activo: boolean;
  created_at: string;
  updated_at?: string | null;
}

export interface EmpresaListResponse {
  items: Empresa[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

// ==================== CLIENTES ====================
// NOTA: El backend retorna array directo (no estructura paginada)
export interface Cliente {
  id: number;
  tipo_documento: string;
  numero_documento: string;
  razon_social: string;
  nombre_comercial: string;
  direccion: string;
  telefono: string;
  email: string;
  activo: boolean;
  empresa_id: string;
  created_at: string;
  updated_at?: string | null;
}

// El backend retorna Cliente[] directamente
export type ClienteListResponse = Cliente[];

// ==================== PRODUCTOS ====================
// NOTA: El backend retorna array directo (no estructura paginada)
export interface Producto {
  id: number;
  codigo: string;
  descripcion: string;
  unidad_medida: string;
  precio_unitario: number;
  precio_unitario_igv: number;
  igv: number;
  stock: number;
  stock_minimo: number;
  tipo_producto: 'BIEN' | 'SERVICIO';
  es_servicio: boolean;
  activo: boolean;
  empresa_id: string;
  categoria_id?: number | null;
  created_at: string;
  updated_at?: string | null;
}

// El backend retorna Producto[] directamente, no una estructura paginada
export type ProductoListResponse = Producto[];

// ==================== COMPROBANTES ====================
export interface Comprobante {
  id: number;
  serie_numero: string;
  tipo_comprobante: string;
  cliente_id: number;
  cliente?: Cliente;
  sucursal_id: number;
  fecha_emision: string;
  fecha_vencimiento?: string;
  total: number;
  igv: number;
  subtotal: number;
  estado_sunat: string;
  estado: string;
  xml_url?: string;
  pdf_url?: string;
  observaciones?: string;
  created_at: string;
  updated_at?: string | null;
}

export interface ComprobanteListResponse {
  items: Comprobante[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export interface ComprobanteItem {
  id?: number;
  producto_id: number;
  producto?: Producto;
  cantidad: number;
  precio_unitario: number;
  descripcion: string;
  subtotal: number;
  igv: number;
  total: number;
}

export interface CreateComprobanteRequest {
  tipo_comprobante: string;
  cliente_id: number;
  sucursal_id: number;
  items: ComprobanteItem[];
  forma_pago: string;
  tipo_pago: string;
  observaciones?: string;
}

// ==================== SUCURSALES ====================
export interface Sucursal {
  id: number;
  nombre: string;
  direccion: string;
  telefono: string;
  email: string;
  activo: boolean;
  empresa_id: string;
  created_at: string;
  updated_at?: string | null;
}

// ==================== SERIES ====================
export interface SerieComprobante {
  id: number;
  serie: string;
  numero_inicial: number;
  numero_actual: number;
  tipo_comprobante: string;
  activo: boolean;
  sucursal_id: number;
  empresa_id: string;
  created_at: string;
  updated_at?: string | null;
}

// ==================== DASHBOARD ====================
export interface DashboardStats {
  ventas_totales: number;
  facturas_emitidas: number;
  empresas_activas: number;
  usuarios_activos: number;
  tasa_exito_sunat: number;
  facturas_aceptadas: number;
  facturas_rechazadas: number;
  uptime_sistema: number;
  roles_configurados: number;
  permisos_activos: number;
  sucursales_totales: number;
  productos_registrados: number;
}

export interface ActividadSistema {
  id: number;
  empresa: string;
  accion: string;
  detalle: string;
  tiempo: string;
  created_at: string;
}

export interface DashboardResponse {
  estadisticas: DashboardStats;
  actividad_reciente: ActividadSistema[];
  ventas_recientes?: Comprobante[];
}

// ==================== PAGINACIÓN ====================
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

// ==================== ERRORES ====================
export interface ApiError {
  error: string;
  detail?: string;
  status_code: number;
}

export interface ValidationError {
  loc: (string | number)[];
  msg: string;
  type: string;
}

export interface HTTPValidationError {
  detail: ValidationError[];
}