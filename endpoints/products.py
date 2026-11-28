from dataclasses import asdict

from flask import request
from flask_restful import Resource, reqparse

from config import AUTH_TOKEN
from factory import EntityFactory
from repositories.products import ProductRepository
from utils.json_store import JsonStore


def is_valid_token(token):
    return token == AUTH_TOKEN


class ProductsResource(Resource):
    def __init__(self):
        # el JsonStore es singleton, no importa que se pida en cada request
        self.products_repo = ProductRepository(JsonStore())
        self.factory = EntityFactory()

    def get(self, product_id=None):
        token = request.headers.get('Authorization')
        category_filter = request.args.get('category')

        if not token:
            return {'message': 'Unauthorized acces token not found'}, 401

        if not is_valid_token(token):
            return {'message': 'Unauthorized invalid token'}, 401

        if category_filter:
            return self.products_repo.get_by_category(category_filter)

        if product_id is not None:
            product = self.products_repo.get_by_id(product_id)
            if product is not None:
                return product
            return {'message': 'Product not found'}, 404

        return self.products_repo.get_all()

    def post(self):
        token = request.headers.get('Authorization')
        parser = reqparse.RequestParser()
        parser.add_argument('name', type=str, required=True, help='Name of the product')
        parser.add_argument('category', type=str, required=True, help='Category of the product')
        parser.add_argument('price', type=float, required=True, help='Price of the product')

        args = parser.parse_args()
        new_product = self.factory.create_product(
            args['name'],
            args['category'],
            args['price'],
            self.products_repo.get_all(),
        )

        self.products_repo.add(asdict(new_product))
        return {'mensaje': 'Product added', 'product': asdict(new_product)}, 201
