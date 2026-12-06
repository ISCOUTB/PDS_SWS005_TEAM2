from flask import request

from authentication import AuthenticatedResource


class OrdersResource(AuthenticatedResource):
    """GET /orders?user_id= y POST /orders (checkout)."""

    def __init__(self, order_service):
        self.order_service = order_service

    def get(self):
        return self.order_service.list_by_user(request.args.get('user_id'))

    def post(self):
        data = request.get_json(silent=True) or {}
        order = self.order_service.checkout(
            data.get('user_id'),
            data.get('pricing'),
        )
        return {'message': 'Order created', 'order': order}, 201


class OrderResource(AuthenticatedResource):
    """GET y PATCH /orders/<order_id>."""

    def __init__(self, order_service):
        self.order_service = order_service

    def get(self, order_id):
        return self.order_service.get_by_id(order_id)

    def patch(self, order_id):
        data = request.get_json(silent=True) or {}
        order = self.order_service.change_status(order_id, data.get('action'))
        return {'message': 'Order status updated', 'order': order}, 200
