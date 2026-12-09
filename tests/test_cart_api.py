"""
Tests de integracion del carrito por HTTP.

Pasan por toda la pila (endpoint -> CartService -> CartRepository ->
JsonStore) contra una copia temporal de db.json (fixture `client`).
Precios de db.json usados: 1 T-Shirt 20.99 (men), 5 Socks 7.99 (kids).
"""

import json

import pytest

from app import create_app
from config import MAX_ITEMS_PER_PRODUCT
from utils.json_store import JsonStore


def _agregar(client, headers, product_id, quantity=1, user_id=1):
    return client.post('/cart/items', headers=headers,
                       json={'user_id': user_id, 'product_id': product_id,
                             'quantity': quantity})


# ------------------------------------------------------------ Autenticacion

@pytest.mark.parametrize('metodo, url', [
    ('get', '/cart/1'),
    ('post', '/cart/items'),
    ('delete', '/cart/items'),
    ('get', '/cart/1/total'),
    ('get', '/pricing'),
])
def test_endpoints_del_carrito_sin_token_dan_401(client, metodo, url):
    resp = getattr(client, metodo)(url, json={})
    assert resp.status_code == 401


def test_endpoints_del_carrito_con_token_invalido_dan_401(client):
    resp = client.get('/cart/1', headers={'Authorization': 'otro'})
    assert resp.status_code == 401


# ------------------------------------------------------------------ Lectura

def test_carrito_nuevo_esta_vacio(client, auth_headers):
    resp = client.get('/cart/1', headers=auth_headers)
    assert resp.status_code == 200
    assert resp.get_json() == {'user_id': 1, 'items': [], 'item_count': 0,
                               'subtotal': 0}


def test_pricing_lista_los_codigos_registrados(client, auth_headers):
    resp = client.get('/pricing', headers=auth_headers)
    codigos = [p['code'] for p in resp.get_json()]
    assert codigos == ['REGULAR', 'PERCENT10', 'VOLUME3X2', 'KIDS20']


# ------------------------------------------------------------------ Agregar

def test_agregar_producto_devuelve_201_y_el_carrito(client, auth_headers):
    resp = _agregar(client, auth_headers, product_id=1, quantity=2)
    assert resp.status_code == 201
    carrito = resp.get_json()['cart']
    assert carrito['items'] == [{
        'product_id': 1, 'name': 'T-Shirt', 'category': 'men',
        'unit_price': 20.99, 'quantity': 2, 'line_total': 41.98,
        'available': True,
    }]
    assert carrito['item_count'] == 2
    assert carrito['subtotal'] == 41.98


def test_agregar_sin_cantidad_usa_uno(client, auth_headers):
    resp = client.post('/cart/items', headers=auth_headers,
                       json={'user_id': 1, 'product_id': 1})
    assert resp.get_json()['cart']['items'][0]['quantity'] == 1


def test_agregar_el_mismo_producto_suma_la_cantidad(client, auth_headers):
    _agregar(client, auth_headers, product_id=1, quantity=2)
    _agregar(client, auth_headers, product_id=1, quantity=3)
    carrito = client.get('/cart/1', headers=auth_headers).get_json()
    assert len(carrito['items']) == 1
    assert carrito['items'][0]['quantity'] == 5


def test_agregar_acepta_ids_numericos_en_texto(client, auth_headers):
    resp = client.post('/cart/items', headers=auth_headers,
                       json={'user_id': '1', 'product_id': '5', 'quantity': '2'})
    assert resp.status_code == 201
    assert client.get('/cart/1', headers=auth_headers).get_json()['item_count'] == 2


@pytest.mark.parametrize('cantidad', [0, -1, MAX_ITEMS_PER_PRODUCT + 1])
def test_agregar_cantidad_fuera_de_rango_da_400(client, auth_headers, cantidad):
    resp = _agregar(client, auth_headers, product_id=1, quantity=cantidad)
    assert resp.status_code == 400


@pytest.mark.parametrize('campo, valor', [
    ('quantity', 2.5),
    ('quantity', True),
    ('quantity', 'dos'),
    ('product_id', None),
    ('user_id', None),
])
def test_agregar_con_valores_no_enteros_da_400(client, auth_headers, campo, valor):
    cuerpo = {'user_id': 1, 'product_id': 1, 'quantity': 1, campo: valor}
    resp = client.post('/cart/items', headers=auth_headers, json=cuerpo)
    assert resp.status_code == 400
    assert 'must be an integer' in resp.get_json()['message']


def test_agregar_sin_body_da_400(client, auth_headers):
    resp = client.post('/cart/items', headers=auth_headers)
    assert resp.status_code == 400


def test_agregar_producto_inexistente_da_404(client, auth_headers):
    resp = _agregar(client, auth_headers, product_id=9999)
    assert resp.status_code == 404


def test_acumular_por_encima_del_maximo_da_400_y_no_cambia_el_carrito(client, auth_headers):
    _agregar(client, auth_headers, product_id=1, quantity=MAX_ITEMS_PER_PRODUCT - 1)
    resp = _agregar(client, auth_headers, product_id=1, quantity=2)
    assert resp.status_code == 400
    carrito = client.get('/cart/1', headers=auth_headers).get_json()
    assert carrito['items'][0]['quantity'] == MAX_ITEMS_PER_PRODUCT - 1


