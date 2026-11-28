"""
Excepciones propias de negocio.

Los services las lanzan y los endpoints (o el error handler global) las
convierten en una respuesta json con el codigo de estado adecuado.
"""


class ApiError(Exception):
    """Error de negocio que se puede devolver como respuesta json."""

    def __init__(self, message, status_code):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class ValidationError(ApiError):
    """Datos invalidos o que rompen una regla de negocio -> 400."""

    def __init__(self, message):
        super().__init__(message, 400)


class NotFoundError(ApiError):
    """La entidad no existe -> 404."""

    def __init__(self, message):
        super().__init__(message, 404)
