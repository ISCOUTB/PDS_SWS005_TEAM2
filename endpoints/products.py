from flask import request
from flask_restful import reqparse

from authentication import AuthenticatedResource
from factory import EntityFactory
from repositories.categories import CategoryRepository
from repositories.products import ProductRepository
from services.exceptions import ApiError
from services.products import ProductService
from utils.json_store import JsonStore


class ProductsResource(AuthenticatedResource):
    def __init__(self):
        store = JsonStore()
        self.product_service = ProductService(
            ProductRepository(store),
            CategoryRepository(store),
            EntityFactory(),
        )

    def get(self, product_id=None):
        try:
            category_filter = request.args.get('category')
            if category_filter:
                return self.product_service.get_by_category(category_filter)

            if product_id is not None:
                return self.product_service.get_by_id(product_id)

            return self.product_service.get_all()
        except ApiError as e:
            return {'message': e.message}, e.status_code

    def post(self):
        parser = reqparse.RequestParser()
        parser.add_argument('name', type=str, required=True, help='Name of the product')
        parser.add_argument('category', type=str, required=True, help='Category of the product')
        parser.add_argument('price', type=float, required=True, help='Price of the product')
        args = parser.parse_args()

        try:
            product = self.product_service.create(
                args['name'], args['category'], args['price']
            )
            return {'mensaje': 'Product added', 'product': product}, 201
        except ApiError as e:
            return {'message': e.message}, e.status_code
