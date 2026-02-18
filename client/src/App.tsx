import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'sonner';
import { ThemeProvider } from '@/contexts/ThemeContext';
import { AuthProvider } from '@/hooks/useAuth';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { DashboardLayout } from '@/components/layout/DashboardLayout';
import { LoginPage } from '@/pages/LoginPage';
import { SessionExpiredPage } from '@/pages/SessionExpiredPage';
import { DashboardPage } from '@/pages/DashboardPage';
import { FacturasPage } from '@/pages/FacturasPage';
import { StakeholdersPage } from '@/pages/StakeholdersPage';
import { ConfiguracionPage } from '@/pages/ConfiguracionPage';
import { ReportesPage } from '@/pages/ReportesPage';
import { UsuariosPage } from '@/pages/UsuariosPage';
import { ProductosPage } from '@/pages/ProductosPage';
import { NuevaFacturaPage } from '@/pages/NuevaFacturaPage';
import { EmpresasPage } from '@/pages/EmpresasPage';
import { RolesPage } from '@/pages/RolesPage';
import { NuevaCompraPage } from '@/pages/NuevaCompraPage';
import { ComprasPage } from '@/pages/ComprasPage';
import { CajaPage } from '@/pages/CajaPage';


function App() {
  return (
    <ThemeProvider defaultTheme="system" storageKey="vite-ui-theme">
      <AuthProvider>
        <BrowserRouter>
          <Toaster 
            position="top-right" 
            richColors 
            closeButton
            duration={5000}
          />
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/sesion-expirada" element={<SessionExpiredPage />} />
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <DashboardLayout />
                </ProtectedRoute>
              }
            >
              {/* Dashboard - accesible para todos */}
              <Route index element={<DashboardPage />} />
              
              {/* Facturas - requiere permiso de lectura en ventas */}
              <Route 
                path="facturas" 
                element={
                  <ProtectedRoute requiredPermission={{ resource: 'ventas', action: 'R' }}>
                    <FacturasPage />
                  </ProtectedRoute>
                } 
              />
              
              {/* Stakeholders (Clientes y Proveedores integrados) - requiere permiso de lectura en clientes */}
              <Route 
                path="stakeholders" 
                element={
                  <ProtectedRoute requiredPermission={{ resource: 'clientes', action: 'R' }}>
                    <StakeholdersPage />
                  </ProtectedRoute>
                } 
              />
              
               {/* Productos - requiere permiso de lectura en productos */}
               <Route 
                 path="productos" 
                 element={
                   <ProtectedRoute requiredPermission={{ resource: 'productos', action: 'R' }}>
                     <ProductosPage />
                   </ProtectedRoute>
                 } 
               />
               
                {/* Nueva Factura - requiere permiso de escritura en ventas */}
                <Route 
                  path="nueva-factura" 
                  element={
                    <ProtectedRoute requiredPermission={{ resource: 'ventas', action: 'W' }}>
                      <NuevaFacturaPage />
                    </ProtectedRoute>
                  } 
                />

                {/* Compras - requiere permiso de lectura en compras */}
                <Route 
                  path="compras" 
                  element={
                    <ProtectedRoute requiredPermission={{ resource: 'compras', action: 'R' }}>
                      <ComprasPage />
                    </ProtectedRoute>
                  } 
                />

                {/* Nueva Compra - requiere permiso de escritura en compras */}
                <Route 
                  path="nueva-compra" 
                  element={
                    <ProtectedRoute requiredPermission={{ resource: 'compras', action: 'W' }}>
                      <NuevaCompraPage />
                    </ProtectedRoute>
                  } 
                />
               
               {/* Configuración - requiere permiso de lectura en configuracion */}
              <Route 
                path="configuracion" 
                element={
                  <ProtectedRoute requiredPermission={{ resource: 'configuracion', action: 'R' }}>
                    <ConfiguracionPage />
                  </ProtectedRoute>
                } 
              />
              
              {/* Reportes - solo para ADMIN y SUPERADMIN */}
              <Route 
                path="reportes" 
                element={
                  <ProtectedRoute adminOnly>
                    <ReportesPage />
                  </ProtectedRoute>
                } 
              />
              
              {/* Usuarios - solo para SUPERADMIN */}
              <Route 
                path="usuarios" 
                element={
                  <ProtectedRoute superAdminOnly>
                    <UsuariosPage />
                  </ProtectedRoute>
                } 
              />
              
              {/* Empresas - solo para SUPERADMIN */}
              <Route 
                path="empresas" 
                element={
                  <ProtectedRoute superAdminOnly>
                    <EmpresasPage />
                  </ProtectedRoute>
                } 
              />

               {/* Roles - solo para SUPERADMIN */}
              <Route 
                path="roles" 
                element={
                  <ProtectedRoute superAdminOnly>
                    <RolesPage />
                  </ProtectedRoute>
                } 
              />

              {/* Caja y Bancos - requiere permiso de lectura en cajas */}
              <Route 
                path="caja" 
                element={
                  <ProtectedRoute requiredPermission={{ resource: 'cajas', action: 'R' }}>
                    <CajaPage />
                  </ProtectedRoute>
                } 
              />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
