from flask import request

from authentication import AuthenticatedResource


class CartResource(AuthenticatedResource):
    """GET /cart/<user_id>: contenido del carrito de un usuario."""

    def __init__(self, cart_service):
        self.cart_service = cart_service

    def get(self, user_id):
        return self.cart_service.get_cart(user_id)


class CartItemsResource(AuthenticatedResource):
    """POST y DELETE /cart/items: agregar o quitar un producto."""

    def __init__(self, cart_service):
        self.cart_service = cart_service

    def post(self):
        data = request.get_json(silent=True) or {}
        cart = self.cart_service.add_item(
            data.get('user_id'),
            data.get('product_id'),
            data.get('quantity', 1),
        )
        return {'message': 'Product added to cart', 'cart': cart}, 201

    def delete(self):
        data = request.get_json(silent=True) or {}
        cart = self.cart_service.remove_item(
            data.get('user_id'),
            data.get('product_id'),
        )
        return {'message': 'Product removed from cart', 'cart': cart}, 200


class CartTotalResource(AuthenticatedResource):
    """GET /cart/<user_id>/total?pricing=: total con una politica de precios."""

    def __init__(self, cart_service):
        self.cart_service = cart_service

    def get(self, user_id):
        pricing_code = request.args.get('pricing', 'REGULAR')
        return self.cart_service.get_total(user_id, pricing_code)


class PricingResource(AuthenticatedResource):
    """GET /pricing: codigos disponibles para el selector del frontend."""

    def __init__(self, pricing):
        self.pricing = pricing

    def get(self):
        return self.pricing.codes()
