"""
Value Objects para facturación SUNAT.
Catálogo 01 - Tipos de Comprobante
"""

from enum import Enum


class TipoComprobante(str, Enum):
    """
    Catálogo 01 SUNAT - Tipos de Comprobante de Pago o Documentos.
    """

    FACTURA = "01"
    RECIBO_HONORARIOS = "02"
    BOLETA_VENTA = "03"
    LIQUIDACION_COMPRA = "04"
    NOTA_CREDITO = "07"
    NOTA_DEBITO = "08"
    GUIA_REMISION = "09"
    RECIBO_SERVICIOS = "12"
    DOCUMENTO_RETENCION = "20"
    DOCUMENTO_PERCEPCION = "40"
    GUIA_REMISION_REMITENTE = "31"
    GUIA_REMISION_TRANSPORTISTA = "32"

    @property
    def requiere_ruc(self) -> bool:
        """Verifica si el tipo de comprobante requiere RUC obligatoriamente."""
        return self in [self.FACTURA, self.NOTA_CREDITO, self.NOTA_DEBITO]

    @property
    def afecto_detraccion(self) -> bool:
        """Verifica si el comprobante puede estar sujeto a detracción."""
        return self == self.FACTURA

    @property
    def nombre(self) -> str:
        """Retorna el nombre legible del tipo de comprobante."""
        nombres = {
            self.FACTURA: "Factura Electrónica",
            self.RECIBO_HONORARIOS: "Recibo por Honorarios",
            self.BOLETA_VENTA: "Boleta de Venta Electrónica",
            self.LIQUIDACION_COMPRA: "Liquidación de Compra",
            self.NOTA_CREDITO: "Nota de Crédito Electrónica",
            self.NOTA_DEBITO: "Nota de Débito Electrónica",
            self.GUIA_REMISION: "Guía de Remisión",
            self.RECIBO_SERVICIOS: "Recibo de Servicios",
            self.DOCUMENTO_RETENCION: "Documento de Retención",
            self.DOCUMENTO_PERCEPCION: "Documento de Percepción",
        }
        return nombres.get(self, "Comprobante")

    def validar_serie(self, serie: str) -> bool:
        """
        Valida que la serie corresponda al tipo de comprobante.

        Args:
            serie: Serie del comprobante (ej: F001, B001)

        Returns:
            True si la serie es válida para este tipo
        """
        if not serie or len(serie) < 1:
            return False

        primer_char = serie[0].upper()

        if self == self.FACTURA:
            return primer_char in ["F", "E"]
        elif self == self.BOLETA_VENTA:
            return primer_char in ["B", "E"]
        elif self in [self.NOTA_CREDITO, self.NOTA_DEBITO]:
            return primer_char in ["F", "B", "E"]
        elif self == self.GUIA_REMISION:
            return primer_char == "T"

        return True

    def prefijo_serie_default(self) -> str:
        """Retorna el prefijo por defecto para la serie."""
        if self == self.FACTURA:
            return "F"
        elif self == self.BOLETA_VENTA:
            return "B"
        elif self == self.GUIA_REMISION:
            return "T"
        return "X"

    @classmethod
    def from_string(cls, value: str) -> "TipoComprobante":
        """
        Crea un TipoComprobante desde un string.

        Args:
            value: Código del tipo (01, 03, 07, etc.)

        Returns:
            TipoComprobante correspondiente

        Raises:
            ValueError: Si el código no es válido
        """
        try:
            return cls(value)
        except ValueError:
            raise ValueError(f"Tipo de comprobante no válido: {value}")

    @classmethod
    def comprobantes_venta(cls) -> list:
        """Retorna los tipos de comprobantes de venta."""
        return [cls.FACTURA, cls.BOLETA_VENTA]

    @classmethod
    def notas(cls) -> list:
        """Retorna los tipos de notas (crédito/débito)."""
        return [cls.NOTA_CREDITO, cls.NOTA_DEBITO]
