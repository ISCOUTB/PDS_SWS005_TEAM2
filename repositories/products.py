from repositories.base import BaseRepository


class ProductRepository(BaseRepository):
    key = 'products'

    def get_by_category(self, category_name):
        name = category_name.lower()
        return [p for p in self.get_all() if (p.get('category') or '').lower() == name]
