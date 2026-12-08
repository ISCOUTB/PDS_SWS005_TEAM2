"""
Almacen json que hace de base de datos, con patron Singleton.

Antes cada request creaba su propio DatabaseConnection y releia el archivo
completo en cada peticion (Flask-RESTful instancia el Resource por request).
Ahora la app entera comparte una sola instancia: el json se carga una vez y
todos los repositorios trabajan sobre la misma copia en memoria.

Concurrencia: `app.run` atiende cada request en un hilo. `write_lock` es el
candado de escritura: create_app lo toma durante toda la peticion que
modifica datos (POST, PUT, PATCH, DELETE), asi los pasos "leer -> decidir ->
guardar" de los services no se mezclan entre dos peticiones. Es reentrante,
para que `set` pueda volver a tomarlo dentro de esa misma peticion.
"""

import copy
import json
import logging
import os
import tempfile
import threading

from config import DB_FILE

logger = logging.getLogger(__name__)


class JsonStore:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        # doble chequeo para que solo exista una instancia
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        # asi el __init__ no recarga el archivo en cada JsonStore()
        if self._initialized:
            return
        self.file_path = DB_FILE
        self.write_lock = threading.RLock()
        self._data = self._load()
        self._initialized = True

    def _load(self):
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            # si el archivo no existe se arranca vacio, pero queda registrado
            logger.warning('el archivo %s no existe, arranco vacio', self.file_path)
            return {}

    def get(self, key):
        """Devuelve una copia profunda de la lista que hay bajo `key`.

        Profunda para que modificar un dict devuelto no cambie la copia en
        memoria sin pasar por `set` (y sin quedar guardado en el archivo).
        """
        return copy.deepcopy(self._data.get(key, []))

    def set(self, key, value):
        """Reemplaza la lista bajo `key` y guarda todo en el archivo."""
        with self.write_lock:
            self._data[key] = value
            self._save()

    def _save(self):
        """Escribe el json de forma atomica.

        Primero se escribe un archivo temporal en la misma carpeta y despues
        se reemplaza el original con os.replace, que es atomico. Si el
        proceso falla a mitad de la escritura, db.json queda como estaba en
        vez de quedar truncado.
        """
        folder = os.path.dirname(os.path.abspath(self.file_path))
        fd, tmp_path = tempfile.mkstemp(prefix='.db-', suffix='.tmp', dir=folder)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(self._data, f, indent=4, allow_nan=False)
            os.replace(tmp_path, self.file_path)
        except BaseException:
            os.remove(tmp_path)
            raise
