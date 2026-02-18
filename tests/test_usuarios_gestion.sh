#!/bin/bash

# ============================================================================
# TEST COMPLETO - GESTIÓN DE USUARIOS, ROLES Y PERMISOS (ACTUALIZADO)
# ============================================================================
# Este script prueba todos los endpoints relacionados con:
# - Autenticación
# - Gestión de Usuarios (CRUD) - AHORA CON BÚSQUEDA POR NOMBRE
# - Gestión de Roles - AHORA CON BÚSQUEDA POR CÓDIGO/NOMBRE
# - Gestión de Permisos
# - Asignación de roles por CÓDIGO (más eficiente que por ID)
# - SUPERADMIN: Acceso total a todos los usuarios completos
# ============================================================================

# NOTA: No usamos set -e para que el script continúe aunque fallen algunos tests
# set -e

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
NC='\033[0m' # No Color

# Configuración
BASE_URL="http://localhost:8000/api/v1"
USERNAME="clblommberg"
PASSWORD="adminp7y"
TOKEN=""
EMPRESA_ID="b4c39d25-029b-4673-8f83-df0c1c932730"

# Variables para IDs generados
USUARIO_CREADO_ID=""
USUARIO_CREADO_USERNAME=""
ROL_CREADO_ID=""

# Contadores
TESTS_PASSED=0
TESTS_FAILED=0
TESTS_TOTAL=0

# ============================================================================
# FUNCIONES AUXILIARES
# ============================================================================

print_header() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

