"""
Firmador digital mock para desarrollo.
Simula la firma sin necesidad de certificado real.
"""

import hashlib
from typing import Optional

from app.domain.services import FirmadorDigitalService


class FirmadorDigitalMock(FirmadorDigitalService):
    """
    Mock de firmador digital para desarrollo.
    No realiza firma real, solo simula el proceso.
    """

    def __init__(self, emisor_ruc: str = "20123456789"):
        self.emisor_ruc = emisor_ruc

    def firmar(self, xml: str) -> str:
        """
        Simula la firma digital del XML.

        Args:
            xml: XML a firmar

        Returns:
            XML con sección de firma simulada
        """
        # Encontrar el nodo de firma y llenar valores simulados
        if "<ds:Signature" in xml:
            # Si ya tiene estructura de firma, completar valores
            import re

            # Generar valores simulados
            signature_value = self._generar_signature_simulada(xml)
            digest_value = self._calcular_digest_sha1(xml)
            x509_certificate = self._generar_certificado_simulado()

            # Reemplazar valores vacíos
            signed_xml = xml
            signed_xml = signed_xml.replace(
                "<ds:SignatureValue></ds:SignatureValue>",
                f"<ds:SignatureValue>{signature_value}</ds:SignatureValue>",
            )
            signed_xml = signed_xml.replace(
                "<ds:DigestValue></ds:DigestValue>",
                f"<ds:DigestValue>{digest_value}</ds:DigestValue>",
            )
            signed_xml = signed_xml.replace(
                "<ds:X509Certificate></ds:X509Certificate>",
                f"<ds:X509Certificate>{x509_certificate}</ds:X509Certificate>",
            )
            return signed_xml
        else:
            # Si no tiene estructura de firma, agregar sección completa simulada
            return self._agregar_firma_completa(xml)

    def calcular_hash(self, xml: str) -> str:
        """
        Calcula hash SHA256 del XML (real).

        Args:
            xml: XML a hashear

        Returns:
            Hash hexadecimal
        """
        return hashlib.sha256(xml.encode("utf-8")).hexdigest()

    def validar_firma(self, xml: str) -> bool:
        """
        Valida firma simulada (siempre retorna True en desarrollo).

        Args:
            xml: XML firmado

        Returns:
            True (siempre válido en desarrollo)
        """
        return True

    def _generar_signature_simulada(self, xml: str) -> str:
        """Genera valor de firma simulado (Base64)."""
        import base64
        import hashlib

        hash_obj = hashlib.sha256(xml.encode("utf-8"))
        return base64.b64encode(hash_obj.digest()).decode("utf-8")

    def _calcular_digest_sha1(self, xml: str) -> str:
        """Calcula digest SHA1 simulado."""
        import base64
        import hashlib

        hash_obj = hashlib.sha1(xml.encode("utf-8"))
        return base64.b64encode(hash_obj.digest()).decode("utf-8")

    def _generar_certificado_simulado(self) -> str:
        """Genera certificado X509 simulado (Base64)."""
        import base64

        # Certificado simulado (no válido, solo para desarrollo)
        cert_data = f"""-----BEGIN CERTIFICATE-----
MIIDXTCCAkWgAwIBAgIJAKL4J5Mv6WqAMA0GCSqGSIb3DQEBBQUAMEUxCzAJBgNV
BAYTAkFVMQwwCgYDVQQIEwNuc2cxDDAKBgNVBAcTA25zZzEMMAoGA1UEChMDbnNn
MQwwCgYDVQQLEwNuc2cwHhcNMTUwMTAxMDAwMDAwWhcNNDQxMjMxMjM1OTU5WjBF
MQswCQYDVQQGEwJBVTEMMAoGA1UECBMDbnNnMQwwCgYDVQQHEwNuc2cxDDAKBgNV
BAoTA25zZzEMMAoGA1UECxMDbnNnMIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIB
CgKCAQEA{self.emisor_ruc}simulado
-----END CERTIFICATE-----"""

        return base64.b64encode(cert_data.encode("utf-8")).decode("utf-8")

    def _agregar_firma_completa(self, xml: str) -> str:
        """Agrega sección completa de firma simulada al XML."""
        signature_value = self._generar_signature_simulada(xml)
        digest_value = self._calcular_digest_sha1(xml)
        x509_certificate = self._generar_certificado_simulado()

        # Insertar después del nodo UBLVersionID o al inicio del documento
        firma_section = f"""
    <ext:UBLExtensions>
        <ext:UBLExtension>
            <ext:ExtensionContent>
                <ds:Signature xmlns:ds="http://www.w3.org/2000/09/xmldsig#" Id="SignatureSP">
                    <ds:SignedInfo>
                        <ds:CanonicalizationMethod Algorithm="http://www.w3.org/TR/2001/REC-xml-c14n-20010315"/>
                        <ds:SignatureMethod Algorithm="http://www.w3.org/2000/09/xmldsig#rsa-sha1"/>
                        <ds:Reference URI="">
                            <ds:Transforms>
                                <ds:Transform Algorithm="http://www.w3.org/2000/09/xmldsig#enveloped-signature"/>
                            </ds:Transforms>
                            <ds:DigestMethod Algorithm="http://www.w3.org/2000/09/xmldsig#sha1"/>
                            <ds:DigestValue>{digest_value}</ds:DigestValue>
                        </ds:Reference>
                    </ds:SignedInfo>
                    <ds:SignatureValue>{signature_value}</ds:SignatureValue>
                    <ds:KeyInfo>
                        <ds:X509Data>
                            <ds:X509Certificate>{x509_certificate}</ds:X509Certificate>
                        </ds:X509Data>
                    </ds:KeyInfo>
                </ds:Signature>
            </ext:ExtensionContent>
        </ext:UBLExtension>
    </ext:UBLExtensions>"""

        # Insertar después de <Invoice> o <CreditNote> etc.
        if "<Invoice" in xml:
            # Insertar después del opening tag Invoice
            opening_tag_end = xml.find(">", xml.find("<Invoice"))
            return (
                xml[: opening_tag_end + 1] + firma_section + xml[opening_tag_end + 1 :]
            )
        else:
            # Si no encontramos, agregar al inicio del body
            body_start = xml.find("<")
            return xml[:body_start] + firma_section + xml[body_start:]
