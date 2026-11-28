from flask_restful import reqparse

from authentication import AuthenticatedResource
from factory import EntityFactory
from repositories.favorites import FavoriteRepository
from repositories.products import ProductRepository
from services.exceptions import ApiError
from services.favorites import FavoriteService
from utils.json_store import JsonStore


class FavoritesResource(AuthenticatedResource):
    def __init__(self):
        store = JsonStore()
        self.favorite_service = FavoriteService(
            FavoriteRepository(store),
            ProductRepository(store),
            EntityFactory(),
        )

    def get(self):
        return self.favorite_service.get_all(), 200

    def post(self):
        parser = reqparse.RequestParser()
        parser.add_argument('user_id', type=int, required=True, help='User ID')
        parser.add_argument('product_id', type=int, required=True, help='Product ID')
        args = parser.parse_args()

        try:
            favorite = self.favorite_service.create(args['user_id'], args['product_id'])
            return {'message': 'Product added to favorites', 'favorite': favorite}, 201
        except ApiError as e:
            return {'message': e.message}, e.status_code

    def delete(self):
        parser = reqparse.RequestParser()
        parser.add_argument('user_id', type=int, required=True, help='User ID')
        parser.add_argument('product_id', type=int, required=True, help='Product ID')
        args = parser.parse_args()

        try:
            self.favorite_service.delete(args['user_id'], args['product_id'])
            return {'message': 'Product removed from favorites'}, 200
        except ApiError as e:
            return {'message': e.message}, e.status_code
