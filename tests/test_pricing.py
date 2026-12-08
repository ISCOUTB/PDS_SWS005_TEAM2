"""
Tests unitarios de las politicas de precio (Strategy) y del registro.

Las estrategias solo reciben lineas del carrito (dicts), asi que se prueban
sin Flask ni json: se arma la lista de lineas a mano y se revisa el
PriceBreakdown que devuelven.
"""

import pytest

from models import PriceBreakdown
from pricing.registry import PricingRegistry
from pricing.strategies import (CategoryDiscount, PercentageDiscount,
                                RegularPricing, VolumeDiscount)
from services.exceptions import ValidationError


def _linea(unit_price, quantity, category='men', product_id=1):
    return {'product_id': product_id, 'unit_price': unit_price,
            'quantity': quantity, 'category': category}


# ---------------------------------------------------------------- Regular

def test_regular_no_aplica_descuento():
    lineas = [_linea(20.0, 2), _linea(5.5, 3, product_id=2)]
    resultado = RegularPricing().calculate(lineas)
    assert resultado == PriceBreakdown(pricing='REGULAR', subtotal=56.5,
                                       discount=0.0, total=56.5)


def test_regular_con_carrito_vacio_da_cero():
    resultado = RegularPricing().calculate([])
    assert resultado.subtotal == 0
    assert resultado.total == 0


def test_subtotal_redondea_a_dos_decimales():
    # 0.1 * 3 en float da 0.30000000000000004
    resultado = RegularPricing().calculate([_linea(0.1, 3)])
    assert resultado.subtotal == 0.3


# ------------------------------------------------------------- Porcentaje

def test_porcentaje_descuenta_sobre_todo_el_carrito():
    lineas = [_linea(50.0, 1), _linea(25.0, 2, category='kids', product_id=2)]
    resultado = PercentageDiscount('PERCENT10', 10).calculate(lineas)
    assert resultado == PriceBreakdown(pricing='PERCENT10', subtotal=100.0,
                                       discount=10.0, total=90.0)


def test_porcentaje_redondea_descuento_y_total():
    resultado = PercentageDiscount('PERCENT10', 10).calculate([_linea(33.33, 1)])
    assert resultado.discount == 3.33
    assert resultado.total == 30.0


def test_porcentaje_genera_su_descripcion():
    assert PercentageDiscount('P15', 15).description == '15% de descuento en todo el carrito'


# ---------------------------------------------------------------- Volumen

@pytest.mark.parametrize('cantidad, unidades_gratis', [
    (1, 0),
    (2, 0),
    (3, 1),   # un grupo completo de 3
    (5, 1),   # el grupo incompleto no cuenta
    (6, 2),
    (7, 2),
])
def test_volumen_3x2_regala_una_unidad_por_grupo_completo(cantidad, unidades_gratis):
    resultado = VolumeDiscount('VOLUME3X2', buy=3, pay=2).calculate(
        [_linea(10.0, cantidad)]
    )
    assert resultado.discount == unidades_gratis * 10.0
    assert resultado.total == round(cantidad * 10.0 - unidades_gratis * 10.0, 2)


def test_volumen_no_suma_unidades_de_productos_distintos():
    # 2 de un producto + 1 de otro no forman un grupo de 3
    lineas = [_linea(10.0, 2, product_id=1), _linea(10.0, 1, product_id=2)]
    resultado = VolumeDiscount('VOLUME3X2', buy=3, pay=2).calculate(lineas)
    assert resultado.discount == 0.0


def test_volumen_regala_la_unidad_al_precio_de_cada_linea():
    lineas = [_linea(10.0, 3, product_id=1), _linea(4.0, 3, product_id=2)]
    resultado = VolumeDiscount('VOLUME3X2', buy=3, pay=2).calculate(lineas)
    assert resultado.discount == 14.0
    assert resultado.total == 28.0


# -------------------------------------------------------------- Categoria

def test_categoria_solo_descuenta_las_lineas_de_esa_categoria():
    lineas = [_linea(50.0, 1, category='kids'),
              _linea(100.0, 1, category='men', product_id=2)]
    resultado = CategoryDiscount('KIDS20', 'kids', 20).calculate(lineas)
    assert resultado == PriceBreakdown(pricing='KIDS20', subtotal=150.0,
                                       discount=10.0, total=140.0)


def test_categoria_compara_sin_importar_mayusculas():
    resultado = CategoryDiscount('KIDS20', 'kids', 20).calculate(
        [_linea(50.0, 1, category='KIDS')]
    )
    assert resultado.discount == 10.0


