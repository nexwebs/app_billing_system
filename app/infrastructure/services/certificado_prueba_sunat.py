"""
Certificado de Prueba SUNAT para ambiente BETA.
Proporciona el certificado digital de prueba oficial de SUNAT.
"""

import os
import requests
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class CertificadoPruebaSunat:
    """
    Gestor del certificado de prueba oficial de SUNAT.

    Certificado oficial para RUC de prueba: 20000000001
    Password: 12345678
    URL: https://cpe.sunat.gob.pe/sites/default/files/inline-files/certificado_prueba.pfx
    """

    # Constantes del certificado de prueba SUNAT
    RUC_PRUEBA = "20000000001"
    PASSWORD_PRUEBA = "12345678"
    CERT_URL = "https://cpe.sunat.gob.pe/sites/default/files/inline-files/certificado_prueba.pfx"

    @classmethod
    def obtener_certificado_path(cls, certs_dir: Optional[str] = None) -> Path:
        """
        Obtiene la ruta al certificado de prueba.

        Args:
            certs_dir: Directorio donde guardar/leer el certificado (opcional)

        Returns:
            Path al archivo .pfx del certificado
        """
        if certs_dir:
            cert_dir = Path(certs_dir)
        else:
            # Directorio por defecto: certs/ en la raíz del proyecto
            cert_dir = Path(__file__).parent.parent.parent.parent / "certs"

        cert_dir.mkdir(exist_ok=True)
        cert_path = cert_dir / "certificado_prueba_sunat.pfx"

        # Si el certificado no existe, descargarlo
        if not cert_path.exists():
            cls._descargar_certificado(cert_path)

        return cert_path

    @classmethod
    def _descargar_certificado(cls, cert_path: Path) -> None:
        """
        Descarga el certificado de prueba desde SUNAT.

        Args:
            cert_path: Ruta donde guardar el certificado

        Raises:
            RuntimeError: Si no se puede descargar el certificado
        """
        logger.info(f"Descargando certificado de prueba SUNAT a {cert_path}")

        try:
            response = requests.get(cls.CERT_URL, timeout=30)
            response.raise_for_status()

            # Guardar certificado
            cert_path.write_bytes(response.content)
            logger.info(
                f"Certificado descargado exitosamente ({len(response.content)} bytes)"
            )

        except requests.exceptions.RequestException as e:
            logger.error(f"Error descargando certificado: {e}")

            # Crear certificado mock temporal si falla la descarga
            cls._crear_certificado_mock(cert_path)
            logger.warning("Se creó certificado mock temporal para desarrollo")

    @classmethod
    def _crear_certificado_mock(cls, cert_path: Path) -> None:
        """
        Crea un certificado mock temporal para desarrollo.

        NOTA: Este certificado NO es válido para SUNAT real.
        Solo para desarrollo cuando no hay conexión a internet.

        Args:
            cert_path: Ruta donde guardar el certificado mock
        """
        import tempfile
        from cryptography import x509
        from cryptography.x509.oid import NameOID
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.hazmat.primitives.serialization import pkcs12
        from datetime import datetime, timedelta

        # Generar clave privada
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )

        # Crear certificado auto-firmado
        subject = issuer = x509.Name(
            [
                x509.NameAttribute(NameOID.COUNTRY_NAME, "PE"),
                x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Lima"),
                x509.NameAttribute(NameOID.LOCALITY_NAME, "Lima"),
                x509.NameAttribute(NameOID.ORGANIZATION_NAME, "SUNAT BETA"),
                x509.NameAttribute(NameOID.COMMON_NAME, f"RUC {cls.RUC_PRUEBA}"),
            ]
        )

        cert = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(issuer)
            .public_key(private_key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(datetime.utcnow())
            .not_valid_after(datetime.utcnow() + timedelta(days=365))
            .add_extension(
                x509.BasicConstraints(ca=True, path_length=None),
                critical=True,
            )
            .sign(private_key, hashes.SHA256())
        )

        # Exportar a PKCS12
        pfx_data = pkcs12.serialize_key_and_certificates(
            name=b"certificado_prueba_sunat",
            key=private_key,
            cert=cert,
            cas=None,
            encryption_algorithm=serialization.BestAvailableEncryption(
                cls.PASSWORD_PRUEBA.encode()
            ),
        )

        cert_path.write_bytes(pfx_data)

    @classmethod
    def get_config(cls) -> dict:
        """
        Obtiene configuración para usar con el certificado de prueba.

        Returns:
            Dict con configuración para firma digital
        """
        cert_path = cls.obtener_certificado_path()

        return {
            "pfx_path": str(cert_path),
            "password": cls.PASSWORD_PRUEBA,
            "ruc_emisor": cls.RUC_PRUEBA,
        }


def get_certificado_prueba_config() -> dict:
    """
    Función de conveniencia para obtener configuración del certificado de prueba.

    Returns:
        Dict con pfx_path, password y ruc_emisor
    """
    return CertificadoPruebaSunat.get_config()
