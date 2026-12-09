from flask import Flask, got_request_exception, request
from flask_cors import CORS
from flask_restful import Api

from authentication import AUTH_SERVICE_KEY, AuthService, StaticTokenValidator
from checkout.validators import (CartNotEmpty, MinimumAmount, ProductsExist,
                                 ValidQuantities)
from config import CORS_ORIGINS, DEBUG, MAX_ITEMS_PER_PRODUCT, MIN_ORDER_AMOUNT
from endpoints.auth import AuthenticationResource
from endpoints.cart import (CartItemsResource, CartResource, CartTotalResource,
                            PricingResource)
from endpoints.categories import CategoriesResource, CategoryResource
from endpoints.favorites import FavoritesResource
from endpoints.orders import OrderResource, OrdersResource
from endpoints.products import ProductsResource
from events.order_events import (FavoritesCleaner, NotificationMock, OrderEventBus,
                                 OrderLogger)
from factory import EntityFactory
from pricing.registry import PricingRegistry
from pricing.strategies import (CategoryDiscount, PercentageDiscount,
                                RegularPricing, VolumeDiscount)
from repositories.cart import CartRepository
from repositories.categories import CategoryRepository
from repositories.favorites import FavoriteRepository
from repositories.orders import OrderRepository
from repositories.products import ProductRepository
from services.cart import CartService
from services.categories import CategoryService
from services.exceptions import ApiError
from services.favorites import FavoriteService
from services.orders import OrderService
from services.products import ProductService
from utils.json_store import JsonStore

WRITE_METHODS = {'POST', 'PUT', 'PATCH', 'DELETE'}


def create_app():
    """Arma la app inyectando las dependencias de cada recurso.

    Los recursos ya no saben como se construyen sus repos ni sus services:
    solo reciben lo que necesitan (inyeccion de dependencias). Para testear
    se puede armar una app con repos falsos y listo.

    El modulo de carrito y pedidos se cablea aca tambien: es el unico lugar
    donde se decide que estrategias de precio, que reglas de checkout y que
    observadores existen. Asi agregar una promocion, una regla o una
    reaccion nueva no toca ningun service.
    """
    app = Flask(__name__)
    api = Api(app)

    # el frontend de Vite corre en otro puerto y llama la API desde el
    # navegador, asi que hay que permitir su origen y el header Authorization
    CORS(app, origins=CORS_ORIGINS,
         allow_headers=['Content-Type', 'Authorization'])

    store = JsonStore()  # singleton
    _serialize_writes(app, store)

    product_repo = ProductRepository(store)
    category_repo = CategoryRepository(store)
    favorite_repo = FavoriteRepository(store)
    factory = EntityFactory()

    # una sola instancia para /auth y para @require_auth
    auth_service = AuthService(StaticTokenValidator())
    app.extensions[AUTH_SERVICE_KEY] = auth_service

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

    # --- modulo de carrito y pedidos ---
    cart_repo = CartRepository(store)
    order_repo = OrderRepository(store)

    pricing = PricingRegistry()
    pricing.register(RegularPricing())
    pricing.register(PercentageDiscount('PERCENT10', 10))
    pricing.register(VolumeDiscount('VOLUME3X2', buy=3, pay=2))
    pricing.register(CategoryDiscount('KIDS20', category='kids', percent=20))

    checkout_chain = CartNotEmpty()
    checkout_chain.set_next(ProductsExist()) \
                  .set_next(ValidQuantities(max_per_product=MAX_ITEMS_PER_PRODUCT)) \
                  .set_next(MinimumAmount(MIN_ORDER_AMOUNT))

    event_bus = OrderEventBus()
    event_bus.subscribe('order_created', OrderLogger(app.logger))
    event_bus.subscribe('order_created', FavoritesCleaner(favorite_repo))
    event_bus.subscribe('order_created', NotificationMock(app.logger))
    event_bus.subscribe('order_status_changed', OrderLogger(app.logger))

    cart_service = CartService(cart_repo, product_repo, factory, pricing)
    order_service = OrderService(order_repo, cart_service, checkout_chain,
                                 pricing, event_bus, factory)

    api.add_resource(CartResource, '/cart/<int:user_id>',
                     resource_class_kwargs={'cart_service': cart_service})
    api.add_resource(CartItemsResource, '/cart/items',
                     resource_class_kwargs={'cart_service': cart_service})
    api.add_resource(CartTotalResource, '/cart/<int:user_id>/total',
                     resource_class_kwargs={'cart_service': cart_service})
    api.add_resource(PricingResource, '/pricing',
                     resource_class_kwargs={'pricing': pricing})
    api.add_resource(OrdersResource, '/orders',
                     resource_class_kwargs={'order_service': order_service})
    api.add_resource(OrderResource, '/orders/<int:order_id>',
                     resource_class_kwargs={'order_service': order_service})

    # los errores de negocio son HTTPException, asi que flask-restful ya los
    # convierte en json con su codigo. Aca solo los dejamos registrados en el
    # log para no perderlos.
    def _log_business_error(sender, exception, **extra):
        if isinstance(exception, ApiError):
            app.logger.warning('error de negocio: %s (%s)', exception.message, exception.code)

    got_request_exception.connect(_log_business_error, sender=app)

    return app


def _serialize_writes(app, store):
    """Atiende de a una las peticiones que modifican datos.

    Los services hacen "leer -> decidir -> guardar" (calcular el siguiente
    id, sumar cantidades, evitar duplicados). Con `app.run` cada peticion va
    en su propio hilo, y sin este candado dos peticiones simultaneas leian
    la misma lista y la ultima en guardar borraba lo de la otra. Para una
    base de datos en un archivo json, un unico escritor a la vez es lo mas
    simple y seguro. Las lecturas (GET) no esperan.
    """

    @app.before_request
    def _acquire_write_lock():
        if request.method in WRITE_METHODS:
            store.write_lock.acquire()
            request.environ['app.write_lock'] = True

    @app.teardown_request
    def _release_write_lock(exc):
        if request.environ.pop('app.write_lock', False):
            store.write_lock.release()


if __name__ == '__main__':
    # la app se arma aca y no al importar el modulo: importar app.py (como
    # hacen los tests o `flask --app app run`) no debe leer db.json
    create_app().run(debug=DEBUG)