def test_categoria_sin_lineas_de_la_categoria_no_descuenta():
    resultado = CategoryDiscount('KIDS20', 'kids', 20).calculate([_linea(50.0, 2)])
    assert resultado.discount == 0.0
    assert resultado.total == 100.0


def test_categoria_tolera_linea_sin_categoria():
    linea = {'product_id': 1, 'unit_price': 10.0, 'quantity': 1}
    resultado = CategoryDiscount('KIDS20', 'kids', 20).calculate([linea])
    assert resultado.discount == 0.0


def test_categoria_tolera_linea_con_categoria_nula():
    """Hallazgo H1: antes reventaba con AttributeError ('NoneType' has no
    attribute 'lower') porque get('category', '') no cubre la clave con None."""
    resultado = CategoryDiscount('KIDS20', 'kids', 20).calculate(
        [_linea(10.0, 1, category=None), _linea(50.0, 1, category='kids', product_id=2)]
    )
    assert resultado.discount == 10.0
    assert resultado.total == 50.0


# ------------------------------------------------------ Redondeo comercial

@pytest.mark.parametrize('estrategia, lineas, descuento, total', [
    # 10% de 78.95 = 7.895 -> 7.90 (con float daba 7.89)
    (PercentageDiscount('P10', 10), [_linea(78.95, 1)], 7.9, 71.05),
    # 10% de 26.75 = 2.675 -> 2.68 (con float daba 2.67)
    (PercentageDiscount('P10', 10), [_linea(26.75, 1)], 2.68, 24.07),
    # 10% de 10.05 en la categoria = 1.005 -> 1.01 (con float daba 1.0)
    (CategoryDiscount('K10', 'kids', 10), [_linea(10.05, 1, category='kids')], 1.01, 9.04),
    # porcentaje con decimales: 12.5% de 0.20 = 0.025 -> 0.03
    (PercentageDiscount('P125', 12.5), [_linea(0.1, 2)], 0.03, 0.17),
])
def test_los_descuentos_redondean_la_mitad_hacia_arriba(estrategia, lineas, descuento, total):
    """Hallazgo H2: con float, round() bajaba los medios centavos."""
    resultado = estrategia.calculate(lineas)
    assert resultado.discount == descuento
    assert resultado.total == total


def test_total_es_exactamente_subtotal_menos_descuento():
    # 20.99 * 3 + 7.99 * 2 con 10%: sin residuos de float en ningun campo
    lineas = [_linea(20.99, 3), _linea(7.99, 2, product_id=2)]
    resultado = PercentageDiscount('P10', 10).calculate(lineas)
    assert (resultado.subtotal, resultado.discount, resultado.total) == (78.95, 7.9, 71.05)
    assert repr(resultado.total) == '71.05'


def test_el_desglose_se_entrega_en_float_para_el_json():
    resultado = PercentageDiscount('P10', 10).calculate([_linea(20.99, 1)])
    assert all(type(v) is float for v in
               (resultado.subtotal, resultado.discount, resultado.total))


# --------------------------------------------------------------- Registro

@pytest.fixture
def registro():
    r = PricingRegistry()
    r.register(RegularPricing())
    r.register(PercentageDiscount('PERCENT10', 10))
    return r


def test_registro_busca_por_codigo_sin_importar_mayusculas(registro):
    assert registro.get('percent10').code == 'PERCENT10'


@pytest.mark.parametrize('codigo', [None, ''])
def test_registro_sin_codigo_usa_regular(registro, codigo):
    assert isinstance(registro.get(codigo), RegularPricing)


def test_registro_codigo_desconocido_da_validation_error(registro):
    with pytest.raises(ValidationError) as error:
        registro.get('nope')
    assert error.value.code == 400
    assert 'NOPE' in error.value.message


def test_registro_sin_regular_registrada_falla_si_no_se_envia_codigo():
    with pytest.raises(ValidationError):
        PricingRegistry().get(None)


def test_registro_lista_codigos_y_descripciones(registro):
    assert registro.codes() == [
        {'code': 'REGULAR', 'description': 'Precio normal'},
        {'code': 'PERCENT10', 'description': '10% de descuento en todo el carrito'},
    ]


def test_registro_mismo_codigo_reemplaza_la_estrategia(registro):
    registro.register(PercentageDiscount('percent10', 50))
    assert registro.get('PERCENT10').percent == 50
    assert len(registro.codes()) == 2
