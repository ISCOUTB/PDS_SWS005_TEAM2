"""
Modelos de las entidades de la app con dataclasses.

Antes los productos, categorias y favoritos se armaban como dicts sueltos
dentro de cada endpoint. Ahora cada entidad es una clase con sus campos
definidos, y se convierte a dict (asdict) cuando toca guardar en el json.
"""

from dataclasses import dataclass


@dataclass
class Product:
    id: int
    name: str
    category: str
    price: float


@dataclass
class Category:
    id: int
    name: str


@dataclass
class Favorite:
    user_id: int
    product_id: int


@dataclass
class CartItem:
    """Fila plana del carrito: un usuario, un producto y su cantidad.

    Se guarda igual que los favoritos: una entrada por usuario+producto,
    para reutilizar BaseRepository sin tocar nada del flujo comun.
    """

    user_id: int
    product_id: int
    quantity: int


@dataclass
class OrderLine:
    """Copia del producto al momento de la compra.

    Guarda nombre y precio en el pedido (no solo el id) para que el pedido
    historico no cambie si despues se modifica el producto.
    """

    product_id: int
    name: str
    category: str
    unit_price: float
    quantity: int


@dataclass
class PriceBreakdown:
    """Resultado de aplicar una politica de precios a un carrito."""

    pricing: str
    subtotal: float
    discount: float
    total: float


@dataclass
class Order:
    id: int
    user_id: int
    items: list          # lista de dicts con la forma de OrderLine
    pricing: str
    subtotal: float
    discount: float
    total: float
    status: str
    created_at: str
