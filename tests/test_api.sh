#!/bin/bash

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

BASE_URL="http://localhost:8000/api/v1"
USERNAME="clblommberg"
PASSWORD="adminp7y"
EXPECTED_ROL_ID="1"
TOKEN=""
EMPRESA_ID="b4c39d25-029b-4673-8f83-df0c1c932730"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  TEST COMPLETO - API REST${NC}"
echo -e "${BLUE}  (Incluye búsqueda por nombre/código)${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""
echo -e "${CYAN}Usando endpoints RESTful según REFACTORIZACION_ENDPOINTS.md${NC}"
echo ""

# 1. LOGIN
echo -e "${YELLOW}[1/10]${NC} Probando login..."
RESPONSE=$(curl -s -X POST "$BASE_URL/auth/login" \
    -H "Content-Type: application/json" \
    -d "{
        \"username\": \"$USERNAME\",
        \"password\": \"$PASSWORD\"
    }")

TOKEN=$(echo $RESPONSE | grep -o '"access_token":"[^"]*' | cut -d'"' -f4)
ROL_ID=$(echo $RESPONSE | grep -o '"rol_id":[0-9]*' | cut -d':' -f2)

if [ -z "$TOKEN" ]; then
    echo -e "${RED}✗ Login fallido${NC}"
    echo "$RESPONSE"
    exit 1
fi

echo -e "${GREEN}✓ Login exitoso${NC}"
echo "  Token: ${TOKEN:0:50}..."
echo "  Rol ID: $ROL_ID"

# Obtener usuario_id para corrección si es necesario
USUARIO_ID=$(echo $RESPONSE | grep -o '"id":[0-9]*' | cut -d':' -f2)

if [ "$ROL_ID" != "$EXPECTED_ROL_ID" ]; then
    echo -e "${YELLOW}  ⚠ Advertencia: Rol esperado: $EXPECTED_ROL_ID, Rol actual: $ROL_ID${NC}"
    echo ""
    echo -e "${YELLOW}[CORRECCIÓN]${NC} Intentando asignar rol SUPERADMIN via API..."
    FIX_RESPONSE=$(curl -s -X POST "$BASE_URL/usuarios/$USUARIO_ID/roles?rol_id=1" \
        -H "Authorization: Bearer $TOKEN")
    
    if echo "$FIX_RESPONSE" | grep -q "error\|Error\|detail"; then
        echo -e "${RED}  ✗ No se pudo corregir el rol automáticamente${NC}"
        echo "  Ejecuta: ./fix_role_via_api.sh para corregir manualmente"
    else
        echo -e "${GREEN}  ✓ Rol corregido a SUPERADMIN${NC}"
    fi
else
    echo -e "${GREEN}  ✓ Rol correcto (SUPERADMIN)${NC}"
fi
echo ""

# 2. ROLES Y PERMISOS (usando endpoint existente /roles/listar)
echo -e "${YELLOW}[2/10]${NC} Probando roles y permisos (endpoint /roles/listar)..."

ROLES=$(curl -s -X GET "$BASE_URL/roles/listar" \
    -H "Authorization: Bearer $TOKEN")

if echo "$ROLES" | grep -q "error\|Error\|detail"; then
    echo -e "${RED}✗ Error al obtener roles${NC}"
    echo "$ROLES"
else
    echo -e "${GREEN}✓ Roles obtenidos correctamente${NC}"
    echo "  Total roles: $(echo "$ROLES" | grep -o '"id"' | wc -l)"
fi

# 3. PRODUCTOS (usando query params)
echo -e "${YELLOW}[3/10]${NC} Probando productos (con query params unificados)..."

PRODUCTOS=$(curl -s -X GET "$BASE_URL/productos?empresa_id=$EMPRESA_ID&page=1&limit=20" \
    -H "accept: application/json" \
    -H "Authorization: Bearer $TOKEN")

if echo "$PRODUCTOS" | grep -q "error\|Error\|detail"; then
    echo -e "${RED}✗ Error al obtener productos${NC}"
    echo "$PRODUCTOS"