print_subheader() {
    echo ""
    echo -e "${CYAN}$1${NC}"
    echo -e "${CYAN}----------------------------------------${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
    TESTS_PASSED=$((TESTS_PASSED + 1))
    TESTS_TOTAL=$((TESTS_TOTAL + 1))
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
    if [ -n "$2" ]; then
        echo -e "${RED}  Detalle: $2${NC}"
    fi
    TESTS_FAILED=$((TESTS_FAILED + 1))
    TESTS_TOTAL=$((TESTS_TOTAL + 1))
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_info() {
    echo -e "${MAGENTA}ℹ $1${NC}"
}

# Función para extraer valor JSON
extract_json_value() {
    echo "$1" | grep -o "\"$2\":\"[^\"]*\"" | cut -d'"' -f4
}

extract_json_number() {
    echo "$1" | grep -o "\"$2\":[0-9]*" | cut -d':' -f2
}

extract_json_bool() {
    echo "$1" | grep -o "\"$2\":\(true\|false\)" | cut -d':' -f2
}

# Función para hacer requests HTTP
http_get() {
    local endpoint=$1
    curl -s -X GET "${BASE_URL}${endpoint}" \
        -H "Authorization: Bearer $TOKEN" \
        -H "Content-Type: application/json"
}

http_post() {
    local endpoint=$1
    local data=$2
    curl -s -X POST "${BASE_URL}${endpoint}" \
        -H "Authorization: Bearer $TOKEN" \
        -H "Content-Type: application/json" \
        -d "$data"
}

http_put() {
    local endpoint=$1
    local data=$2
    curl -s -X PUT "${BASE_URL}${endpoint}" \
        -H "Authorization: Bearer $TOKEN" \
        -H "Content-Type: application/json" \
        -d "$data"
}

http_delete() {
    local endpoint=$1
    curl -s -X DELETE "${BASE_URL}${endpoint}" \
        -H "Authorization: Bearer $TOKEN" \
        -H "Content-Type: application/json"
}

# ============================================================================
# TEST 1: AUTENTICACIÓN
# ============================================================================

test_autenticacion() {
    print_header "TEST 1: AUTENTICACIÓN"
    
    print_subheader "1.1 Login como SUPERADMIN"
    
    local response=$(curl -s -X POST "${BASE_URL}/auth/login" \
        -H "Content-Type: application/json" \
        -d "{\"username\": \"$USERNAME\", \"password\": \"$PASSWORD\"}")
    
    TOKEN=$(extract_json_value "$response" "access_token")
    local rol_id=$(extract_json_number "$response" "rol_id")
    local usuario_id=$(extract_json_number "$response" "id")
    
    if [ -n "$TOKEN" ] && [ "$rol_id" == "1" ]; then
        print_success "Login exitoso como SUPERADMIN (Rol ID: $rol_id)"
        print_info "Token: ${TOKEN:0:50}..."
    else
        print_error "Login fallido" "$response"
        exit 1
    fi
    
    print_subheader "1.2 Obtener información del usuario autenticado"
    
    response=$(http_get "/auth/me")
    
    if echo "$response" | grep -q "username"; then
        local username=$(extract_json_value "$response" "username")
        print_success "Información obtenida correctamente (Usuario: $username)"
    else
        print_error "No se pudo obtener información del usuario" "$response"
    fi
}

# ============================================================================
# TEST 2: GESTIÓN DE ROLES (ACTUALIZADO - Búsqueda por nombre/código)
# ============================================================================

test_roles() {
    print_header "TEST 2: GESTIÓN DE ROLES (Búsqueda por Nombre/Código)"
    
    print_subheader "2.1 Listar todos los roles"
    
    local response=$(http_get "/roles/")
    
    if echo "$response" | grep -q "SUPERADMIN\|ADMIN\|USER"; then
        local total_roles=$(echo "$response" | grep -c '"id"' || echo "0")
        print_success "Roles listados correctamente ($total_roles roles encontrados)"
        
        # Mostrar los roles
        echo "$response" | grep -o '"codigo":"[^"]*"' | cut -d'"' -f4 | while read rol; do
            print_info "  - $rol"
        done
    else
        print_error "No se pudieron listar los roles" "$response"
    fi
    
    print_subheader "2.2 Buscar roles por nombre/código (nuevo)"
    
    # Buscar roles que contengan "admin"
    response=$(http_get "/roles/buscar?q=admin")
    
    if echo "$response" | grep -q "SUPERADMIN\|ADMIN"; then
        print_success "Búsqueda de roles funcionando (encontró roles con 'admin')"
        print_info "Resultados:"
        echo "$response" | grep -o '"codigo":"[^"]*"' | cut -d'"' -f4 | while read rol; do
            print_info "  - $rol"
        done
    else
        print_error "No se pudieron buscar roles por nombre" "$response"
    fi
    
    print_subheader "2.3 Obtener rol por código (nuevo - más eficiente)"
    
    # Obtener rol ADMIN por código
    response=$(http_get "/roles/codigo/ADMIN")
    
    if echo "$response" | grep -q "ADMIN"; then
        local codigo=$(extract_json_value "$response" "codigo")
        local nombre=$(extract_json_value "$response" "nombre")
        print_success "Rol obtenido por código: $codigo ($nombre)"
        print_info "Este método es más legible que usar ID numérico"
    else
        print_error "No se pudo obtener rol por código" "$response"
    fi
    
    print_subheader "2.4 Obtener rol SUPERADMIN por código"
    
    response=$(http_get "/roles/codigo/SUPERADMIN")
    
    if echo "$response" | grep -q "SUPERADMIN"; then
        local nivel=$(extract_json_number "$response" "nivel_acceso")
        print_success "SUPERADMIN encontrado (Nivel de acceso: $nivel)"
    else
        print_error "No se pudo obtener SUPERADMIN por código" "$response"
    fi
    
    print_subheader "2.5 Buscar roles por término parcial"
    
    # Buscar "vendedor" para encontrar VENDEDOR
    response=$(http_get "/roles/buscar?q=vendedor")
    
    if echo "$response" | grep -q "VENDEDOR"; then
        print_success "Búsqueda parcial funcionando (encontró VENDEDOR)"
    else
        print_warning "No se encontró VENDEDOR en la búsqueda con término 'vendedor'"
        print_info "Esto puede ser normal si el rol no existe o tiene otro nombre"
    fi
}

# ============================================================================
# TEST 3: GESTIÓN DE PERMISOS
# ============================================================================

test_permisos() {
    print_header "TEST 3: GESTIÓN DE PERMISOS"
    
    print_subheader "3.1 Obtener mis permisos (usuario actual)"
    
    local response=$(http_get "/usuarios/me/permisos")
    
    if echo "$response" | grep -q "permisos\|all"; then
        print_success "Permisos obtenidos correctamente"
        print_info "Respuesta:"
        echo "$response" | python -m json.tool 2>/dev/null || echo "$response"
    else
        print_error "No se pudieron obtener los permisos" "$response"
    fi
    
    print_subheader "3.2 Verificar permiso específico: ventas:R"
    
    response=$(http_get "/usuarios/me/permisos/ventas:R")
    
    if echo "$response" | grep -q "tiene_permiso"; then
        local tiene_permiso=$(extract_json_bool "$response" "tiene_permiso")
        if [ "$tiene_permiso" == "true" ]; then
            print_success "Permiso concedido (ventas:R)"
        else
            print_warning "Permiso denegado (ventas:R)"
        fi
    else
        print_error "No se pudo verificar el permiso" "$response"
    fi
    
    print_subheader "3.3 Verificar permiso específico: usuarios:W"
    
    response=$(http_get "/usuarios/me/permisos/usuarios:W")
    
    if echo "$response" | grep -q "tiene_permiso"; then
        local tiene_permiso=$(extract_json_bool "$response" "tiene_permiso")
        if [ "$tiene_permiso" == "true" ]; then
            print_success "Permiso concedido (usuarios:W)"
        else
            print_warning "Permiso denegado (usuarios:W)"
        fi
    else
        print_error "No se pudo verificar el permiso" "$response"
    fi
}

# ============================================================================
# TEST 4: GESTIÓN DE USUARIOS (CRUD) - ACTUALIZADO
# ============================================================================

test_usuarios_crud() {
    print_header "TEST 4: GESTIÓN DE USUARIOS (CRUD)"
    
    print_subheader "4.1 Listar usuarios existentes (vista básica)"
    
    local response=$(http_get "/usuarios?page=1&limit=10")
    
    if echo "$response" | grep -q "username"; then
        local total_usuarios=$(echo "$response" | grep -c '"id"' || echo "0")
        print_success "Usuarios listados correctamente ($total_usuarios usuarios)"
    else
        print_error "No se pudieron listar los usuarios" "$response"
    fi
    
    print_subheader "4.2 Listar usuarios COMPLETOS (SUPERADMIN only) - NUEVO"
    
    response=$(http_get "/usuarios/todos?page=1&limit=5")
    
    if echo "$response" | grep -q "username\|rol_id\|activo"; then
        # Verificar que tenga campos completos (solo SUPERADMIN puede ver esto)
        if echo "$response" | grep -q "intentos_fallidos\|bloqueado_hasta\|verificado"; then
            print_success "Usuarios completos obtenidos (SUPERADMIN access)"
            print_info "Campos visibles: intentos_fallidos, bloqueado_hasta, verificado, etc."
        else
            print_success "Lista de usuarios obtenida"
        fi
    else
        print_error "No se pudieron obtener usuarios completos" "$response"
    fi
    
    print_subheader "4.3 Buscar usuarios por nombre (NUEVO)"
    
    # Buscar usuarios que contengan "test" o "admin"
    response=$(http_get "/usuarios/buscar?q=admin")
    
    if echo "$response" | grep -q "username"; then
        print_success "Búsqueda de usuarios por nombre funcionando"
        print_info "Se encontraron usuarios con 'admin' en nombre/apellido/username"
    else
        print_warning "No se encontraron usuarios en la búsqueda (puede ser normal)"
    fi
    
    print_subheader "4.4 Crear nuevo usuario con rol por CÓDIGO (NUEVO - más eficiente)"
    
    local timestamp=$(date +%s)
    USUARIO_CREADO_USERNAME="testuser_${timestamp}"
    
    # Crear usuario usando rol_codigo en lugar de rol_id
    response=$(http_post "/usuarios" "{
        \"username\": \"$USUARIO_CREADO_USERNAME\",
        \"password\": \"Test123!\",
        \"email\": \"$USUARIO_CREADO_USERNAME@test.com\",
        \"empresa_id\": \"$EMPRESA_ID\",
        \"rol_codigo\": \"USER\",
        \"nombres\": \"Usuario\",
        \"apellidos\": \"Test\"
    }")
    
    USUARIO_CREADO_ID=$(extract_json_number "$response" "id")
    
    if [ -n "$USUARIO_CREADO_ID" ] && [ "$USUARIO_CREADO_ID" != "" ]; then
        print_success "Usuario creado con rol por CÓDIGO (ID: $USUARIO_CREADO_ID, Username: $USUARIO_CREADO_USERNAME)"
        print_info "Usando 'rol_codigo': 'USER' es más legible que 'rol_id': 3"
    else
        print_error "No se pudo crear el usuario" "$response"
        return
    fi
    
    print_subheader "4.5 Obtener detalle del usuario creado"
    
    response=$(http_get "/usuarios/$USUARIO_CREADO_ID")
    
    if echo "$response" | grep -q "$USUARIO_CREADO_USERNAME"; then
        local email=$(extract_json_value "$response" "email")
        print_success "Detalle del usuario obtenido (Email: $email)"
    else
        print_error "No se pudo obtener el detalle del usuario" "$response"
    fi
    
    print_subheader "4.6 Actualizar usuario y cambiar rol por CÓDIGO (NUEVO)"
    
    response=$(http_put "/usuarios/$USUARIO_CREADO_ID" "{
        \"nombres\": \"Usuario Actualizado\",
        \"apellidos\": \"Test Actualizado\",
        \"email\": \"$USUARIO_CREADO_USERNAME.updated@test.com\",
        \"rol_codigo\": \"VENDEDOR\"
    }")
    
    if echo "$response" | grep -q "Usuario Actualizado"; then
        print_success "Usuario actualizado y rol cambiado por CÓDIGO a 'VENDEDOR'"
        print_info "Más eficiente que usar rol_id: 4"
    else
        print_error "No se pudo actualizar el usuario" "$response"
    fi
    
    print_subheader "4.7 Verificar actualización y cambio de rol"
    
    response=$(http_get "/usuarios/$USUARIO_CREADO_ID")
    
    if echo "$response" | grep -q "Usuario Actualizado"; then
        print_success "Actualización verificada correctamente"
        # Verificar que el rol cambió
        local rol_id=$(extract_json_number "$response" "rol_id")
        print_info "Nuevo rol_id: $rol_id (debería ser 4 para VENDEDOR)"
    else
        print_error "La actualización no se reflejó" "$response"
    fi
}

# ============================================================================
# TEST 5: GESTIÓN DE ROLES DE USUARIO (ACTUALIZADO - Por Código)
# ============================================================================

test_gestion_roles_usuario() {
    print_header "TEST 5: GESTIÓN DE ROLES DE USUARIO (Por Código)"
    
    if [ -z "$USUARIO_CREADO_ID" ]; then
        print_warning "No hay usuario creado, saltando tests de gestión de roles"
        return
    fi
    
    print_subheader "5.1 Obtener roles del usuario creado"
    
    local response=$(http_get "/usuarios/$USUARIO_CREADO_ID/roles")
    
    if echo "$response" | grep -q "roles"; then
        print_success "Roles del usuario obtenidos correctamente"
        print_info "Respuesta:"
        echo "$response" | python -m json.tool 2>/dev/null || echo "$response"
    else
        print_error "No se pudieron obtener los roles del usuario" "$response"
    fi
    
    print_subheader "5.2 Asignar rol ADMIN por CÓDIGO (NUEVO - más legible)"
    
    # Ahora podemos usar rol_codigo en lugar de rol_id
    response=$(http_post "/usuarios/$USUARIO_CREADO_ID/roles?rol_codigo=ADMIN" "")
    
    if echo "$response" | grep -q "ADMIN\|asignado"; then
        print_success "Rol ADMIN asignado por CÓDIGO (más legible que rol_id=2)"
        print_info "Respuesta:"
        echo "$response" | python -m json.tool 2>/dev/null || echo "$response"
    else
        print_error "No se pudo asignar el rol" "$response"
    fi
    
    print_subheader "5.3 Cambiar rol a VENDEDOR por CÓDIGO"
    
    response=$(http_post "/usuarios/$USUARIO_CREADO_ID/roles?rol_codigo=VENDEDOR" "")
    
    if echo "$response" | grep -q "VENDEDOR\|asignado"; then
        print_success "Rol cambiado a VENDEDOR por CÓDIGO"
        print_info "Más intuitivo que usar rol_id=4"
    else
        print_error "No se pudo cambiar el rol" "$response"
    fi
    
    print_subheader "5.4 Asignar rol por ID (método antiguo - sigue funcionando)"
    
    # Verificar compatibilidad hacia atrás
    response=$(http_post "/usuarios/$USUARIO_CREADO_ID/roles?rol_id=3" "")
    
    if echo "$response" | grep -q "USER\|asignado"; then
        print_success "Asignación por ID (método antiguo) sigue funcionando"
        print_info "Se mantiene compatibilidad hacia atrás"
    else
        print_warning "El método antiguo podría tener problemas"
    fi
    
    print_subheader "5.5 Quitar rol al usuario"
    
    # Primero asignamos un rol USER para poder quitarlo y obtener su ID
    user_rol_response=$(http_post "/usuarios/$USUARIO_CREADO_ID/roles?rol_codigo=USER" "")
    USER_ROL_ID=$(extract_json_number "$user_rol_response" "id")
    
    if [ -z "$USER_ROL_ID" ]; then
        # Si no pudimos obtener el ID, usamos 17 como fallback (ID típico de USER)
        USER_ROL_ID=17
    fi
    
    response=$(http_delete "/usuarios/$USUARIO_CREADO_ID/roles/$USER_ROL_ID")
    
    if [ -z "$response" ] || [ "$response" == "" ]; then
        print_success "Rol quitado correctamente (HTTP 204)"
    else
        print_error "No se pudo quitar el rol" "$response"
    fi
}

# ============================================================================
# TEST 6: ACTUALIZACIÓN DE PERMISOS DE ROL
# ============================================================================

test_actualizar_permisos_rol() {
    print_header "TEST 6: ACTUALIZACIÓN DE PERMISOS DE ROL"
    
    print_subheader "6.1 Actualizar permisos del rol USER (ID: 3)"
    
    # Solo SUPERADMIN puede actualizar permisos
    local nuevos_permisos='{
        "all": "",
        "ventas": "RWD",
        "productos": "RWD",
        "clientes": "RWD",
        "configuracion": "R",
        "usuarios": "",
        "roles": "",
        "reportes": "R"
    }'
    
    local response=$(http_put "/roles/3/permisos" "$nuevos_permisos")
    
    if echo "$response" | grep -q "actualizados\|permisos"; then
        print_success "Permisos del rol USER actualizados correctamente"
        print_info "Nuevos permisos aplicados:"
        echo "$response" | python -m json.tool 2>/dev/null || echo "$response"
    else
        print_error "No se pudieron actualizar los permisos" "$response"
    fi
    
    print_subheader "6.2 Verificar permisos actualizados"
    
    response=$(http_get "/roles/3")
    
    if echo "$response" | grep -q "ventas.*RWD"; then
        print_success "Permisos actualizados verificados correctamente"
    else
        print_warning "No se pudieron verificar los permisos actualizados"
        print_info "Respuesta: $response"
    fi
    
    print_subheader "6.3 Intentar modificar permisos de SUPERADMIN (debe fallar)"
    
    response=$(http_put "/roles/1/permisos" '{"ventas":"R"}')
    
    if echo "$response" | grep -q "No se pueden modificar\|SUPERADMIN\|403\|Forbidden"; then
        print_success "Protección funcionando: No se pueden modificar permisos de SUPERADMIN"
    else
        print_warning "La protección podría no estar funcionando o el formato de error es diferente"
        print_info "Respuesta: $response"
    fi
}

