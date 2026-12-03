"""
Tests de /auth.

Los tests de los bugs que ya estan arreglados (1 y 9) quedan como guardias
para que no se vuelvan a romper.
"""

from tests.conftest import USERNAME, PASSWORD, login


def test_login_con_credenciales_correctas_devuelve_token(client):
    resp = client.post('/auth', json={'username': USERNAME, 'password': PASSWORD})
    assert resp.status_code == 200
    body = resp.get_json()
    assert 'token' in body


def test_login_con_contrasena_mala_da_401(client):
    resp = client.post('/auth', json={'username': USERNAME, 'password': 'incorrecta'})
    assert resp.status_code == 401


def test_bug1_el_token_del_login_deberia_servir_para_los_endpoints(client):
    """Arreglado en el commit de limpieza: /auth y is_valid_token ahora usan
    la misma constante (config.AUTH_TOKEN). Antes daba 401 con el token del login."""
    token = login(client)
    resp = client.get('/products', headers={'Authorization': token})
    assert resp.status_code == 200


def test_bug9_login_sin_body_deberia_dar_400_en_json(client):
    """Arreglado: ahora se valida que lleguen username y password antes de
    tocar request.json, y responde 400 en JSON en vez del 415 en HTML."""
    resp = client.post('/auth')
    assert resp.status_code == 400
    assert resp.is_json
