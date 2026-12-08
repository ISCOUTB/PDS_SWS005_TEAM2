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

# modo debug de flask
DEBUG = os.getenv('FLASK_DEBUG', '1') == '1'

# tope de unidades de un mismo producto en el carrito (se usa en el service
# y en el validador de checkout para no repetir el numero en dos lados)
MAX_ITEMS_PER_PRODUCT = 10
