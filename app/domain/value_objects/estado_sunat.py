"""
Value Objects para facturación SUNAT.
Estados de SUNAT para comprobantes electrónicos.
"""

from enum import Enum


class EstadoSunat(str, Enum):
    """
    Estados posibles de un comprobante ante SUNAT.
    """

    PENDIENTE = "PENDIENTE"
    GENERADO = "GENERADO"
    ENVIADO = "ENVIADO"
    ACEPTADO = "ACEPTADO"
    RECHAZADO = "RECHAZADO"
    OBSERVADO = "OBSERVADO"
    ANULADO = "ANULADO"
    EN_PROCESO = "EN_PROCESO"

    def es_final(self) -> bool:
        """
        Verifica si el estado es final (no requiere más acciones).

        Returns:
            True si el estado es final
        """
        return self in [
            self.ACEPTADO,
            self.RECHAZADO,
            self.ANULADO,
        ]

    def es_exitoso(self) -> bool:
        """
        Verifica si el estado representa éxito.

        Returns:
            True si el comprobante fue aceptado
        """
        return self == self.ACEPTADO

    def es_error(self) -> bool:
        """
        Verifica si el estado representa un error.

        Returns:
            True si hay un error
        """
        return self == self.RECHAZADO

    def requiere_reenvio(self) -> bool:
        """
        Verifica si el comprobante debe reenviarse.

        Returns:
            True si se puede reenviar
        """
        return self in [
            self.RECHAZADO,
            self.PENDIENTE,
        ]

    @classmethod
    def from_respuesta_sunat(cls, codigo: str) -> "EstadoSunat":
        """
        Mapea códigos de respuesta SUNAT a estados internos.

        Args:
            codigo: Código de respuesta de SUNAT

        Returns:
            EstadoSunat correspondiente
        """
        if codigo == "0":
            return cls.ACEPTADO
        elif codigo in ["98", "99"]:
            return cls.EN_PROCESO
        elif codigo.startswith("2"):
            return cls.OBSERVADO
        elif codigo.startswith("4"):
            return cls.RECHAZADO
        else:
            return cls.ENVIADO

    @property
    def descripcion(self) -> str:
        """Retorna la descripción legible del estado."""
        descripciones = {
            self.PENDIENTE: "Pendiente de envío",
            self.GENERADO: "XML generado",
            self.ENVIADO: "Enviado a SUNAT",
            self.ACEPTADO: "Aceptado por SUNAT",
            self.RECHAZADO: "Rechazado por SUNAT",
            self.OBSERVADO: "Aceptado con observaciones",
            self.ANULADO: "Anulado",
            self.EN_PROCESO: "En proceso de validación",
        }
        return descripciones.get(self, self.value)

    @property
    def color_semaforo(self) -> str:
        """Retorna el color para UI (semáforo)."""
        colores = {
            self.PENDIENTE: "gray",
            self.GENERADO: "blue",
            self.ENVIADO: "yellow",
            self.ACEPTADO: "green",
            self.RECHAZADO: "red",
            self.OBSERVADO: "orange",
            self.ANULADO: "black",
            self.EN_PROCESO: "yellow",
        }
        return colores.get(self, "gray")
