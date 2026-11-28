from flask_restful import reqparse

from authentication import AuthenticatedResource
from factory import EntityFactory
from repositories.categories import CategoryRepository
from services.categories import CategoryService
from services.exceptions import ApiError
from utils.json_store import JsonStore


class CategoriesResource(AuthenticatedResource):
    def __init__(self):
        store = JsonStore()
        self.category_service = CategoryService(
            CategoryRepository(store),
            EntityFactory(),
        )
        self.parser = reqparse.RequestParser()

    def get(self, category_id=None):
        try:
            if category_id is not None:
                return self.category_service.get_by_id(category_id)
            return self.category_service.get_all()
        except ApiError as e:
            return {'message': e.message}, e.status_code

    def post(self):
        self.parser.add_argument('name', type=str, required=True, help='Name of the category')
        args = self.parser.parse_args()

        try:
            self.category_service.create(args['name'])
            return {'message': 'Category added successfully'}, 201
        except ApiError as e:
            return {'message': e.message}, e.status_code

    def delete(self):
        self.parser.add_argument('name', type=str, required=True, help='Name of the category')
        args = self.parser.parse_args()

        try:
            self.category_service.delete(args['name'])
            return {'message': 'Category removed successfully'}, 200
        except ApiError as e:
            return {'message': e.message}, e.status_code