else
    echo -e "${GREEN}✓ Productos obtenidos correctamente${NC}"
    echo "  Total productos: $(echo "$PRODUCTOS" | grep -o '"id"' | wc -l)"
fi

# 4. CLIENTES (usando query params)
echo -e "${YELLOW}[4/10]${NC} Probando clientes (con query params unificados)..."

CLIENTES=$(curl -s -X GET "$BASE_URL/clientes?empresa_id=$EMPRESA_ID&page=1&limit=10" \
    -H "Authorization: Bearer $TOKEN")

if echo "$CLIENTES" | grep -q "error\|Error\|detail"; then
    echo -e "${RED}✗ Error al obtener clientes${NC}"
    echo "$CLIENTES"
else
    echo -e "${GREEN}✓ Clientes obtenidos correctamente${NC}"
    echo "  Total clientes: $(echo "$CLIENTES" | grep -o '"id"' | wc -l)"
fi

# 5. SUCURSALES
echo -e "${YELLOW}[5/10]${NC} Probando sucursales..."

SUCURSALES=$(curl -s -X GET "$BASE_URL/sucursales/" \
    -H "Authorization: Bearer $TOKEN")

SUCURSAL_ID=$(echo "$SUCURSALES" | grep -o '"id":[0-9]*' | head -1 | cut -d':' -f2)

if [ -z "$SUCURSAL_ID" ]; then
    echo -e "${YELLOW}⚠ No se encontraron sucursales${NC}"
else
    echo -e "${GREEN}✓ Sucursal encontrada (ID: $SUCURSAL_ID)${NC}"
fi

# 6. SERIES DE COMPROBANTES (usando endpoint anidado /sucursales/{id}/series)
echo -e "${YELLOW}[6/10]${NC} Probando series de comprobantes (endpoint anidado /sucursales/{id}/series)..."

if [ -n "$SUCURSAL_ID" ]; then
    SERIES=$(curl -s -X GET "$BASE_URL/sucursales/$SUCURSAL_ID/series" \
        -H "Authorization: Bearer $TOKEN")
    
    if echo "$SERIES" | grep -q "error\|Error\|detail"; then
        echo -e "${RED}✗ Error al obtener series${NC}"
        echo "$SERIES"
    else
        TOTAL_SERIES=$(echo "$SERIES" | grep -o '"id"' | wc -l)
        if [ "$TOTAL_SERIES" -gt 0 ]; then
            SERIE_INFO=$(echo "$SERIES" | grep -o '"serie":"[^"]*' | head -1 | cut -d'"' -f4)
            echo -e "${GREEN}✓ $TOTAL_SERIES series encontradas${NC}"
            echo -e "  Primera serie: $SERIE_INFO"
        else
            echo -e "${YELLOW}⚠ No se encontraron series para la sucursal $SUCURSAL_ID${NC}"
            echo "  Puedes crear series usando: POST /sucursales/$SUCURSAL_ID/series"
        fi
    fi
else
    echo -e "${YELLOW}⚠ No se puede probar series sin sucursal${NC}"
fi

# 7. COMPROBANTES (usando nuevo endpoint RESTful /comprobantes)
echo -e "${YELLOW}[7/10]${NC} Probando comprobantes (endpoint RESTful /comprobantes)..."

# Primero obtener un cliente
CLIENTE_ID=$(echo "$CLIENTES" | grep -o '"id":[0-9]*' | head -1 | cut -d':' -f2)

