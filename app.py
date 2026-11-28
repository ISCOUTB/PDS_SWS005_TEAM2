from flask import Flask
from flask_restful import Api

from config import DEBUG
from endpoints.auth import AuthenticationResource
from endpoints.categories import CategoriesResource
from endpoints.favorites import FavoritesResource
from endpoints.products import ProductsResource

app = Flask(__name__)
api = Api(app)

api.add_resource(AuthenticationResource, '/auth')

api.add_resource(ProductsResource, '/products', '/products/<int:product_id>')

api.add_resource(CategoriesResource, '/categories', '/categories/<int:category_id>')

api.add_resource(FavoritesResource, '/favorites')

if __name__ == '__main__':
    app.run(debug=DEBUG)
