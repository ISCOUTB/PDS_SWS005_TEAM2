from repositories.base import BaseRepository
from services.exceptions import ValidationError


class CartRepository(BaseRepository):
    key = 'carts'

    def _before_add(self, entity):
        # red de seguridad: el service ya valida la cantidad, pero aca no
        # dejamos pasar una cantidad no positiva ni por error
        if entity.get('quantity', 1) <= 0:
            raise ValidationError('Quantity must be greater than 0')

    def get_by_user(self, user_id):
        return [c for c in self.get_all() if c.get('user_id') == user_id]

    def find_item(self, user_id, product_id):
        return next(
            (c for c in self.get_all()
             if c.get('user_id') == user_id and c.get('product_id') == product_id),
            None,
        )

    def update_quantity(self, user_id, product_id, quantity):
        items = self.get_all()
        for item in items:
            if item.get('user_id') == user_id and item.get('product_id') == product_id:
                item['quantity'] = quantity
        self.store.set(self.key, items)

    def remove_item(self, user_id, product_id):
        return self.remove_where(
            lambda c: c.get('user_id') == user_id and c.get('product_id') == product_id
        )

    def clear_user(self, user_id):
        return self.remove_where(lambda c: c.get('user_id') == user_id)
