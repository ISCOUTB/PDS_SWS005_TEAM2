"""
Autenticacion de la api: patrones Strategy y Decorator.

- El validador de token es una Strategy: hoy es un token estatico, pero si
  algun dia cambiamos a JWT solo hay que escribir otra clase TokenValidator
  e inyectarla, sin tocar los endpoints.
- La validacion en los endpoints se hace con el decorador @require_auth y la
  clase AuthenticatedResource. Antes el mismo bloque de chequeo estaba
  copiado 8 veces y ademas a POST /products se le olvido pedir token.
"""

from abc import ABC, abstractmethod
from functools import wraps

from flask import request
from flask_restful import Resource

from config import AUTH_PASSWORD, AUTH_TOKEN, AUTH_USERNAME


class TokenValidator(ABC):
    @abstractmethod
    def is_valid(self, token):
        """Dice si un token es valido."""


class StaticTokenValidator(TokenValidator):
    """Compara el token contra la constante de config. Es de mentira, pero
    para la actividad sirve."""

    def is_valid(self, token):
        return token == AUTH_TOKEN


class AuthService:
    """Login y validacion de tokens, usando una strategy para validar."""

    def __init__(self, validator):
        self.validator = validator

    def authenticate(self, username, password):
        if username == AUTH_USERNAME and password == AUTH_PASSWORD:
            return AUTH_TOKEN
        return None

    def token_is_valid(self, token):
        return self.validator.is_valid(token)


# instancia compartida por la app (mas adelante se arma con la app factory)
auth_service = AuthService(StaticTokenValidator())


def require_auth(func):
    """Decorador: exige el header Authorization con token valido."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return {'message': 'Unauthorized access token not found'}, 401
        if not auth_service.token_is_valid(token):
            return {'message': 'Unauthorized invalid token'}, 401
        return func(*args, **kwargs)

    return wrapper


class AuthenticatedResource(Resource):
    """Base para los recursos que piden token. Le aplica @require_auth a
    todos los metodos del recurso."""

    method_decorators = [require_auth]
