"""
Almacen json que hace de base de datos, con patron Singleton.

Antes cada request creaba su propio DatabaseConnection y releia el archivo
completo en cada peticion (Flask-RESTful instancia el Resource por request).
Ahora la app entera comparte una sola instancia: el json se carga una vez y
todos los repositorios trabajan sobre la misma copia en memoria.
"""

import json
import logging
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
        self._data = self._load()
        self._initialized = True
        self._write_lock = threading.Lock()

    def _load(self):
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            # si el archivo no existe se arranca vacio, pero queda registrado
            logger.warning('el archivo %s no existe, arranco vacio', self.file_path)
            return {}

    def get(self, key):
        """Devuelve una copia de la lista que hay bajo `key`."""
        return list(self._data.get(key, []))

    def set(self, key, value):
        """Reemplaza la lista bajo `key` y guarda todo en el archivo.

        El lock evita que dos escrituras simultaneas pisen el json: cada
        una modifica _data y vuelca el archivo completo de forma atomica.
        """
        with self._write_lock:
            self._data[key] = value
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump(self._data, f, indent=4)
