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
        # si action no es un string (p.ej. una lista) la comparacion contra el
        # set ACTIONS revienta con TypeError; lo validamos antes
        if not isinstance(action, str):
            raise ValidationError('Action must be a string')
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
    """Devuelve la instancia compartida del estado por su nombre.

    Si el estado guardado no es ninguno de los conocidos, se responde un
    error de negocio (409) en vez de reventar con KeyError y un 500.
    """
    state = _STATES.get(name)
    if state is None:
        raise ConflictError(f'Unknown order status: {name}')
    return state
