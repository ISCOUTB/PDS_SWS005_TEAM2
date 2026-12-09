"""
Autenticacion de la api: patrones Strategy y Decorator.

- El validador de token es una Strategy: hoy es un token estatico, pero si
  algun dia cambiamos a JWT solo hay que escribir otra clase TokenValidator
  e inyectarla, sin tocar los endpoints.
- La validacion en los endpoints se hace con el decorador @require_auth y la
  clase AuthenticatedResource. Antes el mismo bloque de chequeo estaba
  copiado 8 veces y ademas a POST /products se le olvido pedir token.
- El AuthService se arma una sola vez en create_app y queda en
  `app.extensions['auth_service']`. Asi /auth y @require_auth usan la misma
  instancia, y cambiar el validador en create_app cambia los dos.
"""

import hmac
from abc import ABC, abstractmethod
from functools import wraps

from flask import current_app, request
from flask_restful import Resource

from config import AUTH_PASSWORD, AUTH_TOKEN, AUTH_USERNAME

AUTH_SERVICE_KEY = 'auth_service'


def _same_secret(given, expected):
    """Compara secretos en tiempo constante (evita ataques de tiempo)."""
    if not isinstance(given, str):
        return False
    return hmac.compare_digest(given.encode(), expected.encode())


class TokenValidator(ABC):
    @abstractmethod
    def is_valid(self, token):
        """Dice si un token es valido."""


class StaticTokenValidator(TokenValidator):
    """Compara el token contra la constante de config. Es de mentira, pero
    para la actividad sirve."""

    def is_valid(self, token):
        return _same_secret(token, AUTH_TOKEN)


class AuthService:
    """Login y validacion de tokens, usando una strategy para validar."""

    def __init__(self, validator):
        self.validator = validator

    def authenticate(self, username, password):
        # se evaluan las dos comparaciones siempre, sin cortocircuito
        user_ok = _same_secret(username, AUTH_USERNAME)
        password_ok = _same_secret(password, AUTH_PASSWORD)
        if user_ok and password_ok:
            return AUTH_TOKEN
        return None

    def token_is_valid(self, token):
        return self.validator.is_valid(token)


def require_auth(func):
    """Decorador: exige el header Authorization con token valido."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return {'message': 'Unauthorized access token not found'}, 401
        auth_service = current_app.extensions[AUTH_SERVICE_KEY]
        if not auth_service.token_is_valid(token):
            return {'message': 'Unauthorized invalid token'}, 401
        return func(*args, **kwargs)

    return wrapper


class AuthenticatedResource(Resource):
    """Base para los recursos que piden token. Le aplica @require_auth a
    todos los metodos del recurso."""

    method_decorators = [require_auth]
