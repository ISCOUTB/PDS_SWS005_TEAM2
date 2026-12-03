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
