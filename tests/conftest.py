"""
Fixture compartida para los tests.

La app original abria el archivo 'db.json' relativo al directorio de
trabajo, asi que copiamos el db.json original a un directorio temporal y
hacemos chdir ahi para no ensuciar el archivo real en cada test.

Con la app factory se puede armar la app por test, y como el JsonStore es
singleton, lo reinicio para que cada test trabaje con su propia copia.
"""

import shutil

import pytest

from app import create_app
from utils.json_store import JsonStore


TOKEN_VALIDO = 'abcd12345'  # el que comparten /auth y el validador via config.AUTH_TOKEN
USERNAME = 'student'
PASSWORD = 'desingp'


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Client de Flask apuntando a una copia temporal de db.json."""
    shutil.copy('db.json', tmp_path / 'db.json')
    monkeypatch.chdir(tmp_path)
    JsonStore._instance = None
    app = create_app()
    with app.test_client() as c:
        yield c


@pytest.fixture
def auth_headers():
    """Headers con el token estatico que la app considera valido."""
    return {'Authorization': TOKEN_VALIDO}


def login(client):
    """Hace login contra /auth y devuelve el token que genera la app."""
    resp = client.post('/auth', json={'username': USERNAME, 'password': PASSWORD})
    assert resp.status_code == 200
    return resp.get_json()['token']
