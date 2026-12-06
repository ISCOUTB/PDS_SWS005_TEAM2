"""
Excepciones propias de negocio.

Heredan de HTTPException de werkzeug a proposito: flask-restful intercepta
los errores de sus endpoints y los convierte en json, pero a las excepciones
que no son HTTPException les pone 500 generico. Al heredar de HTTPException,
cada error sale con su codigo y su mensaje sin que los endpoints tengan que
andar con try/except.
"""

from werkzeug.exceptions import HTTPException


class ApiError(HTTPException):
    """Error de negocio que se devuelve como respuesta json."""

    def __init__(self, message, status_code):
        super().__init__(description=message)
        self.code = status_code
        self.message = message


class ValidationError(ApiError):
    """Datos invalidos o que rompen una regla de negocio -> 400."""

    def __init__(self, message):
        super().__init__(message, 400)


class NotFoundError(ApiError):
    """La entidad no existe -> 404."""

    def __init__(self, message):
        super().__init__(message, 404)


class ConflictError(ApiError):
    """La peticion es valida pero choca con el estado actual del recurso.

    Se usa para las transiciones de pedido no permitidas: el request esta
    bien formado, pero el pedido ya no puede moverse de ese estado -> 409.
    """

    def __init__(self, message):
        super().__init__(message, 409)