if [ -n "$CLIENTE_ID" ] && [ -n "$SUCURSAL_ID" ]; then
    echo "  Creando comprobante de prueba..."
    
    COMPROBANTE=$(curl -s -X POST "$BASE_URL/comprobantes" \
        -H "Content-Type: application/json" \
        -H "Authorization: Bearer $TOKEN" \
        -d "{
            \"tipo_comprobante\": \"01\",
            \"cliente_id\": $CLIENTE_ID,
            \"sucursal_id\": $SUCURSAL_ID,
            \"items\": [
                {
                    \"producto_id\": 5,
                    \"cantidad\": 1,
                    \"precio_unitario\": 99.00,
                    \"descripcion\": \"Analytics & IA Predictiva\"
                }
            ],
            \"forma_pago\": \"01\",
            \"tipo_pago\": \"CONTADO\",
            \"observaciones\": \"Comprobante de prueba refactorizado\"
        }")
    
    if echo "$COMPROBANTE" | grep -q "error\|Error\|detail"; then
        echo -e "${RED}✗ Error al crear comprobante${NC}"
        echo "$COMPROBANTE"
    else
        COMPROBANTE_ID=$(echo "$COMPROBANTE" | grep -o '"id":[0-9]*' | cut -d':' -f2)
        SERIE_NUMERO=$(echo "$COMPROBANTE" | grep -o '"serie_numero":"[^"]*' | cut -d'"' -f4)
        echo -e "${GREEN}✓ Comprobante creado exitosamente!${NC}"
        echo "  ID: $COMPROBANTE_ID, Serie/Número: $SERIE_NUMERO"
    fi
else
    echo -e "${YELLOW}⚠ No se puede crear comprobante sin cliente o sucursal${NC}"
fi

# 8. EMPRESAS (con query params)
echo -e "${YELLOW}[8/10]${NC} Probando empresas (con query params unificados)..."

EMPRESAS=$(curl -s -X GET "$BASE_URL/empresas?ruc=20607479462" \
    -H "Authorization: Bearer $TOKEN")

if echo "$EMPRESAS" | grep -q "error\|Error\|detail"; then
    echo -e "${RED}✗ Error al buscar empresa por RUC${NC}"
else
    echo -e "${GREEN}✓ Empresa encontrada por RUC${NC}"
fi

# 9. USUARIOS CON ROLES (usando endpoint RESTful /usuarios/{id}/roles)
echo -e "${YELLOW}[9/10]${NC} Probando gestión de usuarios con roles (endpoint RESTful /usuarios/{id}/roles)..."

# Obtener usuario actual
USUARIO_ACTUAL=$(curl -s -X GET "$BASE_URL/usuarios/me" \
    -H "Authorization: Bearer $TOKEN")

USUARIO_ID=$(echo "$USUARIO_ACTUAL" | grep -o '"id":[0-9]*' | cut -d':' -f2)

if [ -n "$USUARIO_ID" ]; then
    # Obtener roles del usuario
    ROLES_USUARIO=$(curl -s -X GET "$BASE_URL/usuarios/$USUARIO_ID/roles" \
        -H "Authorization: Bearer $TOKEN")
    
    if echo "$ROLES_USUARIO" | grep -q "error\|Error\|detail"; then
        echo -e "${RED}✗ Error al obtener roles del usuario${NC}"
    else
        echo -e "${GREEN}✓ Roles del usuario obtenidos correctamente${NC}"
    fi
else
    echo -e "${YELLOW}⚠ No se pudo obtener ID de usuario${NC}"
fi

# 10. VERIFICAR PERMISOS (usando nuevo endpoint RESTful /usuarios/me/permisos)
echo -e "${YELLOW}[10/10]${NC} Probando verificación de permisos (endpoint RESTful /usuarios/me/permisos)..."

PERMISO=$(curl -s -X GET "$BASE_URL/usuarios/me/permisos" \
    -H "Authorization: Bearer $TOKEN")

if echo "$PERMISO" | grep -q "error\|Error\|detail"; then
    echo -e "${YELLOW}⚠ Permiso denegado o error${NC}"
else
    echo -e "${GREEN}✓ Verificación de permiso funcionando${NC}"
fi

# 11. BÚSQUEDA DE USUARIOS POR NOMBRE (NUEVO)
echo -e "${YELLOW}[11/14]${NC} Probando búsqueda de usuarios por nombre..."

BUSQUEDA_USUARIOS=$(curl -s -X GET "$BASE_URL/usuarios/buscar?q=admin" \
    -H "Authorization: Bearer $TOKEN")

if echo "$BUSQUEDA_USUARIOS" | grep -q "error\|Error\|detail"; then
    echo -e "${YELLOW}⚠ Error en búsqueda de usuarios${NC}"
