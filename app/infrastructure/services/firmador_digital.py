"""
Servicio de firma digital para XML SUNAT.
Implementa FirmadorDigitalService usando el certificado digital .pfx.
"""

import base64
import hashlib
from typing import Optional
from pathlib import Path

from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PrivateFormat,
    NoEncryption,
)
from cryptography.hazmat.primitives.serialization import BestAvailableEncryption
from cryptography.hazmat.backends import default_backend
from signxml.signer import XMLSigner
from signxml.verifier import XMLVerifier
from signxml import methods
from lxml import etree

from app.domain.services import FirmadorDigitalService
from app.core.config import settings


class FirmadorDigitalPFX(FirmadorDigitalService):
    """
    Firma digital de XML usando certificado .pfx (PKCS12).
    Compatible con estándar XMLDSig de SUNAT.
    """

    def __init__(
        self,
        pfx_path: Optional[str] = None,
        password: Optional[str] = None,
    ):
        """
        Inicializa el firmador con certificado .pfx.

        Args:
            pfx_path: Ruta al archivo .pfx (si es None, usa configuración)
            password: Contraseña del certificado (si es None, usa configuración)
        """
        self._pfx_path = pfx_path or settings.CERTIFICADO_PFX_PATH
        self._password = password or settings.CERTIFICADO_PASSWORD

        if not self._pfx_path:
            raise ValueError("Se requiere CERTIFICADO_PFX_PATH en configuración")
        if not self._password:
            raise ValueError("Se requiere CERTIFICADO_PASSWORD en configuración")

        # Cargar certificado y clave privada
        self._private_key, self._certificate, _ = self._load_pfx()

    def _load_pfx(self):
        """Carga el certificado y clave privada desde archivo .pfx."""
        pfx_path = Path(self._pfx_path)
        if not pfx_path.exists():
            raise FileNotFoundError(f"Certificado .pfx no encontrado en {pfx_path}")

        with open(pfx_path, "rb") as f:
            pfx_data = f.read()

        # Cargar PKCS12
        private_key, certificate, additional_certs = pkcs12.load_key_and_certificates(
            pfx_data,
            self._password.encode() if self._password else None,
            backend=default_backend(),
        )

        if private_key is None:
            raise ValueError("No se pudo extraer la clave privada del certificado")
        if certificate is None:
            raise ValueError("No se pudo extraer el certificado del archivo .pfx")

        return private_key, certificate, additional_certs

    def firmar(self, xml: str) -> str:
        """
        Firma digitalmente el XML según estándar XMLDSig de SUNAT.

        Args:
            xml: XML a firmar (string)

        Returns:
            XML firmado (string)
        """
        # Parsear XML
        root = etree.fromstring(xml.encode("utf-8"))

        # Configurar firmador según especificaciones SUNAT
        signer = XMLSigner(
            method=methods.enveloped,
            signature_algorithm="rsa-sha256",
            digest_algorithm="sha256",
            c14n_algorithm="http://www.w3.org/TR/2001/REC-xml-c14n-20010315",
        )

        # Firmar
        # Convertir certificado a PEM
        cert_pem = self._certificate.public_bytes(encoding=Encoding.PEM).decode("ascii")
        signed_root = signer.sign(
            root,
            key=self._private_key,
            cert=cert_pem,
        )

        # Convertir a string
        signed_xml = etree.tostring(
            signed_root,
            encoding="UTF-8",
            xml_declaration=True,
            pretty_print=False,
        ).decode("utf-8")

        return signed_xml

    def calcular_hash(self, xml: str) -> str:
        """
        Calcula el hash SHA256 del XML.

        Args:
            xml: XML a hashear

        Returns:
            Hash en formato hexadecimal
        """
        # SUNAT requiere hash SHA256 del archivo ZIP, pero para simplificar
        # calculamos hash del XML (se usa para identificadores internos)
        hash_obj = hashlib.sha256(xml.encode("utf-8"))
        return hash_obj.hexdigest()

    def validar_firma(self, xml: str) -> bool:
        """
        Valida la firma digital de un XML.

        Args:
            xml: XML firmado

        Returns:
            True si la firma es válida
        """
        try:
            root = etree.fromstring(xml.encode("utf-8"))
            XMLVerifier().verify(root, x509_cert=self._certificate)
            return True
        except Exception:
            return False
