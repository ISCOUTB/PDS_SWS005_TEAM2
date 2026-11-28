from flask import request
from flask_restful import Resource

from config import AUTH_PASSWORD, AUTH_TOKEN, AUTH_USERNAME


class AuthenticationResource(Resource):
    def post(self):
        username = request.json.get('username')
        password = request.json.get('password')

        if username == AUTH_USERNAME and password == AUTH_PASSWORD:
            return {'token': AUTH_TOKEN}, 200
        else:
            return {'message': 'unauthorized'}, 401