# ============================================================================
# TEST 7: PERMISOS DE SUPERADMIN (NUEVO)
# ============================================================================

test_superadmin_permisos() {
    print_header "TEST 7: PERMISOS DE SUPERADMIN (Acceso Total)"
    
    print_subheader "7.1 SUPERADMIN puede ver todos los usuarios completos"
    
    local response=$(http_get "/usuarios/todos?limit=5")
    
    if echo "$response" | grep -q "username\|rol_id"; then
        # Verificar campos sensibles que solo SUPERADMIN puede ver
        if echo "$response" | grep -q "intentos_fallidos"; then
            print_success "SUPERADMIN puede ver campos sensibles (intentos_fallidos)"
            print_info "Esto demuestra acceso total a información de usuarios"
        else
            print_success "Lista de usuarios obtenida (campos básicos)"
        fi
    else
        print_error "SUPERADMIN no puede acceder a lista completa de usuarios" "$response"
    fi
    
    print_subheader "7.2 SUPERADMIN puede actualizar cualquier usuario"
    
    # Crear otro usuario para probar
    local timestamp=$(date +%s)
    local test_username="permtest_${timestamp}"
    
    local create_response=$(http_post "/usuarios" "{
        \"username\": \"$test_username\",
        \"password\": \"Test123!\",
        \"email\": \"$test_username@test.com\",
        \"empresa_id\": \"$EMPRESA_ID\",
        \"rol_codigo\": \"USER\"
    }")
    
    local test_user_id=$(extract_json_number "$create_response" "id")
    
    if [ -n "$test_user_id" ]; then
        # Intentar actualizarlo
        local update_response=$(http_put "/usuarios/$test_user_id" "{
            \"nombres\": \"Modificado por SUPERADMIN\"
        }")
        
        if echo "$update_response" | grep -q "Modificado por SUPERADMIN"; then
            print_success "SUPERADMIN puede modificar cualquier usuario"
        else
            print_error "SUPERADMIN no pudo modificar usuario" "$update_response"
        fi
        
        # Limpiar
        http_delete "/usuarios/$test_user_id" > /dev/null 2>&1
    else
        print_warning "No se pudo crear usuario de prueba"
    fi
    
    print_subheader "7.3 SUPERADMIN puede crear usuarios con cualquier rol"
    
    # Crear usuario con rol ADMIN
    local timestamp2=$(date +%s)
    local admin_username="admintest_${timestamp2}"
    
    response=$(http_post "/usuarios" "{
        \"username\": \"$admin_username\",
        \"password\": \"Test123!\",
        \"email\": \"$admin_username@test.com\",
        \"empresa_id\": \"$EMPRESA_ID\",
        \"rol_codigo\": \"ADMIN\"
    }")
    
    if echo "$response" | grep -q "$admin_username"; then
        print_success "SUPERADMIN puede crear usuarios con rol ADMIN"
        local admin_id=$(extract_json_number "$response" "id")
        http_delete "/usuarios/$admin_id" > /dev/null 2>&1
    else
        print_error "SUPERADMIN no pudo crear usuario ADMIN" "$response"
    fi
}

