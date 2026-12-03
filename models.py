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
