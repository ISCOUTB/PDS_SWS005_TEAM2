from flask import request
from flask_restful import Resource


class AuthenticationResource(Resource):
    def __init__(self, auth_service):
        self.auth_service = auth_service

    def post(self):
        data = request.get_json(silent=True)
        if not data:
            return {'message': 'Username and password are required'}, 400

        username = data.get('username')
        password = data.get('password')

        if not username or not password:
            return {'message': 'Username and password are required'}, 400

        token = self.auth_service.authenticate(username, password)
        if token is None:
            return {'message': 'unauthorized'}, 401

        return {'token': token}, 200
