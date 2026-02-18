"""
Servicios de infraestructura para facturación SUNAT.
"""

import os
from pathlib import Path
from typing import Optional

from app.core.config import settings
from app.domain.services import (
    GeneradorXMLService,
    FirmadorDigitalService,
    GeneradorPDFService,
)
from app.infrastructure.services.generador_xml_ubl import GeneradorXMLUBL
from app.infrastructure.services.generador_pdf import GeneradorPDF
from app.infrastructure.services.firmador_digital import FirmadorDigitalPFX
from app.infrastructure.services.firmador_mock import FirmadorDigitalMock


def get_generador_xml() -> GeneradorXMLService:
    """Obtiene el servicio de generación XML."""
    return GeneradorXMLUBL()


def get_firmador_digital() -> FirmadorDigitalService:
    """
    Obtiene el servicio de firma digital según configuración.

    Prioridad:
    1. Certificado configurado y válido -> FirmadorDigitalPFX
    2. Dependencias faltantes -> FirmadorDigitalMock
    3. Certificado no configurado -> FirmadorDigitalMock

    Returns:
        FirmadorDigitalService (real si certificado disponible, mock si no)
    """
    # Verificar si las dependencias están instaladas
    try:
        import signxml  # noqa
        import cryptography  # noqa
        import lxml  # noqa
    except ImportError:
        print("Dependencias de firma digital no instaladas. Usando mock.")
        return FirmadorDigitalMock()

    # Verificar configuración de certificado
    pfx_path = getattr(settings, "CERTIFICADO_PFX_PATH", None)
    password = getattr(settings, "CERTIFICADO_PASSWORD", None)
    ruc_emisor = getattr(settings, "RUC_EMISOR", None)

    # Si es RUC de prueba SUNAT y no hay certificado, intentar descargarlo
    if ruc_emisor == "20000000001" and (not pfx_path or not os.path.exists(pfx_path)):
        try:
            from app.infrastructure.services.certificado_prueba_sunat import (
                CertificadoPruebaSunat,
            )

            cert_path = CertificadoPruebaSunat.obtener_certificado_path()
            pfx_path = str(cert_path)
            password = CertificadoPruebaSunat.PASSWORD_PRUEBA
            print(f"[OK] Usando certificado de prueba SUNAT: {pfx_path}")
        except Exception as e:
            print(f"[ERROR] No se pudo obtener certificado de prueba: {e}")

    if not pfx_path:
        print("CERTIFICADO_PFX_PATH no configurado. Usando mock.")
        return FirmadorDigitalMock()

    # Asegurar que la ruta sea absoluta
    if pfx_path and not os.path.isabs(pfx_path):
        # Convertir ruta relativa a absoluta relativa al directorio del proyecto
        project_root = Path(__file__).parent.parent.parent.parent
        pfx_path = str(project_root / pfx_path)

    if not os.path.exists(pfx_path):
        print(f"Certificado no encontrado en {pfx_path}. Usando mock.")
        return FirmadorDigitalMock()

    # Intentar cargar certificado real
    try:
        firmador = FirmadorDigitalPFX(pfx_path, password)
        print(f"[OK] Firma digital REAL configurada: {pfx_path}")
        return firmador
    except FileNotFoundError as e:
        print(f"[ERROR] Certificado no encontrado: {e}. Usando mock.")
        return FirmadorDigitalMock()
    except ValueError as e:
        print(f"[ERROR] Error de configuración del certificado: {e}. Usando mock.")
        return FirmadorDigitalMock()
    except Exception as e:
        print(
            f"[ERROR] Error cargando certificado: {type(e).__name__}: {e}. Usando mock."
        )
        return FirmadorDigitalMock()


def get_generador_pdf() -> GeneradorPDFService:
    """Obtiene el servicio de generación PDF."""
    return GeneradorPDF()


__all__ = [
    "GeneradorXMLUBL",
    "FirmadorDigitalPFX",
    "FirmadorDigitalMock",
    "GeneradorPDF",
    "get_generador_xml",
    "get_firmador_digital",
    "get_generador_pdf",
]
