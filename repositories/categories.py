from repositories.base import BaseRepository


class CategoryRepository(BaseRepository):
    key = 'categories'

    def remove_by_name(self, name):
        return self.remove_where(lambda c: c.get('name') == name)
