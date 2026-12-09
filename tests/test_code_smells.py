"""
Pruebas de regresion del barrido de code smells del backend (CS1 a CS9).

Cada grupo corresponde a un hallazgo documentado en tests/PRUEBAS.md,
seccion 8. Las de concurrencia lanzan varios hilos contra la app real (con
la fixture `client`, sobre una copia temporal de db.json).
"""

import importlib
import json
import math
import os
import threading

import pytest

import app as app_module
import config
import utils.json_store as json_store_module
from authentication import AUTH_SERVICE_KEY, AuthService, TokenValidator
from repositories.products import ProductRepository
from services.exceptions import ValidationError
from services.validation import parse_int, parse_price, parse_text
from utils.json_store import JsonStore


def _en_paralelo(client, n, peticion):
    """Lanza `n` hilos que arrancan a la vez y hacen `peticion(cliente, i)`."""
    app = client.application
    barrera = threading.Barrier(n)
    respuestas = [None] * n

    def trabajador(i):
        c = app.test_client()
        barrera.wait()
        respuestas[i] = peticion(c, i)

    hilos = [threading.Thread(target=trabajador, args=(i,)) for i in range(n)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(timeout=30)
    return respuestas


def _leer_db():
    with open('db.json', encoding='utf-8') as f:   # el client hizo chdir al tmp
        return f.read()


# ------------------------------------------- CS1: escrituras concurrentes

def test_cs1_altas_simultaneas_de_favoritos_no_se_pierden(client, auth_headers):
    respuestas = _en_paralelo(client, 20, lambda c, i: c.post(
        '/favorites', headers=auth_headers, json={'user_id': 100 + i, 'product_id': 1}))
    assert all(r.status_code == 201 for r in respuestas)
    favoritos = client.get('/favorites', headers=auth_headers).get_json()
    assert sorted(f['user_id'] for f in favoritos) == list(range(100, 120))


def test_cs1_sumas_simultaneas_al_mismo_producto_del_carrito(client, auth_headers):
    _en_paralelo(client, 10, lambda c, i: c.post(
        '/cart/items', headers=auth_headers,
        json={'user_id': 1, 'product_id': 1, 'quantity': 1}))
    carrito = client.get('/cart/1', headers=auth_headers).get_json()
    assert len(carrito['items']) == 1           # sin filas duplicadas
    assert carrito['items'][0]['quantity'] == 10  # sin sumas perdidas


def test_cs1_altas_simultaneas_de_productos_tienen_ids_unicos(client, auth_headers):
    antes = len(client.get('/products', headers=auth_headers).get_json())
    respuestas = _en_paralelo(client, 10, lambda c, i: c.post(
        '/products', headers=auth_headers,
        json={'name': f'P{i}', 'category': 'men', 'price': 10}))
    ids = [r.get_json()['product']['id'] for r in respuestas]
    assert len(set(ids)) == 10
    assert len(client.get('/products', headers=auth_headers).get_json()) == antes + 10


def test_cs1_las_lecturas_no_esperan_al_candado_de_escritura(client, auth_headers):
    store = JsonStore()
    tomado, soltar = threading.Event(), threading.Event()

    def escritor_lento():
        with store.write_lock:
            tomado.set()
            soltar.wait(timeout=10)

    hilo = threading.Thread(target=escritor_lento)
    hilo.start()
    tomado.wait(timeout=10)
    try:
        resp = client.get('/products', headers=auth_headers)
        assert resp.status_code == 200
    finally:
        soltar.set()
        hilo.join()


def test_cs1_el_candado_se_libera_aunque_la_peticion_falle(client, auth_headers):
    resp = client.post('/products', headers=auth_headers, json={'name': 'x'})
    assert resp.status_code == 400
    libre = []

    def probar_candado():
        lock = JsonStore().write_lock
        tomado = lock.acquire(blocking=False)
        libre.append(tomado)
        if tomado:
            lock.release()

    hilo = threading.Thread(target=probar_candado)
    hilo.start()
    hilo.join()
    assert libre == [True]


# ------------------------------------------------ CS2: escritura atomica

@pytest.fixture
def store(tmp_path, monkeypatch):
    archivo = tmp_path / 'db.json'
    archivo.write_text('{"products": [{"id": 1}]}', encoding='utf-8')
    monkeypatch.chdir(tmp_path)
    JsonStore._instance = None
    s = JsonStore()
    yield s
    JsonStore._instance = None


def test_cs2_si_la_escritura_falla_db_json_queda_intacto(store, monkeypatch):
    original = _leer_db()

    def dump_que_falla(data, f, **kwargs):
        f.write('{"products": [')   # escritura a medias
        raise OSError('disco lleno')

    monkeypatch.setattr(json_store_module.json, 'dump', dump_que_falla)
    with pytest.raises(OSError):
        store.set('products', [{'id': 1}, {'id': 2}])
    assert _leer_db() == original
    assert [f for f in os.listdir('.') if f.endswith('.tmp')] == []


def test_cs2_un_valor_no_json_no_llega_al_archivo(store):
    original = _leer_db()
    with pytest.raises(ValueError):
        store.set('products', [{'id': 2, 'price': math.nan}])
    assert _leer_db() == original


def test_cs2_set_guarda_json_valido(store):
    store.set('products', [{'id': 1}, {'id': 2}])
    assert json.loads(_leer_db())['products'] == [{'id': 1}, {'id': 2}]


def test_cs2_modificar_lo_que_devuelve_get_no_cambia_el_store(store):
    productos = store.get('products')
    productos[0]['id'] = 999
    assert store.get('products') == [{'id': 1}]


# -------------------------------------- CS3: validacion de tipos de entrada

@pytest.mark.parametrize('cuerpo, mensaje', [
    ({'name': 'x', 'category': 5, 'price': 10}, 'Category is required'),
    ({'name': 'x', 'category': ['men'], 'price': 10}, 'Category is required'),
    ({'name': 123, 'category': 'men', 'price': 10}, 'Name is required'),
    ({'name': '   ', 'category': 'men', 'price': 10}, 'Name is required'),
    ({'name': 'x', 'category': 'men', 'price': 'NaN'}, 'Price must be a number'),
    ({'name': 'x', 'category': 'men', 'price': 'inf'}, 'Price must be a number'),
    ({'name': 'x', 'category': 'men', 'price': '-Infinity'}, 'Price must be a number'),
    ({'name': 'x', 'category': 'men', 'price': True}, 'Price must be a number'),
])
def test_cs3_producto_con_datos_de_tipo_invalido_da_400(client, auth_headers, cuerpo, mensaje):
    antes = client.get('/products', headers=auth_headers).get_json()
    resp = client.post('/products', headers=auth_headers, json=cuerpo)
    assert resp.status_code == 400
    assert resp.get_json()['message'] == mensaje
    assert client.get('/products', headers=auth_headers).get_json() == antes
    json.loads(_leer_db())   # db.json sigue siendo json valido


def test_cs3_precio_numerico_en_texto_se_sigue_aceptando(client, auth_headers):
    resp = client.post('/products', headers=auth_headers,
                       json={'name': ' Gorra ', 'category': 'men', 'price': '12.5'})
    assert resp.status_code == 201
    assert resp.get_json()['product'] | {'id': None} == {
        'id': None, 'name': 'Gorra', 'category': 'men', 'price': 12.5}


@pytest.mark.parametrize('metodo, nombre', [
    ('post', 123), ('post', ['men']), ('post', '   '), ('delete', 5),
])
def test_cs3_categoria_con_nombre_que_no_es_texto_da_400(client, auth_headers, metodo, nombre):
    resp = getattr(client, metodo)('/categories', headers=auth_headers, json={'name': nombre})
    assert resp.status_code == 400
    assert resp.get_json()['message'] == 'Category name is required'


# ------------------------------------------ CS4: debug apagado por defecto

def test_cs4_debug_apagado_si_no_se_define_flask_debug(monkeypatch):
    monkeypatch.delenv('FLASK_DEBUG', raising=False)
    try:
        assert importlib.reload(config).DEBUG is False
    finally:
        monkeypatch.undo()
        importlib.reload(config)


def test_cs4_debug_se_prende_con_flask_debug_1(monkeypatch):
    monkeypatch.setenv('FLASK_DEBUG', '1')
    try:
        assert importlib.reload(config).DEBUG is True
    finally:
        monkeypatch.undo()
        importlib.reload(config)


# --------------------------------------- CS5: una sola instancia de auth

class AceptaOtro(TokenValidator):
    def is_valid(self, token):
        return token == 'otro'


def test_cs5_require_auth_usa_el_auth_service_de_la_app(client):
    client.application.extensions[AUTH_SERVICE_KEY] = AuthService(AceptaOtro())
    assert client.get('/products', headers={'Authorization': 'otro'}).status_code == 200
    assert client.get('/products', headers={'Authorization': 'abcd12345'}).status_code == 401


@pytest.mark.parametrize('cuerpo', [
    {'username': 123, 'password': 'desingp'},
    {'username': 'student', 'password': ['desingp']},
])
def test_cs5_login_con_credenciales_que_no_son_texto_da_401(client, cuerpo):
    assert client.post('/auth', json=cuerpo).status_code == 401


# ------------------------------- CS6: validaciones compartidas (sin duplicar)

@pytest.mark.parametrize('valor, esperado', [(7, 7), ('7', 7), (' 7 ', 7)])
def test_cs6_parse_int_acepta_enteros_y_texto_numerico(valor, esperado):
    assert parse_int(valor, 'user_id') == esperado


@pytest.mark.parametrize('valor', [True, False, 1.9, 1.0, None, 'abc', '', [1]])
def test_cs6_parse_int_rechaza_lo_demas(valor):
    with pytest.raises(ValidationError, match='user_id must be an integer'):
        parse_int(valor, 'user_id')


def test_cs6_parse_text_recorta_espacios():
    assert parse_text('  men  ', 'Category') == 'men'


@pytest.mark.parametrize('valor', [None, '', '   ', 5, ['x']])
def test_cs6_parse_text_rechaza_vacios_y_no_textos(valor):
    with pytest.raises(ValidationError, match='Category is required'):
        parse_text(valor, 'Category')


@pytest.mark.parametrize('valor, esperado', [(10, 10.0), ('12.5', 12.5), (0.01, 0.01)])
def test_cs6_parse_price_acepta_positivos_finitos(valor, esperado):
    assert parse_price(valor) == esperado


@pytest.mark.parametrize('valor, mensaje', [
    (0, 'greater than 0'), (-5, 'greater than 0'),
    ('NaN', 'must be a number'), ('inf', 'must be a number'), (math.inf, 'must be a number'),
    (True, 'must be a number'), ('diez', 'must be a number'), (None, 'must be a number'),
])
def test_cs6_parse_price_rechaza_lo_demas(valor, mensaje):
    with pytest.raises(ValidationError, match=mensaje):
        parse_price(valor)


# --------------------------------------- CS7: valores fijos en configuracion

def test_cs7_el_monto_minimo_sale_de_la_configuracion(tmp_path, monkeypatch, auth_headers):
    with open('db.json', encoding='utf-8') as f:
        datos = json.load(f)
    (tmp_path / 'db.json').write_text(json.dumps(datos), encoding='utf-8')
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(app_module, 'MIN_ORDER_AMOUNT', 50.0)
    JsonStore._instance = None
    c = app_module.create_app().test_client()
    c.post('/cart/items', headers=auth_headers, json={'user_id': 1, 'product_id': 1, 'quantity': 2})
    resp = c.post('/orders', headers=auth_headers, json={'user_id': 1})   # 41.98 < 50
    assert resp.status_code == 400
    assert resp.get_json()['message'] == 'Minimum order amount is 50.0'


@pytest.mark.parametrize('origen', ['http://localhost:5173', 'http://127.0.0.1:5173'])
def test_cs7_cors_permite_los_dos_origenes_del_dev_server(client, auth_headers, origen):
    resp = client.get('/products', headers={**auth_headers, 'Origin': origen})
    assert resp.headers.get('Access-Control-Allow-Origin') == origen


def test_cs7_cors_no_permite_otros_origenes(client, auth_headers):
    resp = client.get('/products', headers={**auth_headers, 'Origin': 'http://evil.example'})
    assert 'Access-Control-Allow-Origin' not in resp.headers


# -------------------------------------- CS8: importar app.py no tiene efectos

def test_cs8_importar_app_no_crea_la_app_ni_lee_db_json(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)   # sin db.json en la carpeta
    JsonStore._instance = None
    modulo = importlib.reload(app_module)
    assert JsonStore._instance is None
    assert not hasattr(modulo, 'app')
    assert callable(modulo.create_app)


# -------------------------- CS9: producto con categoria nula en el repositorio

class StoreFalso:
    def __init__(self, productos):
        self.productos = productos

    def get(self, key):
        return list(self.productos)


def test_cs9_filtrar_por_categoria_tolera_productos_con_categoria_nula():
    repo = ProductRepository(StoreFalso([
        {'id': 1, 'name': 'A', 'category': None, 'price': 1},
        {'id': 2, 'name': 'B', 'category': 'Men', 'price': 1},
        {'id': 3, 'name': 'C', 'price': 1},
    ]))
    assert [p['id'] for p in repo.get_by_category('men')] == [2]
