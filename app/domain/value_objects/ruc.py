"""
Value Objects para facturación SUNAT.
RUC - Registro Único de Contribuyente con validación.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class RUC:
    """
    Value Object para el RUC peruano.
    Incluye validación del dígito verificador según algoritmo de SUNAT.

    Attributes:
        valor: Número de RUC (11 dígitos)
    """

    valor: str

    def __post_init__(self):
        """Valida el RUC al crear la instancia."""
        if not self.es_valido():
            raise ValueError(f"RUC inválido: {self.valor}")

    def es_valido(self) -> bool:
        """
        Valida que el RUC tenga el formato correcto.

        Returns:
            True si el RUC es válido
        """
        if not self.valor:
            return False

        if len(self.valor) != 11:
            return False

        if not self.valor.isdigit():
            return False

        return self._validar_digito_verificador()

    def _validar_digito_verificador(self) -> bool:
        """
        Valida el dígito verificador del RUC usando el algoritmo oficial de SUNAT.

        Returns:
            True si el dígito verificador es correcto
        """
        factores = [5, 4, 3, 2, 7, 6, 5, 4, 3, 2]

        try:
            digitos = [int(self.valor[i]) for i in range(11)]
        except (ValueError, IndexError):
            return False

        suma = sum(digitos[i] * factores[i] for i in range(10))
        resto = suma % 11
        digito_calculado = 11 - resto

        if digito_calculado == 11:
            digito_calculado = 0
        elif digito_calculado == 10:
            digito_calculado = 0

        return digito_calculado == digitos[10]

    def tipo_contribuyente(self) -> str:
        """
        Determina el tipo de contribuyente según el inicio del RUC.

        Returns:
            Tipo de contribuyente
        """
        if not self.valor or len(self.valor) < 2:
            return "DESCONOCIDO"

        inicio = self.valor[:2]

        tipos = {
            "10": "Persona Natural",
            "15": "Persona Natural",
            "17": "Persona Natural",
            "20": "Persona Jurídica",
        }

        return tipos.get(inicio, "OTROS")

    def es_persona_natural(self) -> bool:
        """Verifica si es persona natural."""
        return self.tipo_contribuyente() == "Persona Natural"

    def es_persona_juridica(self) -> bool:
        """Verifica si es persona jurídica."""
        return self.tipo_contribuyente() == "Persona Jurídica"

    def obtener_dni(self) -> str:
        """
        Extrae el número de DNI de un RUC de persona natural.

        Returns:
            Número de DNI (8 dígitos)

        Raises:
            ValueError: Si no es persona natural
        """
        if not self.es_persona_natural():
            raise ValueError("Solo los RUC de persona natural contienen DNI")

        return self.valor[2:10]

    def formato(self) -> str:
        """
        Retorna el RUC formateado con guiones.

        Returns:
            RUC formateado (XX-XXXXXXX-X)
        """
        return f"{self.valor[:2]}-{self.valor[2:10]}-{self.valor[10:]}"

    def __str__(self) -> str:
        """Retorna el valor del RUC como string."""
        return self.valor

    def __eq__(self, other) -> bool:
        """Compara dos RUC."""
        if not isinstance(other, RUC):
            return False
        return self.valor == other.valor

    def __hash__(self) -> int:
        """Hash para usar en sets y dicts."""
        return hash(self.valor)

    @classmethod
    def generar_ruc_desde_dni(cls, dni: str, tipo: str = "10") -> "RUC":
        """
        Genera un RUC a partir de un DNI (para personas naturales).

        Args:
            dni: Número de DNI (8 dígitos)
            tipo: Tipo de persona (10=natural con negocio, 15=natural sin negocio)

        Returns:
            RUC generado

        Raises:
            ValueError: Si el DNI no es válido
        """
        if not dni or len(dni) != 8 or not dni.isdigit():
            raise ValueError("DNI debe tener 8 dígitos numéricos")

        base = f"{tipo}{dni}"

        factores = [5, 4, 3, 2, 7, 6, 5, 4, 3, 2]
        digitos = [int(base[i]) for i in range(10)]
        suma = sum(digitos[i] * factores[i] for i in range(10))
        resto = suma % 11
        digito = 11 - resto

        if digito == 11:
            digito = 0
        elif digito == 10:
            digito = 0

        return cls(f"{base}{digito}")

    @classmethod
    def validar(cls, valor: str) -> bool:
        """
        Valida un RUC sin crear instancia.

        Args:
            valor: RUC a validar

        Returns:
            True si es válido
        """
        try:
            ruc = cls(valor)
            return True
        except ValueError:
            return False
