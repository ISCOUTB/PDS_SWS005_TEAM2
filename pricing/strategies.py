"""
Politicas de precio con el patron Strategy.

Cada promocion es una clase con su propia regla de descuento. Agregar una
promocion nueva es crear otra clase y registrarla en create_app, sin tocar
CartService ni OrderService. El calculo es el mismo para el total del
carrito y para el checkout, asi que la misma estrategia sirve en ambos.

Los montos se calculan con Decimal y redondeo comercial (ROUND_HALF_UP).
Con float, un descuento como 7.895 queda guardado como 7.89499999... y
round() lo baja a 7.89 en vez de 7.90. Hacia afuera se siguen entregando
float para que el json y el resto de la app no cambien.
"""

from abc import ABC, abstractmethod
from decimal import ROUND_HALF_UP, Decimal

from models import PriceBreakdown

CENT = Decimal('0.01')


def to_money(value):
    """Convierte a Decimal pasando por str, para no arrastrar el error del float."""
    return Decimal(str(value))


def round_money(amount):
    """Redondeo comercial a centavos: la mitad siempre sube."""
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


class PricingStrategy(ABC):
    code = ''
    description = ''

    @staticmethod
    def _line_amount(line):
        return to_money(line['unit_price']) * line['quantity']

    @classmethod
    def _subtotal(cls, lines):
        return round_money(sum((cls._line_amount(l) for l in lines), Decimal('0')))

    def _breakdown(self, subtotal, discount):
        discount = round_money(discount)
        return PriceBreakdown(
            pricing=self.code,
            subtotal=float(subtotal),
            discount=float(discount),
            total=float(subtotal - discount),
        )

    @abstractmethod
    def calculate(self, lines):
        """Devuelve un PriceBreakdown a partir de las lineas del carrito."""


class RegularPricing(PricingStrategy):
    code = 'REGULAR'
    description = 'Precio normal'

    def calculate(self, lines):
        return self._breakdown(self._subtotal(lines), Decimal('0'))


class PercentageDiscount(PricingStrategy):
    def __init__(self, code, percent):
        self.code = code
        self.percent = percent
        self.description = f'{percent}% de descuento en todo el carrito'

    def calculate(self, lines):
        subtotal = self._subtotal(lines)
        discount = subtotal * to_money(self.percent) / 100
        return self._breakdown(subtotal, discount)


class VolumeDiscount(PricingStrategy):
    def __init__(self, code, buy, pay):
        self.code = code
        self.buy = buy
        self.pay = pay
        self.description = f'Lleva {buy} y paga {pay} del mismo producto'

    def calculate(self, lines):
        subtotal = self._subtotal(lines)
        discount = Decimal('0')
        for line in lines:
            # por cada grupo completo de `buy` unidades, `buy - pay` van gratis
            free_units = (line['quantity'] // self.buy) * (self.buy - self.pay)
            discount += free_units * to_money(line['unit_price'])
        return self._breakdown(subtotal, discount)


class CategoryDiscount(PricingStrategy):
    def __init__(self, code, category, percent):
        self.code = code
        self.category = category
        self.percent = percent
        self.description = f'{percent}% de descuento en la categoria {category}'

    def calculate(self, lines):
        subtotal = self._subtotal(lines)
        # `or ''` cubre tanto la clave ausente como la clave con valor None
        matching = [
            l for l in lines
            if (l.get('category') or '').lower() == self.category.lower()
        ]
        matched_subtotal = sum((self._line_amount(l) for l in matching), Decimal('0'))
        discount = matched_subtotal * to_money(self.percent) / 100
        return self._breakdown(subtotal, discount)
