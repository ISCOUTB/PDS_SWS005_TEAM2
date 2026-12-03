"""
Reglas de negocio de favoritos.

Antes se podia agregar a favoritos un producto que no existe. Ahora el
service lo valida antes de guardar.
"""

from dataclasses import asdict

from services.exceptions import NotFoundError, ValidationError


class FavoriteService:
    def __init__(self, favorite_repo, product_repo, factory):
        self.favorite_repo = favorite_repo
        self.product_repo = product_repo
        self.factory = factory

    def get_all(self):
        return self.favorite_repo.get_all()

    def create(self, user_id, product_id):
        user_id = self._as_int(user_id, 'user_id')
        product_id = self._as_int(product_id, 'product_id')

        if self.product_repo.get_by_id(product_id) is None:
            raise NotFoundError('Product not found')

        favorite = self.factory.create_favorite(user_id, product_id)
        return self.favorite_repo.add(asdict(favorite))

    def delete(self, user_id, product_id):
        user_id = self._as_int(user_id, 'user_id')
        product_id = self._as_int(product_id, 'product_id')
        self.favorite_repo.remove_by_user_and_product(user_id, product_id)

    @staticmethod
    def _as_int(value, field):
        try:
            return int(value)
        except (TypeError, ValueError):
            raise ValidationError(f'{field} must be an integer')