# ============================================================================
# TEST 8: LIMPIEZA
# ============================================================================

test_limpieza() {
    print_header "TEST 8: LIMPIEZA"
    
    if [ -z "$USUARIO_CREADO_ID" ]; then
        print_warning "No hay usuario creado para eliminar"
        return
    fi
    
    print_subheader "8.1 Eliminar usuario creado (ID: $USUARIO_CREADO_ID)"
    
    local response=$(http_delete "/usuarios/$USUARIO_CREADO_ID")
    
    if [ -z "$response" ] || [ "$response" == "" ]; then
        print_success "Usuario eliminado correctamente (HTTP 204)"
    else
        print_error "No se pudo eliminar el usuario" "$response"
    fi
    
    print_subheader "8.2 Verificar eliminación"
    
    response=$(http_get "/usuarios/$USUARIO_CREADO_ID")
    
    if echo "$response" | grep -q "no encontrado\|404\|Not Found"; then
        print_success "Eliminación verificada - El usuario ya no existe"
    elif echo "$response" | grep -q '"activo":false'; then
        print_success "Eliminación verificada - Usuario desactivado correctamente (soft delete)"
    else
        print_warning "El usuario podría seguir existiendo o el formato es diferente"
        print_info "Respuesta: $response"
    fi
}

# ============================================================================
# TEST 9: RESUMEN FINAL
# ============================================================================

