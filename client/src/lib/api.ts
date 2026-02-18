import { APP_CONFIG } from './config'

const API_BASE_URL = APP_CONFIG.API_BASE_URL

interface RequestOptions extends RequestInit {
  token?: string
}

// Evento global para manejar sesión expirada
export const AUTH_EVENTS = {
  SESSION_EXPIRED: 'auth:session_expired',
  TOKEN_INVALID: 'auth:token_invalid'
}

export async function apiClient<T>(
  endpoint: string,
  options: RequestOptions = {}
): Promise<T> {
  const { token, ...restOptions } = options

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((restOptions.headers as Record<string, string>) || {}),
  }

  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...restOptions,
    headers,
  })

  if (!response.ok) {
    let errorMessage = 'Error desconocido'
    let errorCode = ''
    
    try {
      const contentType = response.headers.get('content-type')
      if (contentType && contentType.includes('application/json')) {
        const errorData = await response.json()
        console.error('🔍 API Error:', {
          status: response.status,
          statusText: response.statusText,
          url: response.url,
          error: errorData
        })
        
        // Manejar específicamente errores de autenticación
        if (response.status === 401) {
          errorCode = errorData.code || 'TOKEN_INVALID'
          errorMessage = errorData.message || 'Tu sesión ha expirado. Por favor, vuelve a iniciar sesión.'
          
          // Emitir evento para que el AuthContext maneje el logout
          if (errorCode === 'TOKEN_EXPIRED') {
            window.dispatchEvent(new CustomEvent(AUTH_EVENTS.SESSION_EXPIRED, { 
              detail: { message: errorMessage }
            }))
          } else if (errorCode === 'TOKEN_INVALID') {
            window.dispatchEvent(new CustomEvent(AUTH_EVENTS.TOKEN_INVALID, { 
              detail: { message: errorMessage }
            }))
          }
        } else {
          // FastAPI 422 retorna: {detail: [{loc:[], msg:"", type:""}]}
          if (errorData.detail) {
            if (Array.isArray(errorData.detail)) {
              errorMessage = errorData.detail.map((e: any) => `${e.loc?.join('.') || 'field'}: ${e.msg}`).join('; ')
            } else {
              errorMessage = errorData.detail
            }
          } else {
            errorMessage = errorData.error || errorData.message || JSON.stringify(errorData)
          }
        }
      } else {
        errorMessage = await response.text()
      }
    } catch {
      errorMessage = `HTTP ${response.status}: ${response.statusText}`
    }
    
    throw new Error(errorMessage)
  }

  if (response.status === 204) {
    return null as T
  }

  return response.json()
}

export interface UsuarioLoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  usuario: {
    id: number;
    username: string;
    email: string | null;
    nombres: string | null;
    apellidos: string | null;
    activo: boolean;
    empresa_id: string | null;
    rol_id: number | null;
  };
}

export interface UsuarioResponse {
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

export interface PermisosUsuario {
  usuario_id?: number;
  username?: string;
  rol_id?: number;
  rol_codigo?: string;
  rol_nombre?: string;
  all?: string;
  ventas?: string;
  productos?: string;
  clientes?: string;
  configuracion?: string;
  usuarios?: string;
  roles?: string;
  reportes?: string;
  nivel_acceso?: number;
  [key: string]: string | number | undefined;
}

export interface RolResponse {
  id: number;
  codigo: string;
  nombre: string;
  descripcion: string | null;
  permisos: PermisosUsuario;
  nivel_acceso: number;
  activo: boolean;
}

export interface CreateRolRequest {
  codigo: string;
  nombre: string;
  descripcion?: string;
  permisos: PermisosUsuario;
  nivel_acceso: number;
  activo?: boolean;
}

export const authApi = {
  login: (username: string, password: string) =>
    apiClient<UsuarioLoginResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),

  register: (data: { username: string; password: string; email?: string; nombres?: string; apellidos?: string; empresa_id: string }) =>
    apiClient<UsuarioResponse>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  me: (token: string) =>
    apiClient<UsuarioResponse>('/auth/me', {
      token,
    }),

  refresh: (refresh_token: string) =>
    apiClient<UsuarioLoginResponse>('/auth/refresh', {
      method: 'POST',
      body: JSON.stringify({ refresh_token }),
    }),
}

