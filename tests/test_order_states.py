"""
Tests unitarios del ciclo de vida del pedido (State).

Se recorre la tabla de transiciones completa: cada par (estado, accion)
o lleva al estado esperado o lanza ConflictError (409). Las acciones que
no existen o que no son string son ValidationError (400).
"""

import pytest

from orders.states import ACTIONS, get_state
from services.exceptions import ConflictError, ValidationError

TRANSICIONES_VALIDAS = {
    ('pending', 'pay'): 'paid',
    ('pending', 'cancel'): 'cancelled',
    ('paid', 'ship'): 'shipped',
    ('paid', 'cancel'): 'cancelled',
    ('shipped', 'deliver'): 'delivered',
}

ESTADOS = ['pending', 'paid', 'shipped', 'delivered', 'cancelled']

TRANSICIONES_INVALIDAS = [
    (estado, accion)
    for estado in ESTADOS
    for accion in sorted(ACTIONS)
    if (estado, accion) not in TRANSICIONES_VALIDAS
]


@pytest.mark.parametrize('estado, accion', list(TRANSICIONES_VALIDAS))
def test_transicion_valida_lleva_al_estado_esperado(estado, accion):
    nuevo = get_state(estado).apply(accion)
    assert nuevo.name == TRANSICIONES_VALIDAS[(estado, accion)]


@pytest.mark.parametrize('estado, accion', TRANSICIONES_INVALIDAS)
def test_transicion_no_permitida_da_conflict(estado, accion):
    with pytest.raises(ConflictError) as error:
        get_state(estado).apply(accion)
    assert error.value.code == 409


def test_flujo_completo_hasta_entregado():
    estado = get_state('pending')
    for accion in ['pay', 'ship', 'deliver']:
        estado = estado.apply(accion)
    assert estado.name == 'delivered'


@pytest.mark.parametrize('estado_final', ['delivered', 'cancelled'])
def test_estados_finales_no_tienen_salidas(estado_final):
    for accion in ACTIONS:
        with pytest.raises(ConflictError):
            get_state(estado_final).apply(accion)


@pytest.mark.parametrize('accion', ['refund', '', 'PAY', ' pay'])
def test_accion_desconocida_da_validation_error(accion):
    with pytest.raises(ValidationError) as error:
        get_state('pending').apply(accion)
    assert error.value.code == 400


@pytest.mark.parametrize('accion', [None, 1, ['pay'], {'pay': 1}])
def test_accion_que_no_es_string_da_validation_error(accion):
    with pytest.raises(ValidationError):
        get_state('pending').apply(accion)


def test_get_state_devuelve_la_misma_instancia_compartida():
    assert get_state('paid') is get_state('paid')
    assert get_state('pending').apply('pay') is get_state('paid')


@pytest.mark.parametrize('nombre', ['refunded', '', None, 'PENDING'])
def test_get_state_desconocido_da_conflict(nombre):
    with pytest.raises(ConflictError):
        get_state(nombre)
