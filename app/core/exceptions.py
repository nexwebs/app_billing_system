"""
Excepciones personalizadas del dominio.
"""


class DomainException(Exception):
    """Excepción base del dominio."""

    pass


class EntityNotFound(DomainException):
    """Entidad no encontrada en la base de datos."""

    pass


class ValidationError(DomainException):
    """Error de validación de datos."""

    pass


class AuthenticationError(DomainException):
    """Error de autenticación."""

    pass


class AuthorizationError(DomainException):
    """Error de autorización - usuario sin permisos."""

    pass


class BusinessRuleError(DomainException):
    """Violación de regla de negocio."""

    pass


class DuplicateError(DomainException):
    """Entidad duplicada (unique constraint violation)."""

    pass
