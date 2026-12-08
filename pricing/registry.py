"""
Registro de estrategias de precio.

Guarda las estrategias por codigo en un dict, asi buscar la politica es O(1)
y GET /pricing puede listar los codigos sin hardcodear nada en el frontend.
"""

from services.exceptions import ValidationError


class PricingRegistry:
    def __init__(self):
        self._strategies = {}

    def register(self, strategy):
        self._strategies[strategy.code.upper()] = strategy

    def get(self, code):
        normalized = (code or 'REGULAR').upper()
        strategy = self._strategies.get(normalized)
        if strategy is None:
            raise ValidationError(f'Unknown pricing code: {normalized}')
        return strategy

    def codes(self):
        return [
            {'code': s.code, 'description': s.description}
            for s in self._strategies.values()
        ]
