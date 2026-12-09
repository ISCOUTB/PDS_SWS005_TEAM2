"""
Tests de integracion del flujo de compra por HTTP:
login -> carrito -> checkout -> pedido -> cambios de estado.

Pasan por toda la pila (endpoints, services, cadena de validacion,
strategy de precio, bus de eventos, repositorios y JsonStore) contra una
copia temporal de db.json (fixture `client`).
Precios de db.json usados: 1 T-Shirt 20.99 (men), 5 Socks 7.99 (kids).
"""

import json

import pytest

from app import create_app
from tests.conftest import login
from utils.json_store import JsonStore


def _agregar(client, headers, product_id, quantity=1, user_id=1):
    resp = client.post('/cart/items', headers=headers,
                       json={'user_id': user_id, 'product_id': product_id,
                             'quantity': quantity})
    assert resp.status_code == 201
    return resp


def _checkout(client, headers, user_id=1, pricing=None):
    cuerpo = {'user_id': user_id}
    if pricing is not None:
        cuerpo['pricing'] = pricing
    return client.post('/orders', headers=headers, json=cuerpo)


def _pedido_creado(client, headers, user_id=1):
    _agregar(client, headers, product_id=1, user_id=user_id)
    resp = _checkout(client, headers, user_id=user_id)
    assert resp.status_code == 201
    return resp.get_json()['order']


def _accion(client, headers, order_id, accion):
    return client.patch(f'/orders/{order_id}', headers=headers, json={'action': accion})


# ------------------------------------------------------------ Autenticacion

@pytest.mark.parametrize('metodo, url', [
    ('get', '/orders?user_id=1'),
    ('post', '/orders'),
    ('get', '/orders/1'),
    ('patch', '/orders/1'),
])
def test_endpoints_de_pedidos_sin_token_dan_401(client, metodo, url):
    resp = getattr(client, metodo)(url, json={})
    assert resp.status_code == 401


# ------------------------------------------------------------ Flujo completo

def test_flujo_completo_de_compra_con_el_token_del_login(client):
    headers = {'Authorization': login(client)}

    _agregar(client, headers, product_id=1, quantity=3)
    _agregar(client, headers, product_id=5, quantity=2)

    resp = _checkout(client, headers, pricing='VOLUME3X2')
    assert resp.status_code == 201
    pedido = resp.get_json()['order']
    assert pedido['status'] == 'pending'
    assert pedido['pricing'] == 'VOLUME3X2'
    assert (pedido['subtotal'], pedido['discount'], pedido['total']) == (78.95, 20.99, 57.96)

    # el carrito queda vacio despues del checkout
    assert client.get('/cart/1', headers=headers).get_json()['items'] == []

    for accion, estado in [('pay', 'paid'), ('ship', 'shipped'), ('deliver', 'delivered')]:
        resp = _accion(client, headers, pedido['id'], accion)
        assert resp.status_code == 200
        assert resp.get_json()['order']['status'] == estado

    guardado = client.get(f'/orders/{pedido["id"]}', headers=headers).get_json()
    assert guardado['status'] == 'delivered'


# ----------------------------------------------------------------- Checkout

def test_checkout_guarda_una_copia_de_cada_linea(client, auth_headers):
    _agregar(client, auth_headers, product_id=1, quantity=2)
    pedido = _checkout(client, auth_headers).get_json()['order']
    assert pedido['items'] == [{'product_id': 1, 'name': 'T-Shirt',
                                'category': 'men', 'unit_price': 20.99,
                                'quantity': 2}]
    assert pedido['user_id'] == 1
    assert pedido['created_at']


def test_checkout_sin_pricing_usa_regular(client, auth_headers):
    pedido = _pedido_creado(client, auth_headers)
    assert pedido['pricing'] == 'REGULAR'
    assert pedido['discount'] == 0.0


def test_checkout_aplica_descuento_por_categoria(client, auth_headers):
    _agregar(client, auth_headers, product_id=5, quantity=2)   # Socks kids 15.98
    pedido = _checkout(client, auth_headers, pricing='kids20').get_json()['order']
    assert pedido['pricing'] == 'KIDS20'
    assert (pedido['discount'], pedido['total']) == (3.2, 12.78)