export const rolesApi = {
  listarRoles: (token: string) =>
    apiClient<RolResponse[]>('/roles/', {
      token,
    }),

  getRol: (token: string, rolId: number) =>
    apiClient<RolResponse>(`/roles/${rolId}`, {
      token,
    }),

  getRolPorCodigo: (token: string, codigo: string) =>
    apiClient<RolResponse>(`/roles/codigo/${codigo}`, {
      token,
    }),

  buscarRoles: (token: string, query: string) =>
    apiClient<RolResponse[]>(`/roles/buscar?q=${encodeURIComponent(query)}`, {
      token,
    }),

  crearRol: (token: string, data: CreateRolRequest) =>
    apiClient<RolResponse>('/roles', {
      method: 'POST',
      token,
      body: JSON.stringify(data),
    }),

  actualizarRol: (token: string, rolId: number, data: Partial<CreateRolRequest>) =>
    apiClient<RolResponse>(`/roles/${rolId}`, {
      method: 'PUT',
      token,
      body: JSON.stringify(data),
    }),

  eliminarRol: (token: string, rolId: number) =>
    apiClient<void>(`/roles/${rolId}`, {
      method: 'DELETE',
      token,
    }),

  actualizarPermisosRol: (token: string, rolId: number, permisos: PermisosUsuario) =>
    apiClient<RolResponse>(`/roles/${rolId}/permisos`, {
      method: 'PUT',
      token,
      body: JSON.stringify({ permisos }),
    }),

  getPermisosRol: (token: string, rolId: number) =>
    apiClient<PermisosUsuario>(`/roles/${rolId}/permisos`, {
      token,
    }),

  asignarRolUsuario: (token: string, usuarioId: number, rolId: number) =>
    apiClient<{ message: string }>(`/usuarios/${usuarioId}/roles/${rolId}`, {
      method: 'POST',
      token,
    }),

  quitarRolUsuario: (token: string, usuarioId: number, rolId: number) =>
    apiClient<{ message: string }>(`/usuarios/${usuarioId}/roles/${rolId}`, {
      method: 'DELETE',
      token,
    }),

  getRolesUsuario: (token: string, usuarioId: number) =>
    apiClient<RolResponse[]>(`/usuarios/${usuarioId}/roles`, {
      token,
    }),
}

