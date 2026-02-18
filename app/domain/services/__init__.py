"""
Interfaces de servicios de dominio para facturación SUNAT.
Estas son abstracciones (puertos) que serán implementadas en la capa de infraestructura.
"""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.domain.entities.venta import Venta
    from app.domain.entities.empresa import Empresa


class GeneradorXMLService(ABC):
    """
    Puerto para generar XML UBL 2.1 de comprobantes.
    La implementación concreta estará en infrastructure/services/.
    """

    @abstractmethod
    def generar(self, venta: "Venta") -> str:
        """
        Genera el XML UBL 2.1 del comprobante.

        Args:
            venta: Entidad Venta con todos los datos del comprobante

        Returns:
            String con el XML generado
        """
        pass


class FirmadorDigitalService(ABC):
    """
    Puerto para firmar digitalmente XML con certificado digital.
    La implementación concreta estará en infrastructure/services/.
    """

    @abstractmethod
    def firmar(self, xml: str) -> str:
        """
        Firma digitalmente el XML.

        Args:
            xml: XML a firmar

        Returns:
            XML firmado digitalmente
        """
        pass

    @abstractmethod
    def calcular_hash(self, xml: str) -> str:
        """
        Calcula el hash SHA256 del XML.

        Args:
            xml: XML a hashear

        Returns:
            Hash en formato hexadecimal
        """
        pass

    @abstractmethod
    def validar_firma(self, xml: str) -> bool:
        """
        Valida la firma digital de un XML.

        Args:
            xml: XML firmado

        Returns:
            True si la firma es válida
        """
        pass


class GeneradorPDFService(ABC):
    """
    Puerto para generar PDF desde comprobante.
    La implementación concreta estará en infrastructure/services/.
    """

    @abstractmethod
    def generar(self, venta: "Venta", empresa: "Empresa", xml_firmado: str) -> bytes:
        """
        Genera el PDF del comprobante.

        Args:
            venta: Entidad Venta
            empresa: Entidad Empresa emisora
            xml_firmado: XML firmado (para incluir QR)

        Returns:
            Contenido del PDF en bytes
        """
        pass

    @abstractmethod
    def generar_preview(self, venta: "Venta") -> str:
        """
        Genera una vista previa del PDF en base64.

        Args:
            venta: Entidad Venta con datos del comprobante

        Returns:
            PDF en formato base64 para previsualización
        """
        pass


class ValidadorComprobanteService(ABC):
    """
    Puerto para validar comprobantes según normativa SUNAT.
    """

    @abstractmethod
    def validar(self, venta: "Venta") -> tuple[bool, str]:
        """
        Valida que el comprobante cumpla con normativa SUNAT.

        Args:
            venta: Entidad Venta a validar

        Returns:
            Tupla (es_valido, mensaje_error)
        """
        pass

    @abstractmethod
    def validar_serie(self, tipo_comprobante: str, serie: str) -> bool:
        """
        Valida que la serie corresponda al tipo de comprobante.

        Args:
            tipo_comprobante: Código del tipo (01, 03, etc.)
            serie: Serie (F001, B001, etc.)

        Returns:
            True si la serie es válida
        """
        pass

    @abstractmethod
    def validar_numeracion(self, numero: int) -> bool:
        """
        Valida que el número esté en el rango permitido.

        Args:
            numero: Número del comprobante

        Returns:
            True si el número es válido
        """
        pass
