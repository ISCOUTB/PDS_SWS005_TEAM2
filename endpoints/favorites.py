from flask_restful import reqparse

from authentication import AuthenticatedResource
from repositories.favorites import FavoriteRepository
from utils.json_store import JsonStore


class FavoritesResource(AuthenticatedResource):
    def __init__(self):
        self.favorites_repo = FavoriteRepository(JsonStore())

    def get(self):
        return self.favorites_repo.get_all(), 200

    def post(self):
        parser = reqparse.RequestParser()
        parser.add_argument('user_id', type=int, required=True, help='User ID')
        parser.add_argument('product_id', type=int, required=True, help='Product ID')
        args = parser.parse_args()

        new_favorite = {
            'user_id': args['user_id'],
            'product_id': args['product_id']
        }

        self.favorites_repo.add(new_favorite)
        return {'message': 'Product added to favorites', 'favorite': new_favorite}, 201

    def delete(self):
        parser = reqparse.RequestParser()
        parser.add_argument('user_id', type=int, required=True, help='User ID')
        parser.add_argument('product_id', type=int, required=True, help='Product ID')
        args = parser.parse_args()

        self.favorites_repo.remove_by_user_and_product(args['user_id'], args['product_id'])
        return {'message': 'Product removed from favorites'}, 200
