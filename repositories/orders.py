from repositories.base import BaseRepository


class OrderRepository(BaseRepository):
    key = 'orders'

    def get_by_user(self, user_id):
        return [o for o in self.get_all() if o.get('user_id') == user_id]

    def update(self, order):
        """Reemplaza el pedido que tenga el mismo id por la version nueva."""
        items = self.get_all()
        for index, existing in enumerate(items):
            if existing.get('id') == order.get('id'):
                items[index] = order
        self.store.set(self.key, items)
        return order
