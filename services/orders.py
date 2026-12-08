"""
Reglas de negocio de los pedidos.

El checkout orquesta: junta las lineas del carrito, valida con la cadena,
calcula el precio con la strategy, crea el pedido con el factory, lo guarda,
vacia el carrito y publica el evento. El service no conoce a quien escucha
ni las reglas concretas: todo se inyecta desde create_app.
"""

import threading
from dataclasses import asdict

from checkout.validators import CheckoutContext
from models import OrderLine
from orders.states import get_state
from services.exceptions import NotFoundError, ValidationError


class OrderService:
    def __init__(self, order_repo, cart_service, validator, pricing, event_bus, factory):
        self.order_repo = order_repo
        self.cart_service = cart_service
        self.validator = validator
        self.pricing = pricing
        self.event_bus = event_bus
        self.factory = factory
        self._lock = threading.Lock()

    def checkout(self, user_id, pricing_code):
        # el lock evita que dos checkouts simultaneos (doble clic) lean el
        # mismo carrito y calculen el mismo id de pedido
        with self._lock:
            return self._do_checkout(user_id, pricing_code)

    def _do_checkout(self, user_id, pricing_code):
        user_id = self._as_int(user_id, 'user_id')

        lines = self.cart_service.get_lines(user_id)
        missing = self.cart_service.get_missing_product_ids(user_id)

        context = CheckoutContext(user_id=user_id, lines=lines, missing_products=missing)
        self.validator.validate(context)

        strategy = self.pricing.get(pricing_code)
        breakdown = strategy.calculate(lines)

        # el pedido guarda una copia de cada producto al momento de la compra
        order_lines = [
            OrderLine(
                product_id=line['product_id'],
                name=line['name'],
                category=line['category'],
                unit_price=line['unit_price'],
                quantity=line['quantity'],
            )
            for line in lines
        ]

        order = self.factory.create_order(
            user_id,
            order_lines,
            breakdown,
            strategy.code,
            self.order_repo.get_all(),
        )

        self.order_repo.add(asdict(order))
        self.cart_service.clear(user_id)
        self.event_bus.publish('order_created', asdict(order))
        return asdict(order)

    def list_by_user(self, user_id):
        user_id = self._as_int(user_id, 'user_id')
        orders = self.order_repo.get_by_user(user_id)
        # del mas reciente al mas antiguo. El id desempata cuando dos pedidos
        # se crean en el mismo segundo (el timestamp guarda esa precision)
        return sorted(orders, key=lambda o: (o['created_at'], o['id']), reverse=True)

    def get_by_id(self, order_id):
        order = self.order_repo.get_by_id(order_id)
        if order is None:
            raise NotFoundError('Order not found')
        return order

    def change_status(self, order_id, action):
        order = self.order_repo.get_by_id(order_id)
        if order is None:
            raise NotFoundError('Order not found')

        current = get_state(order['status'])
        new_state = current.apply(action)
        order['status'] = new_state.name
        self.order_repo.update(order)
        self.event_bus.publish('order_status_changed', order)
        return order

    @staticmethod
    def _as_int(value, field):
        if isinstance(value, (bool, float)):
            raise ValidationError(f'{field} must be an integer')
        try:
            return int(value)
        except (TypeError, ValueError):
            raise ValidationError(f'{field} must be an integer')
