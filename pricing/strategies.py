"""
Politicas de precio con el patron Strategy.

Cada promocion es una clase con su propia regla de descuento. Agregar una
promocion nueva es crear otra clase y registrarla en create_app, sin tocar
CartService ni OrderService. El calculo es el mismo para el total del
carrito y para el checkout, asi que la misma estrategia sirve en ambos.
"""

from abc import ABC, abstractmethod

from models import PriceBreakdown


class PricingStrategy(ABC):
    code = ''
    description = ''

    @staticmethod
    def _subtotal(lines):
        return round(sum(l['unit_price'] * l['quantity'] for l in lines), 2)

    @abstractmethod
    def calculate(self, lines):
        """Devuelve un PriceBreakdown a partir de las lineas del carrito."""


class RegularPricing(PricingStrategy):
    code = 'REGULAR'
    description = 'Precio normal'

    def calculate(self, lines):
        subtotal = self._subtotal(lines)
        return PriceBreakdown(
            pricing=self.code, subtotal=subtotal, discount=0.0, total=subtotal
        )


class PercentageDiscount(PricingStrategy):
    def __init__(self, code, percent):
        self.code = code
        self.percent = percent
        self.description = f'{percent}% de descuento en todo el carrito'

    def calculate(self, lines):
        subtotal = self._subtotal(lines)
        discount = round(subtotal * self.percent / 100, 2)
        return PriceBreakdown(
            pricing=self.code,
            subtotal=subtotal,
            discount=discount,
            total=round(subtotal - discount, 2),
        )


class VolumeDiscount(PricingStrategy):
    def __init__(self, code, buy, pay):
        self.code = code
        self.buy = buy
        self.pay = pay
        self.description = f'Lleva {buy} y paga {pay} del mismo producto'

    def calculate(self, lines):
        subtotal = self._subtotal(lines)
        discount = 0.0
        for line in lines:
            # por cada grupo completo de `buy` unidades, `buy - pay` van gratis
            free_units = (line['quantity'] // self.buy) * (self.buy - self.pay)
            discount += free_units * line['unit_price']
        discount = round(discount, 2)
        return PriceBreakdown(
            pricing=self.code,
            subtotal=subtotal,
            discount=discount,
            total=round(subtotal - discount, 2),
        )


class CategoryDiscount(PricingStrategy):
    def __init__(self, code, category, percent):
        self.code = code
        self.category = category
        self.percent = percent
        self.description = f'{percent}% de descuento en la categoria {category}'

    def calculate(self, lines):
        subtotal = self._subtotal(lines)
        matching = [
            l for l in lines
            if l.get('category', '').lower() == self.category.lower()
        ]
        matched_subtotal = sum(l['unit_price'] * l['quantity'] for l in matching)
        discount = round(matched_subtotal * self.percent / 100, 2)
        return PriceBreakdown(
            pricing=self.code,
            subtotal=subtotal,
            discount=discount,
            total=round(subtotal - discount, 2),
        )
