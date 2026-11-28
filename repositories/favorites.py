from repositories.base import BaseRepository


class FavoriteRepository(BaseRepository):
    key = 'favorites'

    def remove_by_user_and_product(self, user_id, product_id):
        return self.remove_where(
            lambda f: f.get('user_id') == user_id and f.get('product_id') == product_id
        )
