#!/bin/bash
# Script para probar filtro de compras por RUC de proveedor

BASE_URL="http://localhost:8000/api/v1"
TOKEN="$1"  # Pasar token como primer argumento
PROVEEDOR_RUC="${2:-20177085118}"  # RUC por defecto si no se especifica
EMPRESA_ID="b4c39d25-029b-4673-8f83-df0c1c932730"

if [ -z "$TOKEN" ]; then
    echo "Uso: $0 <token_jwt> [ruc_proveedor]"
    echo "Ejemplo: $0 eyJhbGciOiJIUzI1NiIs... 20177085118"
    exit 1
fi

echo "========================================"
echo "TEST: Listar compras por RUC proveedor"
echo "========================================"
echo "RUC: $PROVEEDOR_RUC"
echo ""

# 1. Listar compras sin filtro
echo "1. Listando TODAS las compras (sin filtro):"
curl -s "$BASE_URL/compras?empresa_id=$EMPRESA_ID&page=1&limit=5" \
  -H "Authorization: Bearer $TOKEN" | python -m json.tool 2>/dev/null | head -50
echo ""

# 2. Listar compras filtrando por RUC de proveedor
echo "2. Listando compras filtradas por proveedor RUC=$PROVEEDOR_RUC:"
curl -s "$BASE_URL/compras?empresa_id=$EMPRESA_ID&page=1&limit=20&proveedor_ruc=$PROVEEDOR_RUC" \
  -H "Authorization: Bearer $TOKEN" | python -m json.tool 2>/dev/null | head -100
echo ""

# 3. Verificar si el proveedor existe
echo "3. Verificando proveedores disponibles:"
curl -s "$BASE_URL/proveedores?empresa_id=$EMPRESA_ID&page=1&limit=5" \
  -H "Authorization: Bearer $TOKEN" | python -c "
import sys, json
data = json.load(sys.stdin)
if isinstance(data, list):
    for p in data[:5]:
        print(f\"ID: {p.get('id')} - RUC: {p.get('numero_documento')} - {p.get('razon_social')}\")
elif 'items' in data:
    for p in data['items'][:5]:
        print(f\"ID: {p.get('id')} - RUC: {p.get('numero_documento')} - {p.get('razon_social')}\")
" 2>/dev/null
echo ""

echo "========================================"
echo "FIN DEL TEST"
echo "========================================"