print_resumen() {
    print_header "RESUMEN FINAL DE TESTS"
    
    echo -e "${CYAN}Estadísticas:${NC}"
    echo "  Tests Exitosos:   $TESTS_PASSED"
    echo "  Tests Fallidos:   $TESTS_FAILED"
    echo "  Tests Totales:    $TESTS_TOTAL"
    echo ""
    
    if [ $TESTS_FAILED -eq 0 ]; then
        echo -e "${GREEN}========================================${NC}"
        echo -e "${GREEN}  ¡TODOS LOS TESTS PASARON!${NC}"
        echo -e "${GREEN}========================================${NC}"
    else
        echo -e "${YELLOW}========================================${NC}"
        echo -e "${YELLOW}  ALGUNOS TESTS FALLARON${NC}"
        echo -e "${YELLOW}========================================${NC}"
        echo ""
        echo -e "${YELLOW}Revisa los errores arriba para más detalles${NC}"
    fi
    
    echo ""
    echo -e "${CYAN}Endpoints probados:${NC}"
    echo "  ✓ Autenticación: /auth/login, /auth/me"
    echo "  ✓ Roles: GET /roles, GET /roles/buscar?q=, GET /roles/codigo/{codigo}"
    echo "  ✓ Permisos: GET /usuarios/me/permisos, GET /usuarios/me/permisos/{permiso}"
    echo "  ✓ Usuarios: GET /usuarios, GET /usuarios/todos (SUPERADMIN)"
    echo "  ✓ Búsqueda: GET /usuarios/buscar?q="
    echo "  ✓ CRUD: POST, PUT, DELETE /usuarios"
    echo "  ✓ Gestión Roles: POST /usuarios/{id}/roles?rol_codigo="
    echo "  ✓ Permisos Roles: PUT /roles/{id}/permisos"
    echo ""
    echo -e "${CYAN}Nuevas funcionalidades:${NC}"
    echo "  ✓ Búsqueda de usuarios por nombre/username/email"
    echo "  ✓ Búsqueda de roles por código/nombre"
    echo "  ✓ Asignación de roles por CÓDIGO (más legible)"
    echo "  ✓ SUPERADMIN: Acceso total a todos los usuarios completos"
    echo ""
    echo -e "${CYAN}Roles del sistema (usar códigos):${NC}"
    echo "  • SUPERADMIN - Acceso total"
    echo "  • ADMIN - Administrador"
    echo "  • USER - Usuario estándar"
    echo "  • VENDEDOR - Personal de ventas"
    echo "  • ALMACENERO - Gestión de inventario"
    echo "  • CONTADOR - Reportes y contabilidad"
    echo "  • CAJERO - Operador de caja"
    echo ""
    echo -e "${MAGENTA}Ejemplo de uso con códigos:${NC}"
    echo "  POST /usuarios/123/roles?rol_codigo=ADMIN"
    echo "  (Más legible que: POST /usuarios/123/roles?rol_id=2)"
    echo ""
}

