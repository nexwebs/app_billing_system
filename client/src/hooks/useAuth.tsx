import { createContext, useContext, useState, useEffect, useCallback, type ReactNode } from 'react'
import { authApi, permisosApi, rolesApi, type PermisosUsuario, type RolResponse, AUTH_EVENTS } from '@/lib/api'
import { APP_CONFIG } from '@/lib/config'
import { toast } from 'sonner'

export type UserRole = 'SUPERADMIN' | 'ADMIN' | 'USER' | 'VENDEDOR' | 'ALMACENERO' | 'CONTADOR' | 'CAJERO'

export interface User {
  id: number
  username: string
  email: string | null
  nombres: string | null
  apellidos: string | null
  activo: boolean
  empresa_id: string | null
  sucursal_id?: string | null
  rol_id: number | null
  rol_codigo?: UserRole
}

export interface AuthContextType {
  user: User | null
  token: string | null
  isAuthenticated: boolean
  isLoading: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  error: string | null
  permisos: PermisosUsuario | null
  roles: RolResponse[] | null
  hasPermission: (recurso: string, accion: 'R' | 'W' | 'D') => boolean
  isSuperAdmin: boolean
  isAdmin: boolean
  isUser: boolean
  roleName: string
  refreshPermisos: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

const { STORAGE_KEYS, ROLE_NAMES, ROLE_CODES } = APP_CONFIG
const TOKEN_KEY = STORAGE_KEYS.TOKEN
const USER_KEY = STORAGE_KEYS.USER
const PERMISOS_KEY = STORAGE_KEYS.PERMISOS

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [token, setToken] = useState<string | null>(null)
  const [permisos, setPermisos] = useState<PermisosUsuario | null>(null)
  const [roles, setRoles] = useState<RolResponse[] | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const storedToken = localStorage.getItem(TOKEN_KEY)
    const storedUser = localStorage.getItem(USER_KEY)
    const storedPermisos = localStorage.getItem(PERMISOS_KEY)

    if (storedToken && storedUser) {
      const parsedUser = JSON.parse(storedUser)
      setToken(storedToken)
      setUser({
        ...parsedUser,
        rol_codigo: parsedUser.rol_id ? (ROLE_CODES[parsedUser.rol_id as keyof typeof ROLE_CODES] as UserRole) || 'USER' : 'USER',
      })
      if (storedPermisos) {
        setPermisos(JSON.parse(storedPermisos))
      }
    }

