"""
Cliente API para integración con SUNAT.
Implementa la comunicación con los servicios web de SUNAT.
"""

import base64
import hashlib
import json
from typing import Optional, Dict, Any

import httpx

from app.core.config import settings


class SunatApiClient:
    """
    Cliente para la API de SUNAT.

    Soporta:
    - Autenticación OAuth2
    - Envío de comprobantes electrónicos
    - Consulta de estado
    - Consulta de CDR
    """

    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        base_url: Optional[str] = None,
    ):
        """
        Inicializa el cliente SUNAT.

        Args:
            client_id: ID de cliente OAuth2
            client_secret: Secreto de cliente OAuth2
            base_url: URL base de la API
        """
        self.client_id = client_id or getattr(settings, "SUNAT_CLIENT_ID", None)
        self.client_secret = client_secret or getattr(
            settings, "SUNAT_CLIENT_SECRET", None
        )
        self.base_url = base_url or getattr(
            settings, "SUNAT_BASE_URL", "https://api.sunat.gob.pe"
        )
        self._token: Optional[str] = None

    async def _get_token(self) -> str:
        """
        Obtiene token de acceso OAuth2.

        Returns:
            Token de acceso
        """
        if self._token:
            return self._token

        if not self.client_id or not self.client_secret:
            raise ValueError(
                "Se requieren credenciales SUNAT (client_id y client_secret)"
            )

        credentials = f"{self.client_id}:{self.client_secret}"
        encoded = base64.b64encode(credentials.encode()).decode()

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/v1/clientessol/token",
                headers={
                    "Authorization": f"Basic {encoded}",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                data={"grant_type": "client_credentials"},
                timeout=30.0,
            )
            response.raise_for_status()

            data = response.json()
            self._token = data.get("access_token")

            if not self._token:
                raise ValueError("No se pudo obtener token de SUNAT")

            return self._token

    async def enviar_comprobante(
        self,
        xml: str,
        tipo: str,
        serie: str,
        numero: str,
    ) -> Dict[str, Any]:
        """
        Envía un comprobante electrónico a SUNAT.

        Args:
            xml: XML firmado del comprobante
            tipo: Tipo de comprobante (01, 03, 07, 08)
            serie: Serie del comprobante
            numero: Número del comprobante

        Returns:
            Respuesta de SUNAT con código, mensaje y ticket
        """
        token = await self._get_token()

        # Preparar archivo ZIP con XML
        import zipfile
        import io

        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
            filename = f"{getattr(settings, 'RUC_EMISOR', '20123456789')}-{tipo}-{serie}-{numero}.xml"
            zip_file.writestr(filename, xml)

        zip_base64 = base64.b64encode(zip_buffer.getvalue()).decode()
        hash_zip = hashlib.sha256(zip_buffer.getvalue()).hexdigest()

        payload = {
            "archivo": {
                "nomArchivo": filename.replace(".xml", ".zip"),
                "arcGreZip": zip_base64,
                "hashZip": hash_zip,
            }
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/v1/contribuyente/gem/comprobantes",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=60.0,
            )

            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "codigo": str(response.status_code),
                    "mensaje": response.text,
                    "ticket": None,
                    "xml_respuesta": None,
                }

    async def consultar_ticket(
        self,
        ticket: str,
    ) -> Dict[str, Any]:
        """
        Consulta el estado de un comprobante enviado.

        Args:
            ticket: Número de ticket de SUNAT

        Returns:
            Estado actual del comprobante
        """
        token = await self._get_token()

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/v1/contribuyente/gem/comprobantes/{ticket}",
                headers={"Authorization": f"Bearer {token}"},
                timeout=30.0,
            )

            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "codigo": str(response.status_code),
                    "mensaje": response.text,
                    "ticket": ticket,
                }

    async def consultar_comprobante(
        self,
        ruc_emisor: str,
        tipo: str,
        serie: str,
        numero: str,
    ) -> Dict[str, Any]:
        """
        Consulta un comprobante en SUNAT.

        Args:
            ruc_emisor: RUC del emisor
            tipo: Tipo de comprobante
            serie: Serie
            numero: Número

        Returns:
            Información del comprobante
        """
        token = await self._get_token()

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/v1/contribuyente/controlcpe/{ruc_emisor}-{tipo}-{serie}-{numero}",
                headers={"Authorization": f"Bearer {token}"},
                timeout=30.0,
            )

            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "existe": False,
                    "codigo": str(response.status_code),
                    "mensaje": response.text,
                }

    async def obtener_cdr(
        self,
        ticket: str,
    ) -> Optional[str]:
        """
        Obtiene el CDR (Constancia de Recepción) de SUNAT.

        Args:
            ticket: Número de ticket

        Returns:
            XML del CDR o None
        """
        token = await self._get_token()

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/v1/contribuyente/gem/comprobantes/{ticket}/cdr",
                headers={"Authorization": f"Bearer {token}"},
                timeout=30.0,
            )

            if response.status_code == 200:
                data = response.json()
                return data.get("cdr")

            return None

    def _calcular_hash(self, contenido: bytes) -> str:
        """Calcula hash SHA256."""
        return hashlib.sha256(contenido).hexdigest()