def test_checkout_guarda_el_descuento_con_redondeo_comercial(client, auth_headers):
    """Hallazgo H2 en el flujo real: 10% de 78.95 = 7.895 -> 7.90.
    Antes el pedido quedaba guardado con 7.89 de descuento y 71.06 de total."""
    _agregar(client, auth_headers, product_id=1, quantity=3)   # 62.97
    _agregar(client, auth_headers, product_id=5, quantity=2)   # 15.98
    pedido = _checkout(client, auth_headers, pricing='PERCENT10').get_json()['order']
    assert (pedido['subtotal'], pedido['discount'], pedido['total']) == (78.95, 7.9, 71.05)


def test_checkout_con_carrito_vacio_da_400(client, auth_headers):
    resp = _checkout(client, auth_headers)
    assert resp.status_code == 400
    assert resp.get_json()['message'] == 'Cart is empty'


def test_checkout_por_debajo_del_monto_minimo_da_400_y_conserva_el_carrito(client, auth_headers):
    _agregar(client, auth_headers, product_id=5)   # 7.99 < 10.0
    resp = _checkout(client, auth_headers)
    assert resp.status_code == 400
    assert 'Minimum order amount' in resp.get_json()['message']
    assert client.get('/cart/1', headers=auth_headers).get_json()['item_count'] == 1


def test_el_minimo_se_valida_antes_del_descuento(client, auth_headers):
    # 2 Socks = 15.98 pasa el minimo; con KIDS20 queda en 12.78 y se acepta
    _agregar(client, auth_headers, product_id=5, quantity=2)
    assert _checkout(client, auth_headers, pricing='KIDS20').status_code == 201


def test_checkout_con_pricing_desconocido_da_400_y_no_crea_pedido(client, auth_headers):
    _agregar(client, auth_headers, product_id=1)
    resp = _checkout(client, auth_headers, pricing='GRATIS')
    assert resp.status_code == 400
    assert client.get('/orders?user_id=1', headers=auth_headers).get_json() == []
    assert client.get('/cart/1', headers=auth_headers).get_json()['item_count'] == 1


@pytest.mark.parametrize('cuerpo', [{}, {'user_id': 'abc'}, {'user_id': 1.5}])
def test_checkout_con_user_id_invalido_da_400(client, auth_headers, cuerpo):
    resp = client.post('/orders', headers=auth_headers, json=cuerpo)
    assert resp.status_code == 400


def test_segundo_checkout_seguido_da_400_por_carrito_vacio(client, auth_headers):
    # simula el doble clic: el primero vacia el carrito
    _agregar(client, auth_headers, product_id=1)
    assert _checkout(client, auth_headers).status_code == 201
    assert _checkout(client, auth_headers).status_code == 400


def test_checkout_solo_vacia_el_carrito_del_comprador(client, auth_headers):
    _agregar(client, auth_headers, product_id=1, user_id=1)
    _agregar(client, auth_headers, product_id=1, user_id=2)
    _checkout(client, auth_headers, user_id=1)
    assert client.get('/cart/2', headers=auth_headers).get_json()['item_count'] == 1


def test_checkout_quita_de_favoritos_lo_comprado(client, auth_headers):
    for user_id, product_id in [(1, 1), (1, 2), (2, 1)]:
        client.post('/favorites', headers=auth_headers,
                    json={'user_id': user_id, 'product_id': product_id})
    _pedido_creado(client, auth_headers, user_id=1)   # compra el producto 1
    favoritos = client.get('/favorites', headers=auth_headers).get_json()
    assert {'user_id': 1, 'product_id': 1} not in favoritos
    assert {'user_id': 1, 'product_id': 2} in favoritos
    assert {'user_id': 2, 'product_id': 1} in favoritos


def test_el_pedido_queda_guardado_en_el_json(client, auth_headers):
    pedido = _pedido_creado(client, auth_headers)
    with open('db.json', encoding='utf-8') as f:   # el client hizo chdir al tmp
        datos = json.load(f)
    assert datos['orders'] == [pedido]
    assert datos['carts'] == []


# ------------------------------------------------- Checkout con producto borrado

