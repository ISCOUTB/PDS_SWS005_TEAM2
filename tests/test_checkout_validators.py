"""
Tests unitarios de la cadena de validacion del checkout (Chain of
Responsibility).

Primero cada eslabon por separado, con sus valores limite, y despues la
cadena armada igual que en create_app para revisar el orden y el corte en
el primer error.
"""

import pytest

from checkout.validators import (CartNotEmpty, CheckoutContext,
                                 CheckoutValidator, MinimumAmount,
                                 ProductsExist, ValidQuantities)
from config import MAX_ITEMS_PER_PRODUCT
from services.exceptions import NotFoundError, ValidationError


def _linea(quantity=1, line_total=20.0, product_id=1):
    return {'product_id': product_id, 'quantity': quantity,
            'line_total': line_total}


def _contexto(lines=None, missing=None):
    return CheckoutContext(user_id=1, lines=lines or [],
                           missing_products=missing or [])


class Espia(CheckoutValidator):
    """Eslabon que solo registra que lo llamaron."""

    def __init__(self):
        super().__init__()
        self.llamado = False

    def _check(self, context):
        self.llamado = True


# --------------------------------------------------------------- Contexto

def test_contexto_suma_el_subtotal_redondeado():
    ctx = _contexto([_linea(line_total=0.1), _linea(line_total=0.2, product_id=2)])
    assert ctx.subtotal == 0.3


def test_contexto_sin_lineas_tiene_subtotal_cero():
    assert _contexto().subtotal == 0


# ------------------------------------------------------------ CartNotEmpty

def test_carrito_vacio_da_validation_error():
    with pytest.raises(ValidationError, match='Cart is empty'):
        CartNotEmpty().validate(_contexto())


def test_carrito_con_lineas_pasa():
    CartNotEmpty().validate(_contexto([_linea()]))


def test_carrito_solo_con_productos_faltantes_no_se_toma_como_vacio():
    # le deja el error a ProductsExist, que da un mensaje mas util
    CartNotEmpty().validate(_contexto(missing=[99]))


# ----------------------------------------------------------- ProductsExist

def test_producto_faltante_da_not_found_con_el_primer_id():
    with pytest.raises(NotFoundError, match='Product not found: 7') as error:
        ProductsExist().validate(_contexto([_linea()], missing=[7, 8]))
    assert error.value.code == 404


def test_sin_productos_faltantes_pasa():
    ProductsExist().validate(_contexto([_linea()]))


# --------------------------------------------------------- ValidQuantities

@pytest.mark.parametrize('cantidad', [1, MAX_ITEMS_PER_PRODUCT])
def test_cantidades_en_el_limite_pasan(cantidad):
    ValidQuantities().validate(_contexto([_linea(quantity=cantidad)]))


@pytest.mark.parametrize('cantidad', [0, -1, MAX_ITEMS_PER_PRODUCT + 1])
def test_cantidades_fuera_de_rango_dan_validation_error(cantidad):
    with pytest.raises(ValidationError, match='product 5'):
        ValidQuantities().validate(_contexto([_linea(quantity=cantidad, product_id=5)]))


def test_cantidades_respeta_el_maximo_configurado():
    with pytest.raises(ValidationError):
        ValidQuantities(max_per_product=2).validate(_contexto([_linea(quantity=3)]))


def test_cantidades_revisa_todas_las_lineas():
    lineas = [_linea(quantity=1), _linea(quantity=0, product_id=2)]
    with pytest.raises(ValidationError, match='product 2'):
        ValidQuantities().validate(_contexto(lineas))


# ----------------------------------------------------------- MinimumAmount

def test_monto_igual_al_minimo_pasa():
    MinimumAmount(10.0).validate(_contexto([_linea(line_total=10.0)]))


def test_monto_menor_al_minimo_da_validation_error():
    with pytest.raises(ValidationError, match='Minimum order amount is 10.0'):
        MinimumAmount(10.0).validate(_contexto([_linea(line_total=9.99)]))


# ------------------------------------------------------------------ Cadena

def _cadena_como_en_la_app():
    cadena = CartNotEmpty()
    cadena.set_next(ProductsExist()) \
          .set_next(ValidQuantities(max_per_product=MAX_ITEMS_PER_PRODUCT)) \
          .set_next(MinimumAmount(10.0))
    return cadena


def test_set_next_devuelve_el_siguiente_para_encadenar():
    primero, segundo = CartNotEmpty(), ProductsExist()
    assert primero.set_next(segundo) is segundo


def test_cadena_completa_con_carrito_valido_pasa():
    _cadena_como_en_la_app().validate(_contexto([_linea(quantity=2, line_total=40.0)]))


@pytest.mark.parametrize('contexto, error_esperado', [
    (_contexto(), ValidationError),                                   # vacio
    (_contexto([_linea()], missing=[9]), NotFoundError),              # faltante
    (_contexto([_linea(quantity=0)]), ValidationError),               # cantidad
    (_contexto([_linea(line_total=5.0)]), ValidationError),           # minimo
])
def test_cadena_completa_detecta_cada_regla(contexto, error_esperado):
    with pytest.raises(error_esperado):
        _cadena_como_en_la_app().validate(contexto)


def test_cadena_se_corta_en_el_primer_error():
    espia = Espia()
    cadena = CartNotEmpty()
    cadena.set_next(espia)
    with pytest.raises(ValidationError):
        cadena.validate(_contexto())
    assert espia.llamado is False


def test_cadena_llega_al_ultimo_eslabon_si_todo_pasa():
    espia = Espia()
    cadena = CartNotEmpty()
    cadena.set_next(ProductsExist()).set_next(espia)
    cadena.validate(_contexto([_linea()]))
    assert espia.llamado is True


def test_cadena_reporta_faltante_antes_que_monto_minimo():
    # el producto faltante deja el subtotal en 0; el error debe ser 404, no el del minimo
    with pytest.raises(NotFoundError):
        _cadena_como_en_la_app().validate(_contexto(missing=[3]))