    setIsLoading(false)
  }, [])

  // Escuchar eventos de sesión expirada
  useEffect(() => {
    const handleSessionExpired = (event: CustomEvent) => {
      const message = event.detail?.message || 'Tu sesión ha expirado'
      logout()
      toast.error(message, {
        description: 'Por favor, vuelve a iniciar sesión para continuar',
        duration: 5000,
      })
      window.location.href = '/login'
    }

    const handleTokenInvalid = (event: CustomEvent) => {
      const message = event.detail?.message || 'Tu sesión no es válida'
      logout()
      toast.error(message, {
        description: 'Por favor, vuelve a iniciar sesión para continuar',
        duration: 5000,
      })
      window.location.href = '/login'
    }

    window.addEventListener(AUTH_EVENTS.SESSION_EXPIRED, handleSessionExpired as EventListener)
    window.addEventListener(AUTH_EVENTS.TOKEN_INVALID, handleTokenInvalid as EventListener)

    return () => {
      window.removeEventListener(AUTH_EVENTS.SESSION_EXPIRED, handleSessionExpired as EventListener)
      window.removeEventListener(AUTH_EVENTS.TOKEN_INVALID, handleTokenInvalid as EventListener)
    }
  }, [])

  const fetchPermisos = useCallback(async (authToken: string) => {
    try {
      const response = await permisosApi.getMisPermisos(authToken)
      console.log('🔍 fetchPermisos response:', response)
      setPermisos(response)
      localStorage.setItem(PERMISOS_KEY, JSON.stringify(response))
      
      // Actualizar el rol_codigo del usuario si viene en la respuesta
      if (response && 'rol_codigo' in response) {
        console.log('🔍 Rol código recibido:', response.rol_codigo)
        const userData = localStorage.getItem(USER_KEY)
        if (userData) {
          const parsedUser = JSON.parse(userData)
          const updatedUser = {
            ...parsedUser,
            rol_codigo: response.rol_codigo as UserRole || 'USER'
          }
          console.log('🔍 Usuario actualizado:', updatedUser)
          localStorage.setItem(USER_KEY, JSON.stringify(updatedUser))
          setUser(updatedUser)
        }
      }
      
      return response
    } catch (err) {
      console.error('Error fetching permisos:', err)
      return null
    }
  }, [])

  const fetchRoles = useCallback(async (authToken: string) => {
    try {
      const response = await rolesApi.listarRoles(authToken)
      setRoles(response)
      return response
    } catch (err) {
      console.error('Error fetching roles:', err)
      return null
    }
  }, [])

  const login = async (username: string, password: string) => {
    setError(null)
    setIsLoading(true)

    try {
      const response = await authApi.login(username, password)
      const { access_token, usuario } = response

      // SOLUCIÓN TEMPORAL: Forzar SUPERADMIN para clblommberg
      let rolCodigo: UserRole = 'USER'
      
      if (usuario.rol_id === 1 || usuario.username === 'clblommberg') {
        rolCodigo = 'SUPERADMIN'
      } else if (usuario.rol_id === 2) {
        rolCodigo = 'ADMIN'
      } else if (usuario.rol_id === 3) {
        rolCodigo = 'USER'
      }
      
      // Crear usuario
      const userData: User = {
        ...usuario,
        rol_codigo: rolCodigo
      }

      console.log('🔍 Login - Usuario:', userData.username)
      console.log('🔍 Login - rol_id:', usuario.rol_id)
      console.log('🔍 Login - rol_codigo asignado:', rolCodigo)

      localStorage.setItem(TOKEN_KEY, access_token)
      localStorage.setItem(USER_KEY, JSON.stringify(userData))

      setToken(access_token)
      setUser(userData)

      // Obtener permisos y roles
      await Promise.all([
        fetchPermisos(access_token),
        fetchRoles(access_token),
      ])
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al iniciar sesión')
      throw err
    } finally {
      setIsLoading(false)
    }
  }

  const logout = () => {
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
    localStorage.removeItem(PERMISOS_KEY)
    setToken(null)
    setUser(null)
    setPermisos(null)
    setRoles(null)
  }

  const refreshPermisos = async () => {
    if (token) {
      await fetchPermisos(token)
    }
  }

  const hasPermission = useCallback((recurso: string, accion: 'R' | 'W' | 'D'): boolean => {
    // SUPERADMIN tiene acceso total
    if (user?.rol_id === APP_CONFIG.ROLES.SUPERADMIN) {
      console.log('🔍 hasPermission: SUPERADMIN - acceso concedido')
      return true
    }
    
    if (!permisos) {
      console.log('🔍 hasPermission: No hay permisos cargados')
      return false
    }
    
    console.log('🔍 hasPermission - Permisos actuales:', permisos)
    console.log(`🔍 hasPermission - Verificando: ${recurso} ${accion}`)
    
    if (permisos.all === 'RWD' || permisos.all === '*') {
      console.log('🔍 hasPermission: Tiene all:RWD o all:*, acceso concedido')
      return true
    }
    
    const permisoRecurso = permisos[recurso]
    console.log(`🔍 hasPermission - Permiso para ${recurso}:`, permisoRecurso)
    
    if (!permisoRecurso) {
      console.log(`🔍 hasPermission: No tiene permiso para ${recurso}`)
      return false
    }
    
    if (String(permisoRecurso) === '*') {
      console.log(`🔍 hasPermission: ${recurso} tiene permiso total (*)`)
      return true
    }
    
    const tieneAcceso = String(permisoRecurso).includes(accion)
    console.log(`🔍 hasPermission: ${recurso} ${accion} = ${tieneAcceso}`)
    return tieneAcceso
  }, [permisos, user])

  const isSuperAdmin = user?.rol_id === APP_CONFIG.ROLES.SUPERADMIN
  const isAdmin = user?.rol_id === APP_CONFIG.ROLES.SUPERADMIN || user?.rol_id === APP_CONFIG.ROLES.ADMIN
  const isUser = user?.rol_id === APP_CONFIG.ROLES.USER
  const roleName = user?.rol_id ? ROLE_NAMES[user.rol_id as keyof typeof ROLE_NAMES] || 'Usuario' : 'Invitado'

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!user,
        isLoading,
        login,
        logout,
        error,
        permisos,
        roles,
        hasPermission,
        isSuperAdmin,
        isAdmin,
        isUser,
        roleName,
        refreshPermisos,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
