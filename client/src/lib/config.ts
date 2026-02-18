// Configuración centralizada de la aplicación

export const APP_CONFIG = {
  // URL base de la API
  API_BASE_URL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1',
  
  // Tiempo de sesión en minutos
  SESSION_TIMEOUT: 30,
  
  // Configuración de paginación
  PAGINATION: {
    DEFAULT_PAGE_SIZE: 20,
    PAGE_SIZES: [10, 20, 50, 100],
  },
  
  // Configuración de moneda
  CURRENCY: {
    CODE: 'PEN',
    SYMBOL: 'S/',
    DECIMALS: 2,
  },
  
  // Configuración de IGV
  TAXES: {
    IGV_PERCENTAGE: 18,
    RETENTION_PERCENTAGE: 3,
  },
  
  // Tipos de comprobantes
  COMPROBANTE_TYPES: {
    FACTURA: '01',
    BOLETA: '03',
    NOTA_CREDITO: '07',
    NOTA_DEBITO: '08',
  },
  
  // Formas de pago
  PAYMENT_METHODS: {
    CONTADO: 'CONTADO',
    CREDITO: 'CREDITO',
  },
  
  // Métodos de pago específicos
  PAYMENT_TYPES: {
    EFECTIVO: 'EFECTIVO',
    TARJETA: 'TARJETA',
    TRANSFERENCIA: 'TRANSFERENCIA',
    YAPE: 'YAPE',
    PLIN: 'PLIN',
  },
  
  // Estados de comprobantes
  COMPROBANTE_STATUS: {
    PENDIENTE: 'PENDIENTE',
    EMITIDO: 'EMITIDO',
    ANULADO: 'ANULADO',
    ERROR: 'ERROR',
  },
  
  // Roles del sistema
  ROLES: {
    SUPERADMIN: 1,
    ADMIN: 2,
    USER: 3,
    VENDEDOR: 4,
    ALMACENERO: 5,
    CONTADOR: 6,
    CAJERO: 7,
  },
  
  // Nombres de roles
  ROLE_NAMES: {
    1: 'Super Administrador',
    2: 'Administrador',
    3: 'Usuario',
    4: 'Vendedor',
    5: 'Almacenero',
    6: 'Contador',
    7: 'Cajero',
  },
  
  // Códigos de roles
  ROLE_CODES: {
    1: 'SUPERADMIN',
    2: 'ADMIN',
    3: 'USER',
    4: 'VENDEDOR',
    5: 'ALMACENERO',
    6: 'CONTADOR',
    7: 'CAJERO',
  },
  
  // Recursos y permisos
  RESOURCES: {
    ALL: 'all',
    VENTAS: 'ventas',
    PRODUCTOS: 'productos',
    CLIENTES: 'clientes',
    CONFIGURACION: 'configuracion',
    USUARIOS: 'usuarios',
    ROLES: 'roles',
    REPORTES: 'reportes',
  },
  
  // Acciones de permisos
  PERMISSION_ACTIONS: {
    READ: 'R',
    WRITE: 'W',
    DELETE: 'D',
  },
  
  // Configuración de localStorage
  STORAGE_KEYS: {
    TOKEN: 'auth_token',
    USER: 'auth_user',
    PERMISOS: 'auth_permisos',
    THEME: 'vite-ui-theme',
  },
  
  // Configuración de fechas
  DATE_FORMATS: {
    DISPLAY: 'dd/MM/yyyy',
    API: 'yyyy-MM-dd',
    DATETIME: 'dd/MM/yyyy HH:mm',
  },
  
  // Configuración de validación
  VALIDATION: {
    RUC_LENGTH: 11,
    DNI_LENGTH: 8,
    PHONE_MIN_LENGTH: 9,
    PASSWORD_MIN_LENGTH: 6,
  },
  
   // Configuración de notificaciones
   NOTIFICATIONS: {
     AUTO_HIDE_DURATION: 5000, // 5 segundos
     MAX_VISIBLE: 3,
   },

   // Configuración de inventario
   INVENTORY: {
     DEFAULT_MIN_STOCK: 10,
   },
} as const;