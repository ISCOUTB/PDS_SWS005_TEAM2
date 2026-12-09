"""
Tests unitarios del bus de eventos del pedido (Observer).

Se usan observadores y loggers falsos para revisar a quien se notifica,
en que orden, y que un observador que falla no frena a los demas.
"""

import logging

from events.order_events import (FavoritesCleaner, NotificationMock,
                                 OrderEventBus, OrderLogger, OrderObserver)

PEDIDO = {
    'id': 1, 'user_id': 1, 'status': 'pending',
    'items': [{'product_id': 1}, {'product_id': 2}],
}


class Grabador(OrderObserver):
    """Observador que anota cada llamada en una lista compartida."""

    def __init__(self, nombre, registro):
        self.nombre = nombre
        self.registro = registro

    def update(self, event, order):
        self.registro.append((self.nombre, event, order['id']))


class Roto(OrderObserver):
    def update(self, event, order):
        raise RuntimeError('fallo a proposito')


class LoggerFalso:
    def __init__(self):
        self.mensajes = []

    def info(self, msg, *args):
        self.mensajes.append(msg % args)


class FavoritosFalso:
    def __init__(self, favoritos):
        self.items = list(favoritos)

    def remove_by_user_and_product(self, user_id, product_id):
        self.items = [f for f in self.items
                      if not (f['user_id'] == user_id and f['product_id'] == product_id)]


# -------------------------------------------------------------------- Bus

def test_publica_a_los_observadores_en_orden_de_suscripcion():
    registro = []
    bus = OrderEventBus()
    bus.subscribe('order_created', Grabador('a', registro))
    bus.subscribe('order_created', Grabador('b', registro))
    bus.publish('order_created', PEDIDO)
    assert registro == [('a', 'order_created', 1), ('b', 'order_created', 1)]


def test_solo_notifica_a_los_suscritos_a_ese_evento():
    registro = []
    bus = OrderEventBus()
    bus.subscribe('order_created', Grabador('creado', registro))
    bus.subscribe('order_status_changed', Grabador('cambio', registro))
    bus.publish('order_status_changed', PEDIDO)
    assert registro == [('cambio', 'order_status_changed', 1)]


def test_publicar_evento_sin_suscriptores_no_falla():
    OrderEventBus().publish('nadie_escucha', PEDIDO)


def test_un_observador_que_falla_no_frena_a_los_siguientes(caplog):
    registro = []
    bus = OrderEventBus()
    bus.subscribe('order_created', Roto())
    bus.subscribe('order_created', Grabador('despues', registro))
    with caplog.at_level(logging.ERROR, logger='events.order_events'):
        bus.publish('order_created', PEDIDO)
    assert registro == [('despues', 'order_created', 1)]
    assert 'Roto' in caplog.text
    assert 'order_created' in caplog.text


# ----------------------------------------------------------- Observadores

def test_order_logger_registra_evento_id_y_estado():
    logger = LoggerFalso()
    OrderLogger(logger).update('order_created', PEDIDO)
    assert logger.mensajes == ['evento order_created del pedido 1 (estado pending)']


def test_notification_mock_registra_la_notificacion():
    logger = LoggerFalso()
    NotificationMock(logger).update('order_created', PEDIDO)
    assert logger.mensajes == ['simulando notificacion del pedido 1']


def test_favorites_cleaner_quita_lo_comprado_solo_de_ese_usuario():
    repo = FavoritosFalso([
        {'user_id': 1, 'product_id': 1},
        {'user_id': 1, 'product_id': 3},   # no se compro
        {'user_id': 2, 'product_id': 1},   # es de otro usuario
    ])
    FavoritesCleaner(repo).update('order_created', PEDIDO)
    assert repo.items == [
        {'user_id': 1, 'product_id': 3},
        {'user_id': 2, 'product_id': 1},
    ]


def test_favorites_cleaner_ignora_otros_eventos():
    favoritos = [{'user_id': 1, 'product_id': 1}]
    repo = FavoritosFalso(favoritos)
    FavoritesCleaner(repo).update('order_status_changed', PEDIDO)
    assert repo.items == favoritos
