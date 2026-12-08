"""
Factory de entidades.

Centraliza la creacion de productos, categorias y favoritos. Lo importante
aca es el id: antes se calculaba con len() + 1 y por eso db.json tenia ids
duplicados (21 y 23 repetidos). Ahora se usa max(id) + 1, que funciona aunque
haya huecos en la lista.
"""

from dataclasses import asdict
from datetime import datetime

from models import Category, CartItem, Favorite, Order, Product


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

    def create_cart_item(self, user_id, product_id, quantity):
        # el carrito tampoco lleva id propio: user + product es su identidad
        return CartItem(user_id=user_id, product_id=product_id, quantity=quantity)

    def create_order(self, user_id, lines, breakdown, pricing, existing_orders):
        """Crea un pedido nuevo en estado 'pending'.

        El id usa el mismo max(id) + 1 de las demas entidades. La fecha se
        asigna aca para no meter el reloj dentro del service, y las lineas
        (dataclasses OrderLine) se convierten a dict para guardarlas en el json.
        """
        return Order(
            id=self._next_id(existing_orders),
            user_id=user_id,
            items=[asdict(line) for line in lines],
            pricing=pricing,
            subtotal=breakdown.subtotal,
            discount=breakdown.discount,
            total=breakdown.total,
            status='pending',
            created_at=datetime.now().isoformat(timespec='seconds'),
        )
