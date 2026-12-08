"""
Tests de caracterizacion de /favorites.
"""

import pytest

from tests.conftest import auth_headers


def test_get_favorites_sin_token_da_401(client):
    resp = client.get('/favorites')
    assert resp.status_code == 401


def test_get_favorites_con_token_devuelve_lista(client, auth_headers):
    resp = client.get('/favorites', headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.get_json(), list)


def test_bug3a_el_favorito_agregado_deberia_persistir(client, auth_headers):
    """Arreglado con los repositorios: favoritos ahora usa db.json como todo
    lo demas, ya no apunta a favorites.json que no existia."""
    client.post('/favorites', headers=auth_headers,
                json={'user_id': 1, 'product_id': 2})
    resp = client.get('/favorites', headers=auth_headers)
    favoritos = resp.get_json()
    assert {'user_id': 1, 'product_id': 2} in favoritos


def test_bug3b_eliminar_favorito_deberia_dar_200(client, auth_headers):
    """Arreglado: antes llamaba a save_favorites() que no existia y daba 500.
    Ahora el repositorio tiene remove_by_user_and_product."""
    resp = client.delete('/favorites', headers=auth_headers,
                         json={'user_id': 1, 'product_id': 2})
    assert resp.status_code == 200


def test_no_se_puede_agregar_favorito_de_producto_inexistente(client, auth_headers):
    resp = client.post('/favorites', headers=auth_headers,
                       json={'user_id': 1, 'product_id': 9999})
    assert resp.status_code == 404


@pytest.mark.parametrize('campo, valor', [
    ('user_id', 1.9),
    ('user_id', True),
    ('product_id', 1.0),
    ('product_id', False),
    ('user_id', 'abc'),
    ('product_id', None),
])
def test_h3_agregar_favorito_con_ids_no_enteros_da_400(client, auth_headers, campo, valor):
    """Hallazgo H3: antes 1.9 se truncaba a 1 y True se tomaba como 1, y el
    favorito se guardaba con otro id (201). Ahora responde 400 como el carrito."""
    cuerpo = {'user_id': 1, 'product_id': 1, campo: valor}
    resp = client.post('/favorites', headers=auth_headers, json=cuerpo)
    assert resp.status_code == 400
    assert resp.get_json()['message'] == f'{campo} must be an integer'
    assert client.get('/favorites', headers=auth_headers).get_json() == []


@pytest.mark.parametrize('cuerpo', [
    {'user_id': 1.9, 'product_id': 1},
    {'user_id': 1, 'product_id': True},
])
def test_h3_eliminar_favorito_con_ids_no_enteros_da_400(client, auth_headers, cuerpo):
    client.post('/favorites', headers=auth_headers, json={'user_id': 1, 'product_id': 1})
    resp = client.delete('/favorites', headers=auth_headers, json=cuerpo)
    assert resp.status_code == 400
    assert client.get('/favorites', headers=auth_headers).get_json() == [
        {'user_id': 1, 'product_id': 1}
    ]


def test_agregar_favorito_acepta_ids_numericos_en_texto(client, auth_headers):
    resp = client.post('/favorites', headers=auth_headers,
                       json={'user_id': '1', 'product_id': '2'})
    assert resp.status_code == 201
    assert resp.get_json()['favorite'] == {'user_id': 1, 'product_id': 2}
