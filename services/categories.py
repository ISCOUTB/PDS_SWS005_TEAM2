"""
Reglas de negocio de categorias.

Acuerdate que en el codigo original el chequeo de duplicados nunca
funcionaba porque comparaba un string contra una lista de dicts. Ahora la
regla vive aca y compara nombre contra nombre, sin importar mayusculas.
"""

from dataclasses import asdict

from services.exceptions import NotFoundError, ValidationError


class CategoryService:
    def __init__(self, category_repo, factory):
        self.category_repo = category_repo
        self.factory = factory

    def get_all(self):
        return self.category_repo.get_all()

    def get_by_id(self, category_id):
        category = self.category_repo.get_by_id(category_id)
        if category is None:
            raise NotFoundError('Category not found')
        return category

    def create(self, name):
        if not name:
            raise ValidationError('Category name is required')

        name = name.strip()
        if not name:
            raise ValidationError('Category name is required')

        # aca se arregla el bug 5: comparaba 'men' in [{'name': 'men'}, ...]
        if any(c['name'].lower() == name.lower() for c in self.category_repo.get_all()):
            raise ValidationError('Category already exists')

        category = self.factory.create_category(name, self.category_repo.get_all())
        return self.category_repo.add(asdict(category))

    def delete(self, name):
        if not name:
            raise ValidationError('Category name is required')

        removed = self.category_repo.remove_by_name(name)
        if not removed:
            raise NotFoundError('Category not found')
