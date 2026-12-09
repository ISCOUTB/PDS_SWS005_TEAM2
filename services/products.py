"""
Reglas de negocio de productos.

El service es el que sabe que un precio no puede ser negativo y que la
categoria tiene que existir antes de crear un producto. Los endpoints no
tienen que enterarse de nada de eso: solo llaman al service (Facade).
"""

from dataclasses import asdict

from services.exceptions import NotFoundError, ValidationError
from services.validation import parse_price, parse_text


class ProductService:
    def __init__(self, product_repo, category_repo, factory):
        self.product_repo = product_repo
        self.category_repo = category_repo
        self.factory = factory

    def get_all(self):
        return self.product_repo.get_all()

    def get_by_id(self, product_id):
        product = self.product_repo.get_by_id(product_id)
        if product is None:
            raise NotFoundError('Product not found')
        return product

    def get_by_category(self, category_name):
        return self.product_repo.get_by_category(category_name)

    def create(self, name, category, price):
        name = parse_text(name, 'Name')
        category = parse_text(category, 'Category')
        price = parse_price(price)

        if not self._category_exists(category):
            raise ValidationError('Category does not exist')

        product = self.factory.create_product(
            name, category, price, self.product_repo.get_all()
        )
        return self.product_repo.add(asdict(product))

    def _category_exists(self, category_name):
        name = category_name.lower()
        return any(c['name'].lower() == name for c in self.category_repo.get_all())
