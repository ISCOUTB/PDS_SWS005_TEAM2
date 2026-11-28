from flask import Flask
from flask_restful import Api

from authentication import AuthService, StaticTokenValidator
from config import DEBUG
from endpoints.auth import AuthenticationResource
from endpoints.categories import CategoriesResource, CategoryResource
from endpoints.favorites import FavoritesResource
from endpoints.products import ProductsResource
from factory import EntityFactory
from repositories.categories import CategoryRepository
from repositories.favorites import FavoriteRepository
from repositories.products import ProductRepository
from services.categories import CategoryService
from services.favorites import FavoriteService
from services.products import ProductService
from utils.json_store import JsonStore


def create_app():
    """Arma la app inyectando las dependencias de cada recurso.

    Los recursos ya no saben como se construyen sus repos ni sus services:
    solo reciben lo que necesitan (inyeccion de dependencias). Para testear
    se puede armar una app con repos falsos y listo.
    """
    app = Flask(__name__)
    api = Api(app)

    store = JsonStore()  # singleton

    product_repo = ProductRepository(store)
    category_repo = CategoryRepository(store)
    favorite_repo = FavoriteRepository(store)
    factory = EntityFactory()

    auth_service = AuthService(StaticTokenValidator())
    product_service = ProductService(product_repo, category_repo, factory)
    category_service = CategoryService(category_repo, factory)
    favorite_service = FavoriteService(favorite_repo, product_repo, factory)

    api.add_resource(AuthenticationResource, '/auth',
                     resource_class_kwargs={'auth_service': auth_service})

    api.add_resource(ProductsResource, '/products', '/products/<int:product_id>',
                     resource_class_kwargs={'product_service': product_service})

    api.add_resource(CategoriesResource, '/categories',
                     resource_class_kwargs={'category_service': category_service})

    # la ruta con id va aparte y solo tiene GET; POST y DELETE aca devuelven 405
    api.add_resource(CategoryResource, '/categories/<int:category_id>',
                     resource_class_kwargs={'category_service': category_service})

    api.add_resource(FavoritesResource, '/favorites',
                     resource_class_kwargs={'favorite_service': favorite_service})

    return app


app = create_app()


if __name__ == '__main__':
    app.run(debug=DEBUG)