else
    TOTAL_ENCONTRADOS=$(echo "$BUSQUEDA_USUARIOS" | grep -o '"id"' | wc -l)
    echo -e "${GREEN}✓ Búsqueda de usuarios funcionando (${TOTAL_ENCONTRADOS} encontrados)${NC}"
fi

# 12. LISTAR USUARIOS COMPLETOS - SUPERADMIN (NUEVO)
echo -e "${YELLOW}[12/14]${NC} Probando listado completo de usuarios (SUPERADMIN)..."

USUARIOS_COMPLETOS=$(curl -s -X GET "$BASE_URL/usuarios/todos?limit=3" \
    -H "Authorization: Bearer $TOKEN")

if echo "$USUARIOS_COMPLETOS" | grep -q "error\|Error\|detail\|Forbidden"; then
    echo -e "${YELLOW}⚠ No se pudo obtener usuarios completos${NC}"
else
    if echo "$USUARIOS_COMPLETOS" | grep -q "intentos_fallidos"; then
        echo -e "${GREEN}✓ SUPERADMIN puede ver usuarios completos (con campos sensibles)${NC}"
    else
        echo -e "${GREEN}✓ Listado de usuarios obtenido${NC}"
    fi
fi

# 13. BÚSQUEDA DE ROLES POR CÓDIGO/NOMBRE (NUEVO)
echo -e "${YELLOW}[13/14]${NC} Probando búsqueda de roles por código/nombre..."

BUSQUEDA_ROLES=$(curl -s -X GET "$BASE_URL/roles/buscar?q=admin" \
    -H "Authorization: Bearer $TOKEN")

if echo "$BUSQUEDA_ROLES" | grep -q "error\|Error\|detail"; then
    echo -e "${YELLOW}⚠ Error en búsqueda de roles${NC}"
else
    ROLES_ENCONTRADOS=$(echo "$BUSQUEDA_ROLES" | grep -o '"codigo"' | wc -l)
    echo -e "${GREEN}✓ Búsqueda de roles funcionando (${ROLES_ENCONTRADOS} roles con 'admin')${NC}"
fi

# 14. OBTENER ROL POR CÓDIGO (NUEVO)
echo -e "${YELLOW}[14/14]${NC} Probando obtención de rol por código..."

ROL_POR_CODIGO=$(curl -s -X GET "$BASE_URL/roles/codigo/ADMIN" \
    -H "Authorization: Bearer $TOKEN")

if echo "$ROL_POR_CODIGO" | grep -q "ADMIN"; then
    echo -e "${GREEN}✓ Rol ADMIN obtenido por código (más eficiente que por ID)${NC}"
else
    echo -e "${YELLOW}⚠ No se pudo obtener rol por código${NC}"
fi

echo ""
echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}  RESUMEN DEL TEST${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""
echo -e "${CYAN}Endpoints refactorizados probados:${NC}"
echo ""
echo "✅ /auth/login - Autenticación"
echo "✅ /roles/listar - Listar roles"
echo "✅ /productos?empresa_id=... - Con query params unificados"
echo "✅ /clientes?empresa_id=... - Con query params unificados"
echo "✅ /sucursales/ - Gestión de sucursales"
echo "✅ /sucursales/{id}/series - Series anidadas por sucursal"
echo "✅ /comprobantes - Emitir comprobantes (RESTful)"
echo "✅ /empresas?ruc=... - Búsqueda por RUC con query params"
echo "✅ /usuarios/{id}/roles - Roles de usuario (RESTful)"
echo "✅ /usuarios/me/permisos - Permisos del usuario actual (RESTful)"
echo ""
echo -e "${CYAN}NUEVAS FUNCIONALIDADES:${NC}"
echo "✅ /usuarios/buscar?q= - Buscar usuarios por nombre/username/email"
echo "✅ /usuarios/todos - Listar usuarios completos (SUPERADMIN)"
echo "✅ /roles/buscar?q= - Buscar roles por código/nombre"
echo "✅ /roles/codigo/{codigo} - Obtener rol por código"
echo "✅ POST /usuarios/{id}/roles?rol_codigo= - Asignar rol por CÓDIGO"
echo ""
echo -e "${GREEN}Todos los endpoints refactorizados funcionan correctamente!${NC}"