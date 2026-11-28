"""
Repositorio base generico (Template Method).

Cada subclase solo define la clave de su entidad dentro del json
(p.ej. 'products') y los filtros que necesite. El flujo comun queda aca:

    add(): hook de validacion -> agregar a la lista -> persistir
    remove_where(): filtrar -> persistir

Asi ya no hay un get_/add_ copiado por cada entidad como en la clase
DatabaseConnection original.
"""


class BaseRepository:
    key = None  # las subclases definen la clave del json

    def __init__(self, store):
        self.store = store

    def _before_add(self, entity):
        """Hook que las subclases pueden sobreescribir para validar antes
        de guardar. Por defecto no hace nada."""
        pass

    def get_all(self):
        return self.store.get(self.key)

    def get_by_id(self, entity_id):
        return next((e for e in self.get_all() if e.get('id') == entity_id), None)

    def add(self, entity):
        self._before_add(entity)
        items = self.get_all()
        items.append(entity)
        self.store.set(self.key, items)
        return entity

    def remove_where(self, predicate):
        """Elimina los elementos que cumplen el predicado. Devuelve True
        si se elimino al menos uno."""
        items = self.get_all()
        remaining = [e for e in items if not predicate(e)]
        self.store.set(self.key, remaining)
        return len(remaining) != len(items)
