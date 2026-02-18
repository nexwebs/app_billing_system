#!/bin/bash
# Test simple de firma digital - Solo valida creación y firma de comprobante
set -e

BASE_URL="http://127.0.0.1:8004/api/v1"
USERNAME="clblommberg"
PASSWORD="adminp7y"
PAYLOAD_FILE="payload_factura.json"

echo "========================================"
echo "TEST SIMPLE FIRMA DIGITAL"
echo "========================================"
echo ""

# Verificar servidor
if ! curl -s http://127.0.0.1:8004 > /dev/null; then
    echo "ERROR: Servidor no responde en http://127.0.0.1:8004"
    echo "Ejecutar: uv run uvicorn app.main:app --port 8002"
    exit 1
fi

# Función para extraer valor JSON con Python
extract_json() {
    python -c "
import sys, json
key = sys.argv[2]
try:
    data = json.loads(sys.argv[1])
    if 'data' in data and isinstance(data['data'], dict) and key in data['data']:
        result = data['data'][key]
    elif key in data:
        result = data[key]
    else:
        result = ''
    if result is None:
        result = ''
    print(str(result))
except:
    pass
" "$1" "$2" 2>/dev/null
}

# Función para extraer valor booleano
extract_bool() {
    python -c "
import sys, json
key = sys.argv[2]
try:
    data = json.loads(sys.argv[1])
    if 'data' in data and isinstance(data['data'], dict) and key in data['data']:
        result = data['data'][key]
    elif key in data:
        result = data[key]
    else:
        result = False
    if isinstance(result, bool):
        print('true' if result else 'false')
    elif isinstance(result, str):
        print(result.lower())
    else:
        print('false')
except:
    print('false')
" "$1" "$2" 2>/dev/null
}

# 1. LOGIN
echo "1. Login..."
LOGIN_RESPONSE=$(curl -s -X POST "$BASE_URL/auth/login" \
    -H "Content-Type: application/json" \
    -d "{\"username\": \"$USERNAME\", \"password\": \"$PASSWORD\"}")

TOKEN=$(extract_json "$LOGIN_RESPONSE" "access_token")

if [ -z "$TOKEN" ]; then
    echo "   ERROR: Login fallido"
    echo "$LOGIN_RESPONSE"
    exit 1
fi
echo "   OK - Token obtenido"

# 2. CREAR COMPROBANTE
echo "2. Crear comprobante desde $PAYLOAD_FILE..."
if [ ! -f "$PAYLOAD_FILE" ]; then
    echo "   ERROR: Archivo $PAYLOAD_FILE no encontrado"
    exit 1
fi