@pytest.fixture
def client_con_producto_borrado(tmp_path, monkeypatch):
    with open('db.json', encoding='utf-8') as f:
        datos = json.load(f)
    datos['carts'] = [
        {'user_id': 1, 'product_id': 1, 'quantity': 1},
        {'user_id': 1, 'product_id': 999, 'quantity': 1},
    ]
    with open(tmp_path / 'db.json', 'w', encoding='utf-8') as f:
        json.dump(datos, f)
    monkeypatch.chdir(tmp_path)
    JsonStore._instance = None
    with create_app().test_client() as c:
        yield c


def test_checkout_con_producto_borrado_da_404_y_no_crea_pedido(client_con_producto_borrado, auth_headers):
    c = client_con_producto_borrado
    resp = _checkout(c, auth_headers)
    assert resp.status_code == 404
    assert resp.get_json()['message'] == 'Product not found: 999'
    assert c.get('/orders?user_id=1', headers=auth_headers).get_json() == []


# ------------------------------------------------------------------ Consulta

def test_los_pedidos_tienen_ids_consecutivos(client, auth_headers):
    primero = _pedido_creado(client, auth_headers)
    segundo = _pedido_creado(client, auth_headers)
    assert segundo['id'] == primero['id'] + 1


def test_listar_pedidos_del_mas_reciente_al_mas_antiguo(client, auth_headers):
    ids = [_pedido_creado(client, auth_headers)['id'] for _ in range(3)]
    resp = client.get('/orders?user_id=1', headers=auth_headers)
    assert [p['id'] for p in resp.get_json()] == list(reversed(ids))


def test_listar_pedidos_solo_trae_los_del_usuario(client, auth_headers):
    _pedido_creado(client, auth_headers, user_id=1)
    _pedido_creado(client, auth_headers, user_id=2)
    pedidos = client.get('/orders?user_id=2', headers=auth_headers).get_json()
    assert [p['user_id'] for p in pedidos] == [2]


@pytest.mark.parametrize('query', ['', '?user_id=', '?user_id=abc'])
def test_listar_pedidos_sin_user_id_valido_da_400(client, auth_headers, query):
    resp = client.get(f'/orders{query}', headers=auth_headers)
    assert resp.status_code == 400


def test_consultar_pedido_inexistente_da_404(client, auth_headers):
    assert client.get('/orders/999', headers=auth_headers).status_code == 404


# ---------------------------------------------------------- Cambio de estado

def test_cancelar_pedido_pendiente(client, auth_headers):
    pedido = _pedido_creado(client, auth_headers)
    resp = _accion(client, auth_headers, pedido['id'], 'cancel')
    assert resp.get_json()['order']['status'] == 'cancelled'


def test_transicion_no_permitida_da_409_y_no_cambia_el_estado(client, auth_headers):
    pedido = _pedido_creado(client, auth_headers)
    resp = _accion(client, auth_headers, pedido['id'], 'ship')   # sin pagar
    assert resp.status_code == 409
    guardado = client.get(f'/orders/{pedido["id"]}', headers=auth_headers).get_json()
    assert guardado['status'] == 'pending'


def test_pedido_entregado_no_se_puede_cancelar(client, auth_headers):
    pedido = _pedido_creado(client, auth_headers)
    for accion in ['pay', 'ship', 'deliver']:
        _accion(client, auth_headers, pedido['id'], accion)
    assert _accion(client, auth_headers, pedido['id'], 'cancel').status_code == 409


@pytest.mark.parametrize('cuerpo', [{}, {'action': 'refund'}, {'action': ['pay']}])
def test_accion_invalida_da_400(client, auth_headers, cuerpo):
    pedido = _pedido_creado(client, auth_headers)
    resp = client.patch(f'/orders/{pedido["id"]}', headers=auth_headers, json=cuerpo)
    assert resp.status_code == 400


def test_cambiar_estado_de_pedido_inexistente_da_404(client, auth_headers):
    assert _accion(client, auth_headers, 999, 'pay').status_code == 404


def test_el_cambio_de_estado_queda_guardado_en_el_json(client, auth_headers):
    pedido = _pedido_creado(client, auth_headers)
    _accion(client, auth_headers, pedido['id'], 'pay')
    with open('db.json', encoding='utf-8') as f:
        datos = json.load(f)
    assert datos['orders'][0]['status'] == 'paid'
