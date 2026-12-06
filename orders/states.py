"""
Ciclo de vida del pedido con el patron State.

Que acciones se permiten depende del estado actual. Con if anidados en el
service, cada estado nuevo obligaria a revisar todas las condiciones. Aca
cada estado es una clase con su tabla de transiciones, y el service solo
pide estado.actual.apply(accion). Los estados no guardan datos, asi que
basta una instancia de cada uno, compartida por toda la app.
"""

from abc import ABC

from services.exceptions import ConflictError, ValidationError

ACTIONS = {'pay', 'ship', 'deliver', 'cancel'}


class OrderState(ABC):
    name = ''
    transitions = {}          # accion -> nombre del estado destino

    def apply(self, action):
        if action not in ACTIONS:
            raise ValidationError(f'Unknown action: {action}')
        if action not in self.transitions:
            raise ConflictError(f'Cannot {action} an order in state {self.name}')
        return get_state(self.transitions[action])


class PendingState(OrderState):
    name = 'pending'
    transitions = {'pay': 'paid', 'cancel': 'cancelled'}


class PaidState(OrderState):
    name = 'paid'
    transitions = {'ship': 'shipped', 'cancel': 'cancelled'}


class ShippedState(OrderState):
    name = 'shipped'
    transitions = {'deliver': 'delivered'}


class DeliveredState(OrderState):
    name = 'delivered'        # estado final, no tiene salidas


class CancelledState(OrderState):
    name = 'cancelled'        # estado final, no tiene salidas


_STATES = {
    'pending': PendingState(),
    'paid': PaidState(),
    'shipped': ShippedState(),
    'delivered': DeliveredState(),
    'cancelled': CancelledState(),
}


def get_state(name):
    """Devuelve la instancia compartida del estado por su nombre."""
    return _STATES[name]
