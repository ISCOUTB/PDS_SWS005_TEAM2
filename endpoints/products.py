from flask import request

from authentication import AuthenticatedResource


class ProductsResource(AuthenticatedResource):
    """Los endpoints solo manejan HTTP: parsean el request, llaman al
    service y devuelven la respuesta. Las reglas estan en el service y los
    errores los convierte el handler global en json."""

    def __init__(self, product_service):
        self.product_service = product_service

    def get(self, product_id=None):
        # el id tiene prioridad sobre el filtro por categoria
        if product_id is not None:
            return self.product_service.get_by_id(product_id)

        category_filter = request.args.get('category')
        if category_filter:
            return self.product_service.get_by_category(category_filter)

        return self.product_service.get_all()

    def post(self):
        data = request.get_json(silent=True) or {}
        product = self.product_service.create(
            data.get('name'),
            data.get('category'),
            data.get('price'),
        )
        return {'message': 'Product added', 'product': product}, 201