CREATE_RESPONSE=$(curl -s -X POST "$BASE_URL/comprobantes" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $TOKEN" \
    -d @"$PAYLOAD_FILE")

COMPROBANTE_ID=$(extract_json "$CREATE_RESPONSE" "id")

if [ -z "$COMPROBANTE_ID" ]; then
    echo "   ERROR: No se pudo crear comprobante"
    echo "$CREATE_RESPONSE"
    exit 1
fi
echo "   OK - Comprobante creado ID: $COMPROBANTE_ID"

# DEPURACIÓN: Mostrar respuesta completa si no hay pdf_url
PDF_URL_CREATE=$(extract_json "$CREATE_RESPONSE" "pdf_url")
if [ -n "$PDF_URL_CREATE" ] && [ "$PDF_URL_CREATE" != "None" ] && [ "$PDF_URL_CREATE" != "null" ]; then
    echo "   OK - PDF URL en creación: $PDF_URL_CREATE"
else
    echo "   ERROR: pdf_url no presente en respuesta de creación"
    echo "   Respuesta completa de creación:"
    echo "$CREATE_RESPONSE"
    exit 1
fi

# 3. VERIFICAR FIRMA DIGITAL
echo "3. Verificar firma digital..."
DETAIL_RESPONSE=$(curl -s -X GET "$BASE_URL/comprobantes/$COMPROBANTE_ID" \
    -H "Authorization: Bearer $TOKEN")

XML_FIRMADO=$(extract_bool "$DETAIL_RESPONSE" "xml_firmado")
HASH_CPE=$(extract_json "$DETAIL_RESPONSE" "hash_cpe")
PDF_URL=$(extract_json "$DETAIL_RESPONSE" "pdf_url")

echo "   xml_firmado: $XML_FIRMADO"
echo "   hash_cpe: ${HASH_CPE:0:32}..."
echo "   pdf_url: $PDF_URL"

# Comparar con pdf_url de creación
if [ "$PDF_URL" != "$PDF_URL_CREATE" ]; then
    echo "   WARNING: pdf_url difiere entre creación y detalle"
    echo "   Creación: $PDF_URL_CREATE"
    echo "   Detalle: $PDF_URL"
fi

if [ "$XML_FIRMADO" = "true" ]; then
    echo "   OK - XML firmado correctamente"
else
    echo "   ERROR: XML no firmado"
    exit 1
fi

if [ -n "$HASH_CPE" ] && [ ${#HASH_CPE} -ge 64 ]; then
    echo "   OK - Hash CPE generado (64 chars)"
else
    echo "   ERROR: Hash CPE no generado correctamente"
    exit 1
fi

# 4. VERIFICAR GENERACIÓN DE PDF
echo "4. Verificar generación de PDF..."
if [ -n "$PDF_URL" ] && [ "$PDF_URL" != "None" ] && [ "$PDF_URL" != "null" ]; then
    echo "   PDF URL: $PDF_URL"
    
    # Construir URL completa
    if [[ $PDF_URL == /* ]]; then
        PDF_FULL_URL="http://127.0.0.1:8004$PDF_URL"
    else
        PDF_FULL_URL="$PDF_URL"
    fi
    
    # Primero verificar que la URL sea accesible
    HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$PDF_FULL_URL")
    if [ "$HTTP_STATUS" -ne 200 ]; then
        echo "   ERROR: No se puede acceder al PDF. HTTP Status: $HTTP_STATUS"
        exit 1
    fi
    
    # Descargar PDF y verificar cabecera
    PDF_TEMP_FILE="/tmp/test_pdf_$$.pdf"
    curl -s -o "$PDF_TEMP_FILE" "$PDF_FULL_URL"
    
    if [ ! -s "$PDF_TEMP_FILE" ]; then
        echo "   ERROR: Archivo PDF descargado está vacío"
        rm -f "$PDF_TEMP_FILE" 2>/dev/null
        exit 1
    fi
    
    # Verificar cabecera PDF (primeros 4 bytes deben ser '%PDF')
    PDF_HEADER=$(head -c 4 "$PDF_TEMP_FILE" 2>/dev/null | tr -d '\0')
    if [ "$PDF_HEADER" = "%PDF" ]; then
        echo "   OK - PDF generado y servido correctamente"
        
        # Mostrar tamaño
        PDF_SIZE=$(stat -c%s "$PDF_TEMP_FILE" 2>/dev/null || wc -c < "$PDF_TEMP_FILE" 2>/dev/null || echo "unknown")
        echo "   Tamaño PDF: $PDF_SIZE bytes"
        
        # Verificación adicional: buscar texto 'endobj' que indica PDF válido
        if grep -q "endobj" "$PDF_TEMP_FILE" 2>/dev/null; then
            echo "   OK - Estructura PDF válida (contiene endobj)"
        else
            echo "   WARNING: Estructura PDF básica no verificada, pero cabecera es correcta"
        fi
    else
        echo "   ERROR: Archivo descargado no es un PDF válido"
        echo "   Cabecera recibida: '$PDF_HEADER' (esperado '%PDF')"
        rm -f "$PDF_TEMP_FILE" 2>/dev/null
        exit 1
    fi
    rm -f "$PDF_TEMP_FILE" 2>/dev/null
else
    echo "   ERROR: pdf_url no generado o vacío"
    exit 1
fi

# 5. VERIFICAR ENDPOINT DE DESCARGA PDF
echo "5. Verificar endpoint de descarga PDF..."
DOWNLOAD_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/comprobantes/$COMPROBANTE_ID/descargar-pdf" \
    -H "Authorization: Bearer $TOKEN")
if [ "$DOWNLOAD_RESPONSE" -eq 200 ]; then
    echo "   OK - Endpoint de descarga responde 200"
    
    # Descargar archivo y verificar cabecera
    curl -s -o /tmp/test_download.pdf "$BASE_URL/comprobantes/$COMPROBANTE_ID/descargar-pdf" \
        -H "Authorization: Bearer $TOKEN"
    if [ -s /tmp/test_download.pdf ]; then
        DOWNLOAD_HEADER=$(head -c 4 /tmp/test_download.pdf 2>/dev/null | tr -d '\0')
        if [ "$DOWNLOAD_HEADER" = "%PDF" ]; then
            echo "   OK - PDF descargado desde endpoint es válido"
            rm -f /tmp/test_download.pdf 2>/dev/null
        else
            echo "   WARNING: PDF descargado desde endpoint tiene cabecera inválida"
            rm -f /tmp/test_download.pdf 2>/dev/null
        fi
    else
        echo "   ERROR: No se pudo descargar PDF desde endpoint"
        exit 1
    fi
else
    echo "   ERROR: Endpoint de descarga devolvió código $DOWNLOAD_RESPONSE"
    exit 1
fi

# 6. LIMPIAR (opcional)
echo "6. Limpiar comprobante de prueba..."
curl -s -X DELETE "$BASE_URL/comprobantes/$COMPROBANTE_ID" \
    -H "Authorization: Bearer $TOKEN" > /dev/null
echo "   OK - Comprobante anulado"

echo ""
echo "========================================"
echo "TEST EXITOSO - FIRMA DIGITAL VALIDADA"
echo "========================================"
echo "Comprobante ID: $COMPROBANTE_ID"
echo "XML firmado: SI"
echo "Hash CPE: ${HASH_CPE:0:16}..."
echo "PDF generado: SI ($PDF_URL)"
echo ""