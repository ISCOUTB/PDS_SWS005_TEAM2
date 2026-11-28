from flask import request

from authentication import AuthenticatedResource
from services.exceptions import ApiError


class CategoriesResource(AuthenticatedResource):
    """Coleccion de categorias: GET, POST y DELETE."""

    def __init__(self, category_service):
        self.category_service = category_service

    def get(self):
        return self.category_service.get_all()

    def post(self):
        try:
            data = request.get_json(silent=True) or {}
            self.category_service.create(data.get('name'))
            return {'message': 'Category added successfully'}, 201
        except ApiError as e:
            return {'message': e.message}, e.status_code

    def delete(self):
        try:
            data = request.get_json(silent=True) or {}
            self.category_service.delete(data.get('name'))
            return {'message': 'Category removed successfully'}, 200
        except ApiError as e:
            return {'message': e.message}, e.status_code


class CategoryResource(AuthenticatedResource):
    """Una categoria por id, solo GET.

    Antes la ruta /categories/<id> caia en la misma clase y POST y DELETE
    reventaban con TypeError porque no recibian category_id (bug 7). Ahora
    esos metodos ni existen aca, asi que Flask responde 405 solito.
    """

    def __init__(self, category_service):
        self.category_service = category_service

    def get(self, category_id):
        try:
            return self.category_service.get_by_id(category_id)
        except ApiError as e:
            return {'message': e.message}, e.status_code