def test_los_carritos_de_cada_usuario_son_independientes(client, auth_headers):
    _agregar(client, auth_headers, product_id=1, user_id=1)
    _agregar(client, auth_headers, product_id=5, user_id=2)
    carrito_1 = client.get('/cart/1', headers=auth_headers).get_json()
    carrito_2 = client.get('/cart/2', headers=auth_headers).get_json()
    assert [i['product_id'] for i in carrito_1['items']] == [1]
    assert [i['product_id'] for i in carrito_2['items']] == [5]


# ------------------------------------------------------------------- Quitar

def test_quitar_producto_del_carrito(client, auth_headers):
    _agregar(client, auth_headers, product_id=1)
    _agregar(client, auth_headers, product_id=5)
    resp = client.delete('/cart/items', headers=auth_headers,
                         json={'user_id': 1, 'product_id': 1})
    assert resp.status_code == 200
    assert [i['product_id'] for i in resp.get_json()['cart']['items']] == [5]


def test_quitar_producto_que_no_esta_en_el_carrito_da_404(client, auth_headers):
    resp = client.delete('/cart/items', headers=auth_headers,
                         json={'user_id': 1, 'product_id': 1})
    assert resp.status_code == 404


def test_quitar_solo_afecta_al_usuario_indicado(client, auth_headers):
    _agregar(client, auth_headers, product_id=1, user_id=1)
    _agregar(client, auth_headers, product_id=1, user_id=2)
    client.delete('/cart/items', headers=auth_headers,
                  json={'user_id': 1, 'product_id': 1})
    assert client.get('/cart/2', headers=auth_headers).get_json()['item_count'] == 1


# -------------------------------------------------------------------- Total

@pytest.mark.parametrize('codigo, subtotal, descuento, total', [
    ('REGULAR', 78.95, 0.0, 78.95),
    ('PERCENT10', 78.95, 7.9, 71.05),     # 7.895 -> 7.90 (H2: con float daba 7.89)
    ('VOLUME3X2', 78.95, 20.99, 57.96),   # 3 T-Shirt -> 1 gratis
    ('KIDS20', 78.95, 3.2, 75.75),        # 20% de 15.98 (Socks)
])
def test_total_aplica_cada_politica(client, auth_headers, codigo, subtotal, descuento, total):
    _agregar(client, auth_headers, product_id=1, quantity=3)   # 62.97
    _agregar(client, auth_headers, product_id=5, quantity=2)   # 15.98
    resp = client.get(f'/cart/1/total?pricing={codigo}', headers=auth_headers)
    assert resp.status_code == 200
    assert resp.get_json() == {'pricing': codigo, 'subtotal': subtotal,
                               'discount': descuento, 'total': total}


def test_total_sin_parametro_usa_regular(client, auth_headers):
    _agregar(client, auth_headers, product_id=1)
    assert client.get('/cart/1/total', headers=auth_headers).get_json()['pricing'] == 'REGULAR'


def test_total_acepta_el_codigo_en_minusculas(client, auth_headers):
    _agregar(client, auth_headers, product_id=1)
    resp = client.get('/cart/1/total?pricing=percent10', headers=auth_headers)
    assert resp.get_json()['pricing'] == 'PERCENT10'


def test_total_con_codigo_desconocido_da_400(client, auth_headers):
    resp = client.get('/cart/1/total?pricing=GRATIS', headers=auth_headers)
    assert resp.status_code == 400


# -------------------------------------------------------------- Persistencia

def test_el_carrito_queda_guardado_en_el_json(client, auth_headers):
    _agregar(client, auth_headers, product_id=1, quantity=2)
    with open('db.json', encoding='utf-8') as f:   # el client hizo chdir al tmp
        datos = json.load(f)
    assert datos['carts'] == [{'user_id': 1, 'product_id': 1, 'quantity': 2}]


# ------------------------------------------ Producto que ya no existe en BD

@pytest.fixture
def client_con_producto_borrado(tmp_path, monkeypatch):
    """Carrito del usuario 1 con T-Shirt x1 y un producto 999 que no existe
    (como si se hubiera borrado del catalogo despues de agregarlo)."""
    with open('db.json', encoding='utf-8') as f:
        datos = json.load(f)
    datos['carts'] = [
        {'user_id': 1, 'product_id': 1, 'quantity': 1},
        {'user_id': 1, 'product_id': 999, 'quantity': 2},
    ]
    with open(tmp_path / 'db.json', 'w', encoding='utf-8') as f:
        json.dump(datos, f)
    monkeypatch.chdir(tmp_path)
    JsonStore._instance = None
    with create_app().test_client() as c:
        yield c


def test_producto_borrado_se_muestra_como_no_disponible(client_con_producto_borrado, auth_headers):
    carrito = client_con_producto_borrado.get('/cart/1', headers=auth_headers).get_json()
    no_disponible = [i for i in carrito['items'] if not i['available']]
    assert no_disponible == [{
        'product_id': 999, 'name': None, 'category': None, 'unit_price': None,
        'quantity': 2, 'line_total': None, 'available': False,
    }]
    assert carrito['subtotal'] == 20.99    # no suma la linea no disponible
    assert carrito['item_count'] == 3      # pero si cuenta sus unidades


def test_producto_borrado_no_entra_en_el_total(client_con_producto_borrado, auth_headers):
    resp = client_con_producto_borrado.get('/cart/1/total', headers=auth_headers)
    assert resp.get_json()['total'] == 20.99


def test_producto_borrado_se_puede_quitar_del_carrito(client_con_producto_borrado, auth_headers):
    resp = client_con_producto_borrado.delete('/cart/items', headers=auth_headers,
                                              json={'user_id': 1, 'product_id': 999})
    assert resp.status_code == 200
    assert all(i['available'] for i in resp.get_json()['cart']['items'])
