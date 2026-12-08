"""
Validaciones de entrada compartidas por los services.

Antes cada service tenia su propio `_as_int` copiado, y una de las copias
(la de favoritos) se quedo sin la regla de bool/float (hallazgo H3). Ahora
hay una sola version.
"""

import math

from services.exceptions import ValidationError


def parse_int(value, field):
    """Convierte `value` a int o lanza ValidationError (400).

    Acepta enteros y textos numericos ("7"). Rechaza bool (True es subclase
    de int y valdria 1) y float (int() truncaria 1.9 a 1 en silencio).
    """
    if isinstance(value, (bool, float)):
        raise ValidationError(f'{field} must be an integer')
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValidationError(f'{field} must be an integer')


def parse_text(value, field):
    """Devuelve el texto sin espacios a los lados o lanza ValidationError.

    Rechaza lo que no es str (un numero, una lista...) en vez de dejar que
    reviente mas adelante con AttributeError (500).
    """
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f'{field} is required')
    return value.strip()


def parse_price(value):
    """Convierte el precio a float finito y positivo o lanza ValidationError.

    float() acepta "NaN" e "inf", que no son precios y ademas dejan db.json
    como json invalido; y float(True) vale 1.0. Los tres se rechazan.
    """
    if isinstance(value, bool):
        raise ValidationError('Price must be a number')
    try:
        price = float(value)
    except (TypeError, ValueError):
        raise ValidationError('Price must be a number')
    if not math.isfinite(price):
        raise ValidationError('Price must be a number')
    if price <= 0:
        raise ValidationError('Price must be greater than 0')
    return price
