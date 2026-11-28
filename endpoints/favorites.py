from flask import request

from authentication import AuthenticatedResource
from services.exceptions import ApiError


class FavoritesResource(AuthenticatedResource):
    def __init__(self, favorite_service):
        self.favorite_service = favorite_service

    def get(self):
        return self.favorite_service.get_all(), 200

    def post(self):
        try:
            data = request.get_json(silent=True) or {}
            favorite = self.favorite_service.create(
                data.get('user_id'),
                data.get('product_id'),
            )
            return {'message': 'Product added to favorites', 'favorite': favorite}, 201
        except ApiError as e:
            return {'message': e.message}, e.status_code

    def delete(self):
        try:
            data = request.get_json(silent=True) or {}
            self.favorite_service.delete(
                data.get('user_id'),
                data.get('product_id'),
            )
            return {'message': 'Product removed from favorites'}, 200
        except ApiError as e:
            return {'message': e.message}, e.status_code
