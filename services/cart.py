"""
Reglas de negocio del carrito.

El service une las filas del carrito (user + product + quantity) con los
datos actuales del producto para armar las lineas que ve el frontend, y
aplica la politica de precios cuando se pide el total. Es la unica puerta
que usan los endpoints (Facade), igual que el resto de services.
"""

from dataclasses import asdict

from config import MAX_ITEMS_PER_PRODUCT
from services.exceptions import NotFoundError, ValidationError


class CartService:
    def __init__(self, cart_repo, product_repo, factory, pricing):
        self.cart_repo = cart_repo
        self.product_repo = product_repo
        self.factory = factory
        self.pricing = pricing

    def get_cart(self, user_id):
        # se listan todas las filas, incluidas las de productos que ya no
        # existen, marcadas con available=False para que el frontend las
        # muestre y permita quitarlas
        items = []
        for item in self.cart_repo.get_by_user(user_id):
            product = self.product_repo.get_by_id(item['product_id'])
            if product is None:
                items.append(self._unavailable_line(item))
            else:
                items.append(self._line_for(item, product))
        item_count = sum(line['quantity'] for line in items)
        subtotal = round(sum(line['line_total'] for line in items
                             if line['line_total'] is not None), 2)
        return {
            'user_id': user_id,
            'items': items,
            'item_count': item_count,
            'subtotal': subtotal,
        }

    def get_lines(self, user_id):
        """Devuelve solo las lineas disponibles (producto existente).

        El checkout se apoya en get_missing_product_ids para detectar las
        que ya no existen y cortar con el validador ProductsExist.
        """
        lines = []
        for item in self.cart_repo.get_by_user(user_id):
            product = self.product_repo.get_by_id(item['product_id'])
            if product is None:
                continue
            lines.append(self._line_for(item, product))
        return lines

    def _line_for(self, item, product):
        quantity = item['quantity']
        return {
            'product_id': product['id'],
            'name': product['name'],
            'category': product['category'],
            'unit_price': product['price'],
            'quantity': quantity,
            'line_total': round(product['price'] * quantity, 2),
            'available': True,
        }

    def _unavailable_line(self, item):
        return {
            'product_id': item['product_id'],
            'name': None,
            'category': None,
            'unit_price': None,
            'quantity': item['quantity'],
            'line_total': None,
            'available': False,
        }

    def get_missing_product_ids(self, user_id):
        """Ids de productos que estan en el carrito pero ya no existen."""
        return [
            item['product_id'] for item in self.cart_repo.get_by_user(user_id)
            if self.product_repo.get_by_id(item['product_id']) is None
        ]

    def add_item(self, user_id, product_id, quantity=1):
        user_id = self._as_int(user_id, 'user_id')
        product_id = self._as_int(product_id, 'product_id')
        quantity = self._as_int(quantity, 'quantity')

        if quantity < 1 or quantity > MAX_ITEMS_PER_PRODUCT:
            raise ValidationError(
                f'Quantity must be between 1 and {MAX_ITEMS_PER_PRODUCT}'
            )

        if self.product_repo.get_by_id(product_id) is None:
            raise NotFoundError('Product not found')

        existing = self.cart_repo.find_item(user_id, product_id)
        if existing:
            # si ya estaba, se suma la cantidad, sin pasarse del maximo
            new_quantity = existing['quantity'] + quantity
            if new_quantity > MAX_ITEMS_PER_PRODUCT:
                raise ValidationError(
                    f'Quantity must be between 1 and {MAX_ITEMS_PER_PRODUCT}'
                )
            self.cart_repo.update_quantity(user_id, product_id, new_quantity)
        else:
            item = self.factory.create_cart_item(user_id, product_id, quantity)
            self.cart_repo.add(asdict(item))

        return self.get_cart(user_id)

    def remove_item(self, user_id, product_id):
        user_id = self._as_int(user_id, 'user_id')
        product_id = self._as_int(product_id, 'product_id')

        if self.cart_repo.find_item(user_id, product_id) is None:
            raise NotFoundError('Product not in cart')

        self.cart_repo.remove_item(user_id, product_id)
        return self.get_cart(user_id)

    def get_total(self, user_id, pricing_code):
        lines = self.get_lines(user_id)
        strategy = self.pricing.get(pricing_code)
        return asdict(strategy.calculate(lines))

    def clear(self, user_id):
        self.cart_repo.clear_user(user_id)

    @staticmethod
    def _as_int(value, field):
        # bool es subclase de int y los decimales se truncarian con int()
        # (2.9 -> 2), asi que los rechazamos en vez de convertirlos en silencio
        if isinstance(value, (bool, float)):
            raise ValidationError(f'{field} must be an integer')
        try:
            return int(value)
        except (TypeError, ValueError):
            raise ValidationError(f'{field} must be an integer')
