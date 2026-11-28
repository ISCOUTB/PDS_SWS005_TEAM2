"""
Tests unitarios de los services con repositorios falsos.

Gracias a la inyeccion de dependencias, para probar las reglas de negocio
no hace falta ni Flask ni el json: se le pasan repos de mentira que guardan
todo en memoria y listo. Esto antes era imposible porque cada recurso
creaba su propia conexion a db.json.
"""

import pytest

from factory import EntityFactory
from services.categories import CategoryService
from services.exceptions import NotFoundError, ValidationError
from services.favorites import FavoriteService
from services.products import ProductService


class FakeRepo:
    """Repo en memoria para los tests."""

    def __init__(self, items=None):
        self.items = list(items or [])

    def get_all(self):
        return list(self.items)

    def get_by_id(self, entity_id):
        return next((i for i in self.items if i.get('id') == entity_id), None)

    def add(self, entity):
        self.items.append(entity)
        return entity


class FakeCategoryRepo(FakeRepo):
    def remove_by_name(self, name):
        antes = len(self.items)
        self.items = [c for c in self.items if c['name'] != name]
        return len(self.items) != antes


class FakeFavoriteRepo(FakeRepo):
    def remove_by_user_and_product(self, user_id, product_id):
        self.items = [f for f in self.items
                      if not (f['user_id'] == user_id and f['product_id'] == product_id)]


def _make_services(products=None, categories=None, favorites=None):
    factory = EntityFactory()
    product_repo = FakeRepo(products or [
        {'id': 1, 'name': 'T-Shirt', 'category': 'men', 'price': 20.0},
    ])
    category_repo = FakeCategoryRepo(categories or [
        {'id': 1, 'name': 'men'},
    ])
    favorite_repo = FakeFavoriteRepo(favorites or [])

    return (
        ProductService(product_repo, category_repo, factory),
        CategoryService(category_repo, factory),
        FavoriteService(favorite_repo, product_repo, factory),
    )


def test_crear_producto_con_precio_negativo_rechaza():
    product_service, _, _ = _make_services()
    with pytest.raises(ValidationError):
        product_service.create('Camisa', 'men', -5)


def test_crear_producto_con_categoria_inexistente_rechaza():
    product_service, _, _ = _make_services()
    with pytest.raises(ValidationError):
        product_service.create('Camisa', 'deportiva', 10)


def test_crear_producto_asigna_id_max_mas_uno():
    product_service, _, _ = _make_services()
    product = product_service.create('Camisa', 'men', 10)
    assert product['id'] == 2  # solo habia un producto con id 1


def test_categoria_duplicada_sin_importar_mayusculas_rechaza():
    _, category_service, _ = _make_services()
    with pytest.raises(ValidationError):
        category_service.create('MEN')


def test_borrar_categoria_inexistente_lanza_not_found():
    _, category_service, _ = _make_services()
    with pytest.raises(NotFoundError):
        category_service.delete('nada')


def test_agregar_favorito_de_producto_inexistente_rechaza():
    _, _, favorite_service = _make_services()
    with pytest.raises(NotFoundError):
        favorite_service.create(1, 9999)