export interface UsuarioListResponse {
  items: UsuarioResponse[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export interface CreateUsuarioRequest {
  username: string;
  email?: string;
  password: string;
  empresa_id: string;
  nombres?: string;
  apellidos?: string;
  tipo_documento?: string;
  numero_documento?: string;
  rol_id?: number;
  rol_codigo?: string;
  activo?: boolean;
}

export const usuariosApi = {
  listarUsuarios: (token: string, empresaId: string, page: number = 1, limit: number = 20) => {
    let url = `/usuarios?page=${page}&limit=${limit}`;
    // Solo agregar empresa_id si no está vacío
    if (empresaId && empresaId.trim() !== '') {
      url += `&empresa_id=${empresaId}`;
    }
    return apiClient<UsuarioListResponse>(url, { token });
  },

  getUsuario: (token: string, id: number) =>
    apiClient<UsuarioResponse>(`/usuarios/${id}`, {
      token,
    }),

  crearUsuario: (token: string, data: CreateUsuarioRequest) =>
    apiClient<UsuarioResponse>('/usuarios', {
      method: 'POST',
      token,
      body: JSON.stringify(data),
    }),

  actualizarUsuario: (token: string, id: number, data: Partial<CreateUsuarioRequest>) =>
    apiClient<UsuarioResponse>(`/usuarios/${id}`, {
      method: 'PUT',
      token,
      body: JSON.stringify(data),
    }),

  desactivarUsuario: (token: string, id: number) =>
    apiClient<void>(`/usuarios/${id}`, {
      method: 'DELETE',
      token,
    }),

  buscarUsuarios: (token: string, query: string, empresaId?: string) => {
    const params = new URLSearchParams({ q: query });
    if (empresaId) params.append('empresa_id', empresaId);
    return apiClient<UsuarioResponse[]>(`/usuarios/buscar?${params}`, {
      token,
    });
  },

  listarUsuariosCompletos: (token: string, page: number = 1, limit: number = 20) =>
    apiClient<UsuarioListResponse>(`/usuarios/todos?page=${page}&limit=${limit}`, {
      token,
    }),

  asignarRolUsuarioPorCodigo: (token: string, usuarioId: number, rolCodigo: string) =>
    apiClient<{ message: string }>(`/usuarios/${usuarioId}/roles?rol_codigo=${encodeURIComponent(rolCodigo)}`, {
      method: 'POST',
      token,
    }),
}

export interface PermisoVerificadoResponse {
  tiene_permiso: boolean;
  permiso: string;
  recurso: string;
}

export const permisosApi = {
  getMisPermisos: (token: string) =>
    apiClient<PermisosUsuario>('/usuarios/me/permisos', {
      token,
    }),

  verificarPermiso: (token: string, permiso: string) =>
    apiClient<PermisoVerificadoResponse>(`/usuarios/me/permisos/${permiso}`, {
      token,
    }),
}

// Respuesta real del backend (array directo)
export interface ProductoResponse {
  id: number;
  codigo: string;
  descripcion: string;
  precio_venta: number;        // Backend usa precio_venta
  stock_actual: number;        // Backend usa stock_actual
  unidad_medida: string;
  empresa_id: string;
  activo: boolean;
  tipo_producto: 'BIEN' | 'SERVICIO';
  es_servicio: boolean;
  created_at: string;
  updated_at: string | null;
}

// El backend retorna array directo, no estructura paginada
export type ProductoListResponse = ProductoResponse[];

export interface ClienteResponse {
  id: number;
  tipo_documento: string;
  numero_documento: string;
  razon_social: string;
  nombre_comercial: string | null;
  direccion: string;
  telefono: string | null;
  email: string | null;
  empresa_id: string;
  activo: boolean;
  created_at: string;
  updated_at: string | null;
}

// El backend retorna array directo, no estructura paginada
export type ClienteListResponse = ClienteResponse[];

export interface ProveedorResponse {
  id: number;
  codigo: string | null;
  ruc: string;
  razon_social: string;
  nombre_comercial: string | null;
  direccion: string;
  ubigeo: string | null;
  telefono: string | null;
  email: string | null;
  contacto_nombre: string | null;
  contacto_cargo: string | null;
  contacto_telefono: string | null;
  contacto_email: string | null;
  banco: string | null;
  cuenta_bancaria: string | null;
  cuenta_interbancaria: string | null;
  moneda_preferida: string;
  dias_credito: number;
  limite_credito: number;
  calificacion: number;
  tipo_proveedor: string | null;
  observaciones: string | null;
  empresa_id: string;
  activo: boolean;
  created_at: string;
  updated_at: string | null;
}

// El backend retorna array directo, no estructura paginada
export type ProveedorListResponse = ProveedorResponse[];

export interface SucursalResponse {
  id: number;
  nombre: string;
  direccion: string;
  telefono: string | null;
  empresa_id: string;
  activo: boolean;
  series?: SerieResponse[];
  created_at: string;
  updated_at: string | null;
}

export interface SerieResponse {
  id: number;
  serie: string;
  tipo_comprobante: string;
  numero_inicial: number;
  numero_actual: number;
  sucursal_id: number;
  activo: boolean;
  created_at: string;
  updated_at: string | null;
}

export interface ComprobanteItem {
  producto_id: number;
  cantidad: number;
  precio_unitario: number;
  descripcion?: string;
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

export interface ComprobanteResponse {
  id: number;
  serie_numero: string;
  tipo_comprobante: string;
  cliente_id: number;
  sucursal_id: number;
  fecha_emision: string;
  subtotal: number;
  igv: number;
  total: number;
  estado: string;
  estado_sunat?: string;
  observaciones?: string;
  created_at: string;
  updated_at: string | null;
}

export interface EmpresaResponse {
  id: string;
  ruc: string;
  razon_social: string;
  nombre_comercial: string;
  direccion: string;
  telefono: string;
  email: string;
  activo: boolean;
  created_at: string;
  updated_at: string | null;
}

export interface EmpresaListResponse {
  items: EmpresaResponse[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export const productosApi = {
  listarProductos: (
    token: string, 
    empresaId: string, 
    page: number = 1, 
    limit: number = 20, 
    search?: string,
    tipoProducto?: 'BIEN' | 'SERVICIO' | null,
    esServicio?: boolean | null
  ) => {
    const params = new URLSearchParams({
      empresa_id: empresaId,
      page: page.toString(),
      limit: limit.toString(),
    });
    
    if (search) {
      params.append('q', search);
    }
    
    if (tipoProducto) {
      params.append('tipo_producto', tipoProducto);
    }
    
    if (esServicio !== null && esServicio !== undefined) {
      params.append('es_servicio', esServicio.toString());
    }
    
    // El backend retorna array directo, no estructura paginada
    return apiClient<ProductoResponse[]>(`/productos?${params}`, {
      token,
    });
  },

  getProducto: (token: string, id: number) =>
    apiClient<ProductoResponse>(`/productos/${id}`, {
      token,
    }),

  crearProducto: (token: string, data: Omit<ProductoResponse, 'id' | 'created_at' | 'updated_at' | 'activo'>) =>
    apiClient<ProductoResponse>('/productos', {
      method: 'POST',
      token,
      body: JSON.stringify(data),
    }),

  actualizarProducto: (token: string, id: number, data: Partial<ProductoResponse>) =>
    apiClient<ProductoResponse>(`/productos/${id}`, {
      method: 'PUT',
      token,
      body: JSON.stringify(data),
    }),

  buscarPorBarcode: (token: string, codigoBarras: string, empresaId: string) =>
    apiClient<ProductoResponse>(`/productos/barcode/${codigoBarras}?empresa_id=${empresaId}`, {
      token,
    }),

  eliminarProducto: (token: string, id: number) =>
    apiClient<void>(`/productos/${id}`, {
      method: 'DELETE',
      token,
    }),
}

export const clientesApi = {
  listarClientes: (token: string, empresaId: string, page: number = 1, limit: number = 20, search?: string, orden?: 'ASC' | 'DESC') => {
    const params = new URLSearchParams({
      empresa_id: empresaId,
      page: page.toString(),
      limit: limit.toString(),
    });
    
    if (search) {
      params.append('q', search);
    }
    if (orden) {
      params.append('orden', orden);
    }
    
    return apiClient<ClienteListResponse>(`/clientes?${params}`, {
      token,
    });
  },

  getCliente: (token: string, id: number) =>
    apiClient<ClienteResponse>(`/clientes/${id}`, {
      token,
    }),

  crearCliente: (token: string, data: Omit<ClienteResponse, 'id' | 'created_at' | 'updated_at' | 'activo'>) =>
    apiClient<ClienteResponse>('/clientes', {
      method: 'POST',
      token,
      body: JSON.stringify(data),
    }),

  actualizarCliente: (token: string, id: number, data: Partial<ClienteResponse>) =>
    apiClient<ClienteResponse>(`/clientes/${id}`, {
      method: 'PUT',
      token,
      body: JSON.stringify(data),
    }),

  eliminarCliente: (token: string, id: number) =>
    apiClient<void>(`/clientes/${id}`, {
      method: 'DELETE',
      token,
    }),
}

export const proveedoresApi = {
  listarProveedores: (token: string, empresaId: string, page: number = 1, limit: number = 20, search?: string, orden?: 'ASC' | 'DESC') => {
    const params = new URLSearchParams({
      empresa_id: empresaId,
      page: page.toString(),
      limit: limit.toString(),
    });
    
    if (search) {
      params.append('q', search);
    }
    if (orden) {
      params.append('orden', orden);
    }
    
    return apiClient<ProveedorListResponse>(`/proveedores?${params}`, {
      token,
    });
  },

  getProveedor: (token: string, id: number) =>
    apiClient<ProveedorResponse>(`/proveedores/${id}`, {
      token,
    }),

  crearProveedor: (token: string, data: Omit<ProveedorResponse, 'id' | 'created_at' | 'updated_at' | 'activo'>) =>
    apiClient<ProveedorResponse>('/proveedores', {
      method: 'POST',
      token,
      body: JSON.stringify(data),
    }),

  actualizarProveedor: (token: string, id: number, data: Partial<ProveedorResponse>) =>
    apiClient<ProveedorResponse>(`/proveedores/${id}`, {
      method: 'PUT',
      token,
      body: JSON.stringify(data),
    }),

  eliminarProveedor: (token: string, id: number) =>
    apiClient<void>(`/proveedores/${id}`, {
      method: 'DELETE',
      token,
    }),

  activarProveedor: (token: string, id: number) =>
    apiClient<ProveedorResponse>(`/proveedores/${id}/activar`, {
      method: 'PATCH',
      token,
    }),

  desactivarProveedor: (token: string, id: number) =>
    apiClient<ProveedorResponse>(`/proveedores/${id}/desactivar`, {
      method: 'PATCH',
      token,
    }),
}

export const sucursalesApi = {
  listarSucursales: (token: string) =>
    apiClient<SucursalResponse[]>('/sucursales/', {
      token,
    }),

  getSucursal: (token: string, id: number) =>
    apiClient<SucursalResponse>(`/sucursales/${id}`, {
      token,
    }),

  getSeriesSucursal: (token: string, sucursalId: number) =>
    apiClient<SerieResponse[]>(`/sucursales/${sucursalId}/series`, {
      token,
    }),
}

export const comprobantesApi = {
  listarComprobantes: (
    token: string, 
    empresaId: string, 
    page: number = 1, 
    limit: number = 20,
    filters?: {
      cliente_ruc?: string;
      estado?: string;
      tipo_comprobante?: string;
    }
  ) => {
    let url = `/comprobantes?page=${page}&limit=${limit}`;
    // Solo agregar empresa_id si no está vacío
    if (empresaId && empresaId.trim() !== '') {
      url += `&empresa_id=${empresaId}`;
    }
    if (filters) {
      if (filters.cliente_ruc) url += `&cliente_ruc=${filters.cliente_ruc}`;
      if (filters.estado) url += `&estado=${filters.estado}`;
      if (filters.tipo_comprobante) url += `&tipo_comprobante=${filters.tipo_comprobante}`;
    }
    return apiClient<{ items: ComprobanteResponse[]; total: number; page: number; limit: number; pages: number }>(
      url,
      { token }
    );
  },

  getComprobante: (token: string, id: number) =>
    apiClient<ComprobanteResponse>(`/comprobantes/${id}`, {
      token,
    }),

  crearComprobante: (token: string, data: CreateComprobanteRequest) =>
    apiClient<{success: boolean; message: string; data: ComprobanteResponse & {pdf_url?: string}}>('/comprobantes', {
      method: 'POST',
      token,
      body: JSON.stringify(data),
    }),

  anularComprobante: (token: string, id: number) =>
    apiClient<void>(`/comprobantes/${id}`, {
      method: 'DELETE',
      token,
    }),

  editarComprobante: (token: string, id: number, data: Partial<Omit<CreateComprobanteRequest, 'empresa_id'>>) =>
    apiClient<ComprobanteResponse>(`/comprobantes/${id}`, {
      method: 'PUT',
      token,
      body: JSON.stringify(data),
    }),

  enviarComprobanteSunat: (token: string, id: number) =>
    apiClient<{ success: boolean; message: string; data: { comprobante_id: number; estado: string } }>(`/comprobantes/${id}/enviar-sunat`, {
      method: 'POST',
      token,
    }),

  consultarEstadoSunat: (token: string, id: number) =>
    apiClient<{ success: boolean; data: { estado_sunat: string; } }>(`/comprobantes/${id}/estado-sunat`, {
      token,
    }),

  descargarPDF: (token: string, id: number): string => {
    const baseUrl = API_BASE_URL;
    return `${baseUrl}/comprobantes/${id}/descargar-pdf`;
  },
}

// ============================================================================
// API de Series de Comprobantes
// ============================================================================

export interface SerieComprobanteResponse {
  id: number;
  empresa_id: string;
  sucursal_id: number;
  tipo_comprobante: string;
  serie: string;
  numero_inicial: number;
  numero_actual: number;
  por_defecto: boolean;
  es_contingencia: boolean;
  activo: boolean;
  created_at: string;
  updated_at?: string;
}

export interface SerieComprobanteCreate {
  serie: string;
  tipo_comprobante: string;
  numero_inicial: number;
  sucursal_id: number;
}

export const seriesComprobantesApi = {
  listarSeries: (
    token: string,
    empresaId?: string,
    tipoComprobante?: string,
    sucursalId?: number,
    activo?: boolean
  ) => {
    const params = new URLSearchParams();
    if (empresaId) params.append('empresa_id', empresaId);
    if (tipoComprobante) params.append('tipo_comprobante', tipoComprobante);
    if (sucursalId) params.append('sucursal_id', sucursalId.toString());
    if (activo !== undefined) params.append('activo', activo.toString());
    
    return apiClient<SerieComprobanteResponse[]>(`/series-comprobantes/?${params}`, {
      token,
    });
  },

  getSerie: (token: string, id: number) =>
    apiClient<SerieComprobanteResponse>(`/series-comprobantes/${id}`, {
      token,
    }),

  crearSerie: (token: string, data: SerieComprobanteCreate) =>
    apiClient<SerieComprobanteResponse>('/series-comprobantes/', {
      method: 'POST',
      token,
      body: JSON.stringify(data),
    }),

  actualizarSerie: (token: string, id: number, data: Partial<SerieComprobanteCreate>) =>
    apiClient<SerieComprobanteResponse>(`/series-comprobantes/${id}`, {
      method: 'PUT',
      token,
      body: JSON.stringify(data),
    }),

  eliminarSerie: (token: string, id: number) =>
    apiClient<void>(`/series-comprobantes/${id}`, {
      method: 'DELETE',
      token,
    }),
}

export const empresasApi = {
  listarEmpresas: (token: string, page: number = 1, limit: number = 20, search?: string) => {
    const params = new URLSearchParams({
      page: page.toString(),
      limit: limit.toString(),
    });
    
    if (search) {
      params.append('q', search);
    }
    
    return apiClient<EmpresaListResponse>(`/empresas?${params}`, {
      token,
    });
  },

  getEmpresa: (token: string, id: string) =>
    apiClient<EmpresaResponse>(`/empresas/${id}`, {
      token,
    }),

  buscarEmpresaPorRuc: (token: string, ruc: string) =>
    apiClient<EmpresaResponse[]>(`/empresas?ruc=${ruc}`, {
      token,
    }),

  buscarEmpresaPorId: (token: string, id: string) =>
    apiClient<EmpresaResponse[]>(`/empresas?id=${id}`, {
      token,
    }),

  buscarEmpresa: (token: string, query: string) => {
    // Detectar si es UUID (formato: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx)
    const uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
    // Detectar si es RUC (11 dígitos numéricos)
    const rucRegex = /^\d{11}$/;
    
    if (uuidRegex.test(query)) {
      return apiClient<EmpresaResponse[]>(`/empresas?id=${query}`, { token });
    } else if (rucRegex.test(query)) {
      return apiClient<EmpresaResponse[]>(`/empresas?ruc=${query}`, { token });
    } else {
      // Búsqueda por texto
      return apiClient<EmpresaResponse[]>(`/empresas?q=${encodeURIComponent(query)}`, { token });
    }
  },

  crearEmpresa: (token: string, data: Omit<EmpresaResponse, 'id' | 'created_at' | 'updated_at' | 'activo'>) =>
    apiClient<EmpresaResponse>('/empresas', {
      method: 'POST',
      token,
      body: JSON.stringify(data),
    }),

  actualizarEmpresa: (token: string, id: string, data: Partial<EmpresaResponse>) =>
    apiClient<EmpresaResponse>(`/empresas/${id}`, {
      method: 'PUT',
      token,
      body: JSON.stringify(data),
    }),

  eliminarEmpresa: (token: string, id: string) =>
    apiClient<void>(`/empresas/${id}`, {
      method: 'DELETE',
      token,
    }),
}

// ============================================================================
// API de Items de Gasto (NIIF - Separados de productos)
// ============================================================================

export interface ItemGastoResponse {
  id: number;
  empresa_id: string;
  codigo: string;
  descripcion: string;
  descripcion_corta?: string;
  categoria_gasto: string;
  cuenta_contable?: string;
  centro_costo?: string;
  precio_estimado: number;
  codigo_afectacion_igv: string;
  unidad_medida: string;
  observaciones?: string;
  activo: boolean;
  created_at: string;
  updated_at?: string;
}

export interface CategoriaGastoResponse {
  codigo: string;
  nombre: string;
  descripcion: string;
  ejemplos: string[];
}

export const itemsGastoApi = {
  listarItemsGasto: (
    token: string,
    empresaId: string,
    page: number = 1,
    limit: number = 20,
    categoria?: string | boolean,
    q?: string
  ) => {
    const params = new URLSearchParams({
      empresa_id: empresaId,
      page: page.toString(),
      limit: limit.toString(),
    });
    if (categoria && typeof categoria === 'string') params.append('categoria', categoria);
    if (q) params.append('q', q);
    
    return apiClient<{ items: ItemGastoResponse[]; data: ItemGastoResponse[]; total: number; page: number; page_size: number }>(
      `/items-gasto?${params}`,
      { token }
    );
  },

  getItemGasto: (token: string, id: number) =>
    apiClient<{ success: boolean; data: ItemGastoResponse }>(`/items-gasto/${id}`, {
      token,
    }),

  crearItemGasto: (token: string, data: Omit<ItemGastoResponse, 'id' | 'created_at' | 'updated_at' | 'activo'>) =>
    apiClient<{ success: boolean; message: string; data: ItemGastoResponse }>('/items-gasto', {
      method: 'POST',
      token,
      body: JSON.stringify(data),
    }),

  actualizarItemGasto: (token: string, id: number, data: Partial<ItemGastoResponse>) =>
    apiClient<{ success: boolean; message: string; data: ItemGastoResponse }>(`/items-gasto/${id}`, {
      method: 'PUT',
      token,
      body: JSON.stringify(data),
    }),

  eliminarItemGasto: (token: string, id: number) =>
    apiClient<{ success: boolean; message: string }>(`/items-gasto/${id}`, {
      method: 'DELETE',
      token,
    }),

  listarCategoriasGasto: (token: string) =>
    apiClient<{ success: boolean; data: CategoriaGastoResponse[] }>('/items-gasto/categorias/listado', {
      token,
    }),
}

export interface ReporteMetrica {
  label: string;
  value: string;
  change: string;
}

export interface ReporteDisponible {
  id: number;
  title: string;
  description: string;
  lastUpdated: string;
  status: 'actualizado' | 'pendiente';
}

export interface ReporteVentasMensual {
  mes: string;
  ventas: number;
}

export interface ReporteDistribucionClientes {
  tipo: string;
  cantidad: number;
  porcentaje: number;
}

export const reportesApi = {
  getMetricas: (token: string, empresaId: string) =>
    apiClient<ReporteMetrica[]>(`/reportes/metricas?empresa_id=${empresaId}`, {
      token,
    }),

  getReportesDisponibles: (token: string) =>
    apiClient<ReporteDisponible[]>('/reportes/disponibles', {
      token,
    }),

  getVentasMensual: (token: string, empresaId: string, year: number = new Date().getFullYear()) =>
    apiClient<ReporteVentasMensual[]>(`/reportes/ventas-mensual?empresa_id=${empresaId}&year=${year}`, {
      token,
    }),

  getDistribucionClientes: (token: string, empresaId: string) =>
    apiClient<ReporteDistribucionClientes[]>(`/reportes/distribucion-clientes?empresa_id=${empresaId}`, {
      token,
    }),
}

// ============================================================================
// API de Compras - Integración con endpoint /compras
// ============================================================================

export interface CompraItem {
  tipo_item: 'PRODUCTO' | 'GASTO';
  producto_id?: number;
  referencia_id?: number;
  cantidad: number;
  precio_unitario: number;
  valor_unitario?: number;
  descripcion?: string;
  codigo_afectacion_igv?: string;
  descuento?: number;
  subtotal?: number;
  total_igv?: number;
  total_linea?: number;
  cuenta_contable?: string;
  centro_costo?: string;
}

export interface CompraResponse {
  id: number;
  serie: string;
  numero: string;
  fecha_emision: string;
  razon_social_proveedor: string;
  importe_total: number;
  estado: string;
  estado_pago: string;
  anulado: boolean;
}

export interface CompraDetailResponse {
  id: number;
  empresa_id: string;
  sucursal_id: number;
  proveedor_id: number;
  tipo_comprobante: string;
  serie: string;
  numero: string;
  fecha_emision: string;
  importe_total: number;
  estado: string;
  estado_pago: string;
  anulado: boolean;
  observaciones?: string;
  forma_pago?: string;
  moneda?: string;
  tipo_cambio?: number;
  orden_compra?: string;
  guia_remision?: string;
  created_at: string;
  updated_at?: string;
}

export interface CreateCompraRequest {
  empresa_id: string;
  sucursal_id: number;
  proveedor_id: number;
  tipo_comprobante: string;
  serie: string;
  numero: string;
  fecha_emision: string;
  total_gravado: number;
  total_igv: number;
  importe_total: number;
  items: CompraItem[];
  moneda?: string;
  tipo_cambio?: number;
  forma_pago?: string;
  observaciones?: string;
  orden_compra?: string;
  guia_remision?: string;
  fecha_recepcion?: string;
  fecha_vencimiento?: string;
  detraccion_aplicable?: boolean;
  monto_detraccion?: number;
}

export const comprasApi = {
  listarCompras: (
    token: string,
    empresaId: string,
    page: number = 1,
    limit: number = 20,
    filters?: {
      q?: string;
      tipo_compra?: string;
      estado?: string;
      fecha_desde?: string;
      fecha_hasta?: string;
      proveedor_ruc?: string;
    }
  ) => {
    let url = `/compras?empresa_id=${empresaId}&page=${page}&limit=${limit}`;
    if (filters) {
      if (filters.q) url += `&q=${encodeURIComponent(filters.q)}`;
      if (filters.tipo_compra) url += `&tipo_compra=${filters.tipo_compra}`;
      if (filters.estado) url += `&estado=${filters.estado}`;
      if (filters.fecha_desde) url += `&fecha_desde=${filters.fecha_desde}`;
      if (filters.fecha_hasta) url += `&fecha_hasta=${filters.fecha_hasta}`;
      if (filters.proveedor_ruc) url += `&proveedor_ruc=${filters.proveedor_ruc}`;
    }
    return apiClient<any[]>(url, { token });
  },

  getCompra: (token: string, id: number) =>
    apiClient<CompraDetailResponse>(`/compras/${id}`, {
      token,
    }),

  crearCompra: (token: string, data: CreateCompraRequest) =>
    apiClient<CompraDetailResponse>('/compras', {
      method: 'POST',
      token,
      body: JSON.stringify(data),
    }),

  actualizarCompra: (token: string, id: number, data: Partial<CreateCompraRequest>) =>
    apiClient<CompraDetailResponse>(`/compras/${id}`, {
      method: 'PUT',
      token,
      body: JSON.stringify(data),
    }),

  anularCompra: (token: string, id: number) =>
    apiClient<void>(`/compras/${id}`, {
      method: 'DELETE',
      token,
    }),

  getDetallesCompra: (token: string, id: number) =>
    apiClient<any[]>(`/compras/${id}/detalles`, {
      token,
    }),

  listarComprasPorProveedor: (
    token: string,
    proveedorId: number,
    empresaId: string,
    page: number = 1,
    limit: number = 20
  ) => {
    const params = new URLSearchParams({
      empresa_id: empresaId,
      page: page.toString(),
      limit: limit.toString(),
    });

    return apiClient<CompraResponse[]>(`/compras/proveedor/${proveedorId}?${params}`, {
      token,
    });
  },
}

// ============================================================================
// API de Dashboard - Estadísticas consolidadas
// ============================================================================

export interface DashboardEstadisticas {
  success: boolean;
  data: {
    facturacion: {
      ventas_totales: number;
      ventas_mes: number;
      ventas_semana: number;
      comprobantes_total: number;
      aceptados: number;
      rechazados: number;
      pendientes: number;
      anulados: number;
      tasa_exito: number;
      comprobantes_recientes: Array<{
        id: number;
        serie_numero: string;
        tipo_comprobante: string;
        cliente: string;
        total: number;
        estado: string;
        estado_sunat: string;
        fecha_emision: string | null;
        created_at: string | null;
      }>;
    };
    clientes: {
      total: number;
      nuevos_mes: number;
    };
    productos: {
      total: number;
      bajo_stock: number;
      sin_stock: number;
    };
    sistema: {
      empresas: number;
      usuarios: number;
      roles: number;
      sucursales: number;
      series: number;
      is_superadmin: boolean;
    };
    alertas: Array<{
      tipo: string;
      mensaje: string;
      accion: string;
      link: string;
    }>;
  };
}

export interface NotificacionResponse {
  success: boolean;
  data: {
    conteo: number;
    notificaciones: Array<{
      id: string;
      tipo: 'error' | 'warning' | 'info' | 'success';
      titulo: string;
      mensaje: string;
      conteo: number;
      link: string;
      icono: string;
      prioridad: number;
      fecha: string | null;
    }>;
  };
}

export const dashboardApi = {
  obtenerEstadisticas: (token: string) =>
    apiClient<DashboardEstadisticas>('/dashboard/estadisticas', {
      token,
    }),
  obtenerNotificaciones: (token: string) =>
    apiClient<NotificacionResponse>('/dashboard/notificaciones', {
      token,
    }),
}
