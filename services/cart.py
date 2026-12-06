"""
Reglas de negocio del carrito.

El service une las filas del carrito (user + product + quantity) con los
datos actuales del producto para armar las lineas que ve el frontend, y
aplica la politica de precios cuando se pide el total. Es la unica puerta
que usan los endpoints (Facade), igual que el resto de services.
"""

from dataclasses import asdict

from services.exceptions import NotFoundError, ValidationError


class CartService:
    def __init__(self, cart_repo, product_repo, factory, pricing):
        self.cart_repo = cart_repo
        self.product_repo = product_repo
        self.factory = factory
        self.pricing = pricing

    def get_cart(self, user_id):
        lines = self.get_lines(user_id)
        item_count = sum(line['quantity'] for line in lines)
        subtotal = round(sum(line['line_total'] for line in lines), 2)
        return {
            'user_id': user_id,
            'items': lines,
            'item_count': item_count,
            'subtotal': subtotal,
        }

    def get_lines(self, user_id):
        """Devuelve las lineas del carrito unidas al producto actual.

        Si un producto dejo de existir, la linea se omite: el checkout se
        encarga de detectarlo con el validador ProductsExist.
        """
        lines = []
        for item in self.cart_repo.get_by_user(user_id):
            product = self.product_repo.get_by_id(item['product_id'])
            if product is None:
                continue
            quantity = item['quantity']
            lines.append({
                'product_id': product['id'],
                'name': product['name'],
                'category': product['category'],
                'unit_price': product['price'],
                'quantity': quantity,
                'line_total': round(product['price'] * quantity, 2),
            })
        return lines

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

        if quantity < 1 or quantity > 10:
            raise ValidationError('Quantity must be between 1 and 10')

        if self.product_repo.get_by_id(product_id) is None:
            raise NotFoundError('Product not found')

        existing = self.cart_repo.find_item(user_id, product_id)
        if existing:
            # si ya estaba, se suma la cantidad, sin pasarse del maximo
            new_quantity = existing['quantity'] + quantity
            if new_quantity > 10:
                raise ValidationError('Quantity must be between 1 and 10')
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
        try:
            return int(value)
        except (TypeError, ValueError):
            raise ValidationError(f'{field} must be an integer')
