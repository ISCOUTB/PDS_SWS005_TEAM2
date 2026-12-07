"""
Validacion del checkout con Chain of Responsibility.

Antes de crear un pedido hay varias reglas independientes y la lista va a
crecer (stock, horarios, limites por usuario...). En vez de un metodo largo
con if anidados en OrderService, cada regla es una clase con una sola
responsabilidad. La cadena se arma en create_app y se corta en el primer
error: las reglas mas baratas van primero.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from config import MAX_ITEMS_PER_PRODUCT
from services.exceptions import NotFoundError, ValidationError


@dataclass
class CheckoutContext:
    user_id: int
    lines: list                 # lineas del carrito unidas al producto
    missing_products: list = field(default_factory=list)

    @property
    def subtotal(self):
        return round(sum(line['line_total'] for line in self.lines), 2)


class CheckoutValidator(ABC):
    def __init__(self):
        self._next = None

    def set_next(self, validator):
        self._next = validator
        return validator          # permite encadenar .set_next().set_next()

    def validate(self, context):
        self._check(context)
        if self._next:
            self._next.validate(context)

    @abstractmethod
    def _check(self, context):
        """Lanza una excepcion si la regla no se cumple."""


class CartNotEmpty(CheckoutValidator):
    def _check(self, context):
        if not context.lines and not context.missing_products:
            raise ValidationError('Cart is empty')


class ProductsExist(CheckoutValidator):
    def _check(self, context):
        if context.missing_products:
            raise NotFoundError(f'Product not found: {context.missing_products[0]}')


class ValidQuantities(CheckoutValidator):
    def __init__(self, max_per_product=MAX_ITEMS_PER_PRODUCT):
        super().__init__()
        self.max_per_product = max_per_product

    def _check(self, context):
        for line in context.lines:
            if line['quantity'] < 1 or line['quantity'] > self.max_per_product:
                raise ValidationError(
                    f'Invalid quantity for product {line["product_id"]}'
                )


class MinimumAmount(CheckoutValidator):
    def __init__(self, minimum):
        super().__init__()
        self.minimum = minimum

    def _check(self, context):
        if context.subtotal < self.minimum:
            raise ValidationError(f'Minimum order amount is {self.minimum}')
