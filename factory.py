"""
Factory de entidades.

Centraliza la creacion de productos, categorias y favoritos. Lo importante
aca es el id: antes se calculaba con len() + 1 y por eso db.json tenia ids
duplicados (21 y 23 repetidos). Ahora se usa max(id) + 1, que funciona aunque
haya huecos en la lista.
"""

from models import Category, Favorite, Product


class EntityFactory:
    @staticmethod
    def _next_id(items):
        return max((item['id'] for item in items), default=0) + 1

    def create_product(self, name, category, price, existing_products):
        return Product(
            id=self._next_id(existing_products),
            name=name,
            category=category,
            price=price,
        )

    def create_category(self, name, existing_categories):
        return Category(id=self._next_id(existing_categories), name=name)

    def create_favorite(self, user_id, product_id):
        # los favoritos no llevan id propio: la pareja user/product es su identidad
        return Favorite(user_id=user_id, product_id=product_id)
