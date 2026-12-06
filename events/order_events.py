"""
Reacciones al pedido con el patron Observer.

Al crear o cambiar de estado un pedido pasan varias cosas que no son
responsabilidad del checkout: registrar en el log, quitar de favoritos lo
comprado y notificar al cliente. En vez de que OrderService llame a cada
una, el service solo conoce al bus y publica un evento; los observadores
se suscriben en create_app y se ejecutan en orden de suscripcion.

Si un observador falla, el error se registra y el pedido no se revierte:
las reacciones son secundarias.
"""

import logging
from abc import ABC, abstractmethod
from collections import defaultdict

logger = logging.getLogger(__name__)


class OrderObserver(ABC):
    @abstractmethod
    def update(self, event, order):
        """Reacciona a un evento del pedido."""


class OrderEventBus:
    def __init__(self):
        self._observers = defaultdict(list)

    def subscribe(self, event, observer):
        self._observers[event].append(observer)

    def publish(self, event, order):
        for observer in self._observers[event]:
            try:
                observer.update(event, order)
            except Exception:
                logger.exception('observador %s fallo en el evento %s',
                                 observer.__class__.__name__, event)


class OrderLogger(OrderObserver):
    def __init__(self, app_logger):
        self.logger = app_logger

    def update(self, event, order):
        self.logger.info('evento %s del pedido %s (estado %s)',
                         event, order['id'], order['status'])


class FavoritesCleaner(OrderObserver):
    """Quita de favoritos los productos que se acaban de comprar."""

    def __init__(self, favorite_repo):
        self.favorite_repo = favorite_repo

    def update(self, event, order):
        if event != 'order_created':
            return
        for item in order['items']:
            self.favorite_repo.remove_by_user_and_product(
                order['user_id'], item['product_id']
            )


class NotificationMock(OrderObserver):
    """Simula el correo de confirmacion con un log."""

    def __init__(self, app_logger):
        self.logger = app_logger

    def update(self, event, order):
        self.logger.info('simulando notificacion del pedido %s', order['id'])
