from dataclasses import asdict

from flask import request
from flask_restful import Resource, reqparse

from config import AUTH_TOKEN
from factory import EntityFactory
from repositories.categories import CategoryRepository
from utils.json_store import JsonStore


def is_valid_token(token):
    return token == AUTH_TOKEN


class CategoriesResource(Resource):
    def __init__(self):
        self.categories_repo = CategoryRepository(JsonStore())
        self.factory = EntityFactory()
        self.parser = reqparse.RequestParser()

    def get(self, category_id=None):
        token = request.headers.get('Authorization')
        if not token:
            return {'message': 'Unauthorized acces token not found'}, 401
        if not is_valid_token(token):
            return {'message': 'Unauthorized invalid token'}, 401

        if category_id is not None:
            category = self.categories_repo.get_by_id(category_id)
            if category is not None:
                return category
            return {'message': 'Category not found'}, 404

        return self.categories_repo.get_all()

    def post(self):
        token = request.headers.get('Authorization')
        if not token:
            return {'message': 'Unauthorized acces token not found'}, 401
        if not is_valid_token(token):
            return {'message': 'Unauthorized invalid token'}, 401

        self.parser.add_argument('name', type=str, required=True, help='Name of the category')
        args = self.parser.parse_args()
        new_category_name = args['name']

        categories = self.categories_repo.get_all()
        if new_category_name in categories:
            return {'message': 'Category already exists'}, 400

        new_category = self.factory.create_category(new_category_name, categories)

        self.categories_repo.add(asdict(new_category))
        return {'message': 'Category added successfully'}, 201

    def delete(self):
        token = request.headers.get('Authorization')
        if not token:
            return {'message': 'Unauthorized acces token not found'}, 401
        if not is_valid_token(token):
            return {'message': 'Unauthorized invalid token'}, 401

        self.parser.add_argument('name', type=str, required=True, help='Name of the category')
        args = self.parser.parse_args()
        category_name = args['name']

        if not category_name:
            return {'message': 'Category name is required'}, 400

        removed = self.categories_repo.remove_by_name(category_name)
        if not removed:
            return {'message': 'Category not found'}, 404

        return {'message': 'Category removed successfully'}, 200