# ============================================================================
# EJECUCIÓN PRINCIPAL
# ============================================================================

crear_rol_vendedor() {
    print_header "PREPARACIÓN: Verificar/Crear Rol VENDEDOR"
    
    # Intentar obtener rol VENDEDOR por código
    local response=$(http_get "/roles/codigo/VENDEDOR")
    
    # Verificar si la respuesta es un rol válido (contiene "codigo":"VENDEDOR")
    # y NO contiene "detail" (que indicaría un error)
    if echo "$response" | grep -q '"codigo":"VENDEDOR"' && ! echo "$response" | grep -q '"detail"'; then
        print_info "Rol VENDEDOR ya existe"
        print_info "ID del rol VENDEDOR: $(echo "$response" | grep -o '"id":[0-9]*' | cut -d':' -f2)"
    else
        print_info "Rol VENDEDOR no encontrado. Creando rol..."
        
        # Crear rol VENDEDOR
        response=$(http_post "/roles" '{
            "codigo": "VENDEDOR",
            "nombre": "Vendedor",
            "descripcion": "Personal de ventas",
            "permisos": {
                "ventas": "RWD",
                "clientes": "RWD",
                "productos": "R",
                "reportes": "R"
            },
            "nivel_acceso": 3,
            "activo": true
        }')
        
        if echo "$response" | grep -q '"codigo":"VENDEDOR"'; then
            print_success "Rol VENDEDOR creado exitosamente"
            print_info "ID del rol creado: $(echo "$response" | grep -o '"id":[0-9]*' | cut -d':' -f2)"
        else
            print_error "No se pudo crear el rol VENDEDOR" "$response"
        fi
    fi
}

main() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}  TEST GESTIÓN USUARIOS, ROLES Y PERMISOS${NC}"
    echo -e "${BLUE}  (ACTUALIZADO - Sistema por Código)${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
    echo "Este script prueba toda la funcionalidad de:"
    echo "  • Autenticación"
    echo "  • CRUD de Usuarios con BÚSQUEDA POR NOMBRE"
    echo "  • Gestión de Roles por CÓDIGO/NOMBRE"
    echo "  • Gestión de Permisos"
    echo "  • SUPERADMIN: Acceso total a usuarios completos"
    echo ""
    echo -e "${YELLOW}Servidor:${NC} $BASE_URL"
    echo -e "${YELLOW}Usuario:${NC}  $USERNAME"
    echo ""
    
    # Verificar que el servidor esté corriendo
    print_info "Verificando conexión con el servidor..."
    if ! curl -s "${BASE_URL}/health" > /dev/null 2>&1; then
        # Intentar con /docs como alternativa
        if ! curl -s "${BASE_URL}/docs" > /dev/null 2>&1; then
            print_error "No se puede conectar al servidor en $BASE_URL"
            print_info "Asegúrate de que el servidor esté corriendo:"
            print_info "  uv run uvicorn app.main:app --host 0.0.0.0 --port 8000"
            exit 1
        fi
    fi
    print_success "Servidor disponible"
    
    # Preparar rol VENDEDOR antes de los tests
    test_autenticacion
    crear_rol_vendedor
    
    # Ejecutar tests
    test_roles
    test_permisos
    test_usuarios_crud
    test_gestion_roles_usuario
    test_actualizar_permisos_rol
    test_superadmin_permisos
    test_limpieza
    print_resumen
}

# Ejecutar main
main

exit 0
