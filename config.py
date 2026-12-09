"""
Configuracion centralizada de la app.

Antes las credenciales, el token y el nombre del archivo estaban regados
por todo el codigo (magic strings). Ahora viven aca y se pueden cambiar
con variables de entorno sin tocar el codigo.
"""

import os

# archivo json que hace de base de datos
DB_FILE = os.getenv('DB_FILE', 'db.json')

# credenciales del login (siguen siendo de mentira, es una api academica)
AUTH_USERNAME = os.getenv('AUTH_USERNAME', 'student')
AUTH_PASSWORD = os.getenv('AUTH_PASSWORD', 'desingp')

# token estatico: el mismo que entrega /auth y el que validan los endpoints
AUTH_TOKEN = os.getenv('AUTH_TOKEN', 'abcd12345')

# modo debug de flask. Apagado por defecto: el debugger de Werkzeug permite
# ejecutar codigo desde el navegador, asi que solo se prende a proposito
# (FLASK_DEBUG=1) en la maquina de desarrollo.
DEBUG = os.getenv('FLASK_DEBUG', '0') == '1'

# origenes que pueden llamar la api desde el navegador (frontend de Vite).
# Se aceptan las dos formas de abrir el dev server: localhost y 127.0.0.1.
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        'CORS_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173'
    ).split(',')
    if origin.strip()
]

# tope de unidades de un mismo producto en el carrito (se usa en el service
# y en el validador de checkout para no repetir el numero en dos lados)
MAX_ITEMS_PER_PRODUCT = 10

# monto minimo del pedido; se valida sobre el subtotal, antes del descuento
MIN_ORDER_AMOUNT = 10.0
