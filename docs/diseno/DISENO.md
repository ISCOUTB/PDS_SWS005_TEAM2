# Documento de diseño — Módulo de Carrito y Pedidos

**Proyecto de software — fase 1** · Repositorio `ISCOUTB/PDS_SWS005_TEAM2`
**Diseñador de software:** Luis Herrera · **Versión:** 1.0

| Integrante | Rol |
|---|---|
| Leisman | Frontend |
| Santiago | Backend |
| Julio | Testing |
| Luis Herrera | Diseño de software |

---

## Contenido

1. [Contexto y alcance](#1-contexto-y-alcance)
2. [Problema y objetivos](#2-problema-y-objetivos)
3. [Historias de usuario](#3-historias-de-usuario)
4. [Arquitectura e integración](#4-arquitectura-e-integración)
5. [Modelo de datos](#5-modelo-de-datos)
6. [Patrones de diseño](#6-patrones-de-diseño)
7. [Diagrama de clases](#7-diagrama-de-clases)
8. [Flujos y estados](#8-flujos-y-estados)
9. [Contrato de la API](#9-contrato-de-la-api)
10. [Arquitectura del frontend](#10-arquitectura-del-frontend)
11. [Decisiones de diseño](#11-decisiones-de-diseño)
12. [Guía para cada rol](#12-guía-para-cada-rol)
13. [Riesgos y hallazgos](#13-riesgos-y-hallazgos)

---

## 1. Contexto y alcance

La API de la tienda ya fue refactorizada en la actividad anterior. Su arquitectura es por capas:

- **endpoints/**: Resources delgados que solo traducen HTTP.
- **services/**: reglas de negocio (Facade / Service Layer).
- **repositories/**: acceso a datos sobre `BaseRepository` (Template Method).
- **utils/json_store.py**: `JsonStore`, un Singleton sobre `db.json`.
- **app.py**: `create_app()` construye todo e inyecta dependencias.

Patrones que **ya existen** y que este módulo reutiliza sin repetir: Singleton, Repository + Template Method, Factory Method (`EntityFactory`), Strategy + Decorator en autenticación, Facade y App Factory con inyección de dependencias.

**Dentro del alcance:** carrito de compras, cálculo de precios con promociones, checkout con validaciones, pedidos con ciclo de vida y reacciones automáticas a la creación del pedido.

**Fuera del alcance:** pagos reales, inventario/stock, usuarios reales (el `user_id` se sigue enviando en el request, como ya hacen los favoritos) y envío real de correos.

## 2. Problema y objetivos

**Problema.** La tienda permite ver productos y marcar favoritos, pero no comprar. Falta el flujo que da sentido al catálogo.

**Objetivos funcionales**

- Un usuario puede agregar, ver y quitar productos de su carrito.
- Puede ver el total aplicando una política de precios.
- Puede confirmar el carrito como pedido y consultar sus pedidos.
- Un pedido avanza por estados: pendiente, pagado, enviado, entregado o cancelado.

**Objetivos de diseño** (resultado de aprendizaje: reutilización y capacidad de expansión)

| Objetivo | Cómo se logra |
|---|---|
| Agregar promociones sin modificar código existente | Strategy + registro de estrategias |
| Agregar o reordenar reglas de checkout sin tocar el servicio | Chain of Responsibility armada en `create_app` |
| Impedir transiciones inválidas en un solo lugar | State |
| Agregar reacciones al pedido sin tocar el checkout | Observer |
| No romper nada de lo existente | Solo se agregan rutas; las 35 pruebas actuales deben seguir pasando |

> En `REFLECTION.md` (sección 7) se dejó escrito que Observer y Chain of Responsibility no se usaron porque *no había eventos que observar ni cadenas de validación largas*. Este módulo introduce exactamente esas dos condiciones, por eso ahora sí se justifican.

## 3. Historias de usuario

Sirven como backlog para Scrum. Cada una tiene criterios de aceptación que Julio convierte en pruebas.

| ID | Historia | Criterios de aceptación |
|---|---|---|
| HU-01 | Como cliente quiero agregar un producto a mi carrito | 201 con el carrito actualizado. Si ya estaba, se suma la cantidad. Producto inexistente: 404. Cantidad fuera de 1..10: 400. Sin token: 401. |
| HU-02 | Como cliente quiero ver mi carrito | 200 con líneas, `item_count` y `subtotal`. Carrito vacío: lista vacía y subtotal 0. |
| HU-03 | Como cliente quiero quitar un producto del carrito | 200 con el carrito actualizado. Si no estaba: 404. |
| HU-04 | Como cliente quiero ver el total con una promoción | 200 con `subtotal`, `discount` y `total`. Código desconocido: 400. `GET /pricing` lista los códigos. |
| HU-05 | Como cliente quiero confirmar mi compra | 201 con el pedido en `pending`. El carrito queda vacío. Los productos comprados salen de favoritos. Carrito vacío o subtotal menor al mínimo: 400. |
| HU-06 | Como cliente quiero ver mis pedidos | 200 con los pedidos del usuario, del más reciente al más antiguo. |
| HU-07 | Como operador quiero cambiar el estado de un pedido | 200 si la transición es válida. 409 si no lo es. Pedido inexistente: 404. Acción desconocida: 400. |

## 4. Arquitectura e integración

En verde, los componentes nuevos; en gris, los existentes que se reutilizan.

```mermaid
flowchart TB
    FE["Frontend (Leisman)<br/>consume la API REST"]
    subgraph API["API Flask - create_app()"]
        direction TB
        subgraph EP["endpoints/"]
            AUTH["AuthenticationResource"]
            PRODR["Products / Categories / Favorites<br/>Resources (existentes)"]
            CARTR["CartResource<br/>CartItemsResource<br/>CartTotalResource"]:::nuevo
            ORDR["OrdersResource<br/>OrderResource"]:::nuevo
        end
        subgraph SV["services/"]
            PSV["Product / Category / Favorite<br/>Service (existentes)"]
            CSV["CartService"]:::nuevo
            OSV["OrderService"]:::nuevo
        end
        subgraph DOM["dominio del modulo (nuevo)"]
            PRI["pricing/<br/>Strategy"]:::nuevo
            CHK["checkout/<br/>Chain of Responsibility"]:::nuevo
            STA["orders/states.py<br/>State"]:::nuevo
            EVT["events/<br/>Observer"]:::nuevo
        end
        subgraph RP["repositories/ (BaseRepository)"]
            PREP["ProductRepository"]
            FREP["FavoriteRepository"]
            CREP["CartRepository"]:::nuevo
            OREP["OrderRepository"]:::nuevo
        end
        STORE[("JsonStore (Singleton)<br/>db.json")]
    end
    FE -- "HTTP + Authorization" --> EP
    CARTR --> CSV
    ORDR --> OSV
    PRODR --> PSV
    CSV --> PRI
    OSV --> CSV
    OSV --> CHK
    OSV --> PRI
    OSV --> STA
    OSV --> EVT
    EVT --> FREP
    CSV --> CREP
    CSV --> PREP
    OSV --> OREP
    PSV --> PREP
    PREP & FREP & CREP & OREP --> STORE
    classDef nuevo fill:#DFF0D8,stroke:#3C763D,color:#1b3d1b
```

### Reglas de integración

1. **No se modifica ningún endpoint existente.** Solo se agregan rutas nuevas en `create_app()`.
2. Los Resources nuevos heredan de `AuthenticatedResource`, así que piden token igual que los demás.
3. Los errores usan las excepciones de `services/exceptions.py`. Se agrega una sola: `ConflictError` (409).
4. El módulo comparte el mismo `JsonStore`, con dos claves nuevas en `db.json`: `carts` y `orders`.
5. Se reutilizan `ProductRepository` (precios y existencia) y `FavoriteRepository` (desde un observador).
6. Para que el frontend pueda llamar la API desde el navegador se habilita **CORS** con `flask-cors`, permitiendo el header `Authorization`.

### Cableado en `create_app()`

Así queda la parte nueva de `app.py`. Es el único lugar donde se decide qué estrategias, qué reglas y qué observadores existen:

```python
# --- modulo de carrito y pedidos ---
cart_repo = CartRepository(store)
order_repo = OrderRepository(store)

pricing = PricingRegistry()
pricing.register(RegularPricing())
pricing.register(PercentageDiscount('PERCENT10', 10))
pricing.register(VolumeDiscount('VOLUME3X2', buy=3, pay=2))
pricing.register(CategoryDiscount('KIDS20', category='kids', percent=20))

checkout_chain = CartNotEmpty()
checkout_chain.set_next(ProductsExist()) \
              .set_next(ValidQuantities(max_per_product=10)) \
              .set_next(MinimumAmount(10.0))

event_bus = OrderEventBus()
event_bus.subscribe('order_created', OrderLogger(app.logger))
event_bus.subscribe('order_created', FavoritesCleaner(favorite_repo))
event_bus.subscribe('order_created', NotificationMock(app.logger))
event_bus.subscribe('order_status_changed', OrderLogger(app.logger))

cart_service = CartService(cart_repo, product_repo, factory, pricing)
order_service = OrderService(order_repo, cart_service, checkout_chain,
                             pricing, event_bus, factory)

api.add_resource(CartResource, '/cart/<int:user_id>',
                 resource_class_kwargs={'cart_service': cart_service})
api.add_resource(CartItemsResource, '/cart/items',
                 resource_class_kwargs={'cart_service': cart_service})
api.add_resource(CartTotalResource, '/cart/<int:user_id>/total',
                 resource_class_kwargs={'cart_service': cart_service})
api.add_resource(PricingResource, '/pricing',
                 resource_class_kwargs={'pricing': pricing})
api.add_resource(OrdersResource, '/orders',
                 resource_class_kwargs={'order_service': order_service})
api.add_resource(OrderResource, '/orders/<int:order_id>',
                 resource_class_kwargs={'order_service': order_service})
```

### Estructura de carpetas

```text
endpoints/cart.py            CartResource, CartItemsResource, CartTotalResource, PricingResource
endpoints/orders.py          OrdersResource, OrderResource
services/cart.py             CartService
services/orders.py           OrderService
services/exceptions.py       + ConflictError
pricing/strategies.py        PricingStrategy y estrategias concretas
pricing/registry.py          PricingRegistry
checkout/validators.py       CheckoutContext, CheckoutValidator y eslabones
orders/states.py             OrderState, estados concretos y get_state()
events/order_events.py       OrderEventBus, OrderObserver y observadores
repositories/cart.py         CartRepository
repositories/orders.py       OrderRepository
models.py                    + CartItem, OrderLine, Order, PriceBreakdown
factory.py                   + create_cart_item, create_order
```

## 5. Modelo de datos

```mermaid
classDiagram
    direction LR
    class BaseRepository {
        +key: str
        +get_all() list
        +get_by_id(id) dict
        +add(entity) dict
        +remove_where(predicate) bool
        #_before_add(entity)
    }
    class CartRepository {
        key = "carts"
        +get_by_user(user_id) list
        +find_item(user_id, product_id) dict
        +update_quantity(user_id, product_id, quantity)
        +remove_item(user_id, product_id) bool
        +clear_user(user_id)
    }
    class OrderRepository {
        key = "orders"
        +get_by_user(user_id) list
        +update(order) dict
    }
    class CartItem {
        <<dataclass>>
        user_id: int
        product_id: int
        quantity: int
    }
    class OrderLine {
        <<dataclass>>
        product_id: int
        name: str
        category: str
        unit_price: float
        quantity: int
    }
    class Order {
        <<dataclass>>
        id: int
        user_id: int
        items: list~OrderLine~
        pricing: str
        subtotal: float
        discount: float
        total: float
        status: str
        created_at: str
    }
    class EntityFactory {
        +create_cart_item(user_id, product_id, quantity) CartItem
        +create_order(user_id, lines, breakdown, pricing, existing) Order
    }
    BaseRepository <|-- CartRepository
    BaseRepository <|-- OrderRepository
    Order *-- OrderLine
    EntityFactory ..> CartItem : crea
    EntityFactory ..> Order : crea
    CartRepository ..> CartItem : guarda como dict
    OrderRepository ..> Order : guarda como dict
```

### Cómo queda `db.json`

El carrito se guarda como **filas planas** (una por usuario y producto), igual que los favoritos. El pedido guarda una **copia** del nombre y precio de cada producto al momento de la compra.

```json
{
  "products": ["..."],
  "categories": ["..."],
  "favorites": ["..."],
  "carts": [
    {"user_id": 7, "product_id": 1, "quantity": 3},
    {"user_id": 7, "product_id": 5, "quantity": 1}
  ],
  "orders": [
    {
      "id": 1,
      "user_id": 7,
      "items": [
        {"product_id": 1, "name": "T-Shirt", "category": "men", "unit_price": 20.99, "quantity": 3}
      ],
      "pricing": "VOLUME3X2",
      "subtotal": 62.97,
      "discount": 20.99,
      "total": 41.98,
      "status": "pending",
      "created_at": "2026-12-10T15:30:00"
    }
  ]
}
```

### Modelos nuevos (`models.py`)

```python
@dataclass
class CartItem:
    user_id: int
    product_id: int
    quantity: int


@dataclass
class OrderLine:
    product_id: int
    name: str
    category: str
    unit_price: float
    quantity: int


@dataclass
class PriceBreakdown:
    pricing: str
    subtotal: float
    discount: float
    total: float


@dataclass
class Order:
    id: int
    user_id: int
    items: list          # lista de OrderLine como dict
    pricing: str
    subtotal: float
    discount: float
    total: float
    status: str
    created_at: str
```

## 6. Patrones de diseño

Para cada patrón: qué problema resuelve aquí, qué alternativa se descartó, su interfaz y cómo aporta a eficiencia, escalabilidad y mantenimiento.

### 6.1 Strategy — políticas de precio

**Problema.** El total depende de la promoción vigente, y las promociones cambian con frecuencia. Si el cálculo vive en el servicio como un `if/elif` por código, cada promoción nueva obliga a modificar y volver a probar `CartService` y `OrderService`.

**Alternativa descartada.** Un `if pricing == 'PERCENT10': ... elif ...` en el servicio. Viola abierto/cerrado y mezcla reglas comerciales con la orquestación.

**Interfaz**

```python
class PricingStrategy(ABC):
    code: str
    description: str

    @abstractmethod
    def calculate(self, lines: list[dict]) -> PriceBreakdown:
        """lines: [{product_id, name, category, unit_price, quantity}]"""


class RegularPricing(PricingStrategy):
    code, description = 'REGULAR', 'Precio normal'
    # descuento 0


class PercentageDiscount(PricingStrategy):
    def __init__(self, code, percent): ...
    # descuento = subtotal * percent / 100


class VolumeDiscount(PricingStrategy):
    def __init__(self, code, buy, pay): ...
    # por linea: unidades gratis = (quantity // buy) * (buy - pay)


class CategoryDiscount(PricingStrategy):
    def __init__(self, code, category, percent): ...
    # descuento solo sobre las lineas de esa categoria


class PricingRegistry:
    def register(self, strategy): ...
    def get(self, code) -> PricingStrategy:   # ValidationError si no existe
    def codes(self) -> list[dict]:            # para GET /pricing
```

Todos los montos se redondean a 2 decimales con `round(x, 2)`. El código se busca sin distinguir mayúsculas.

**Aporte**

- **Mantenimiento:** cada promoción es una clase pequeña con su propia prueba.
- **Escalabilidad:** una promoción nueva es una clase más y una línea `register(...)` en `create_app`.
- **Eficiencia:** el registro es un diccionario, así que buscar la estrategia es O(1).
- **Reutilización:** la misma estrategia sirve para la vista previa del total (carrito) y para el checkout (pedido).

### 6.2 Chain of Responsibility — validación del checkout

**Problema.** Antes de crear un pedido hay varias reglas independientes, y la lista va a crecer (stock, horario, límites por usuario, etc.). Ponerlas todas en `OrderService.checkout()` produce un método largo y difícil de probar.

**Alternativa descartada.** Una lista de funciones de validación sin estructura. Funciona, pero no define un contrato común ni permite que cada regla se pruebe y se documente como unidad.

**Interfaz**

```python
@dataclass
class CheckoutContext:
    user_id: int
    lines: list[dict]          # lineas del carrito con datos del producto
    missing_products: list[int]

    @property
    def subtotal(self): ...


class CheckoutValidator(ABC):
    def __init__(self):
        self._next = None

    def set_next(self, validator):
        self._next = validator
        return validator               # permite encadenar .set_next().set_next()

    def validate(self, context):
        self._check(context)           # lanza una excepcion si la regla falla
        if self._next:
            self._next.validate(context)

    @abstractmethod
    def _check(self, context): ...
```

| Eslabón | Regla | Error |
|---|---|---|
| `CartNotEmpty` | El carrito tiene al menos un ítem | 400 `Cart is empty` |
| `ProductsExist` | Todos los productos del carrito siguen existiendo | 404 `Product not found: <id>` |
| `ValidQuantities(max_per_product)` | Cada cantidad está entre 1 y el máximo | 400 `Invalid quantity for product <id>` |
| `MinimumAmount(minimum)` | El subtotal alcanza el mínimo | 400 `Minimum order amount is <n>` |

**Aporte**

- **Mantenimiento:** cada regla tiene una sola responsabilidad y una prueba propia.
- **Escalabilidad:** una regla nueva es una clase más y un `set_next` en `create_app`, sin tocar el servicio.
- **Eficiencia:** la cadena se corta en el primer error; las reglas baratas van primero.

### 6.3 State — ciclo de vida del pedido

**Problema.** Qué acciones se permiten depende del estado actual. Con `if` anidados en el servicio, cada estado nuevo (por ejemplo, `refunded`) obliga a revisar todas las condiciones.

**Alternativa descartada.** Una tabla de transiciones suelta en el servicio. Es más corta, pero el comportamiento por estado no queda encapsulado y no se puede extender con lógica propia de cada estado.

**Interfaz**

```python
class OrderState(ABC):
    name: str
    transitions: dict[str, str] = {}   # accion -> nombre del estado destino

    def apply(self, action) -> 'OrderState':
        if action not in ACTIONS:
            raise ValidationError(f'Unknown action: {action}')
        if action not in self.transitions:
            raise ConflictError(f'Cannot {action} an order in state {self.name}')
        return get_state(self.transitions[action])


class PendingState(OrderState):
    name = 'pending'
    transitions = {'pay': 'paid', 'cancel': 'cancelled'}

class PaidState(OrderState):
    name = 'paid'
    transitions = {'ship': 'shipped', 'cancel': 'cancelled'}

class ShippedState(OrderState):
    name = 'shipped'
    transitions = {'deliver': 'delivered'}

class DeliveredState(OrderState):
    name = 'delivered'                 # estado final

class CancelledState(OrderState):
    name = 'cancelled'                 # estado final


ACTIONS = {'pay', 'ship', 'deliver', 'cancel'}

def get_state(name) -> OrderState: ...   # busca en un dict nombre -> instancia
```

En `db.json` el estado se guarda como texto (`"status": "paid"`). El servicio lo convierte a objeto con `get_state()` solo cuando necesita cambiarlo.

**Aporte**

- **Mantenimiento:** las reglas de cada estado están en su clase; el servicio no tiene condicionales de estado.
- **Escalabilidad:** un estado nuevo es una clase más y una entrada en el diccionario.
- **Eficiencia:** los estados no guardan datos, así que basta una instancia de cada uno, compartida.

### 6.4 Observer — reacciones al pedido

**Problema.** Al crear un pedido deben pasar varias cosas que no son responsabilidad del checkout: registrar en el log, quitar de favoritos lo comprado, notificar al cliente. Si `OrderService` las llama directamente, queda acoplado a `FavoriteRepository`, al logger y a cualquier integración futura.

**Alternativa descartada.** Llamar cada acción dentro de `checkout()`. Cada reacción nueva modifica el método más crítico del módulo.

**Interfaz**

```python
class OrderObserver(ABC):
    @abstractmethod
    def update(self, event: str, order: dict): ...


class OrderEventBus:
    def __init__(self):
        self._observers = defaultdict(list)    # evento -> observadores

    def subscribe(self, event, observer): ...
    def publish(self, event, order): ...       # llama update() en orden de suscripcion


class OrderLogger(OrderObserver): ...        # app.logger.info(...)
class FavoritesCleaner(OrderObserver): ...   # usa FavoriteRepository.remove_by_user_and_product
class NotificationMock(OrderObserver): ...   # simula el correo con un log
```

Eventos: `order_created` (checkout) y `order_status_changed` (PATCH). Los observadores se ejecutan de forma síncrona. Si uno falla, el error se registra y no se revierte el pedido: las reacciones son secundarias.

**Aporte**

- **Mantenimiento:** `OrderService` solo conoce al bus, no a quién escucha.
- **Escalabilidad:** una reacción nueva (por ejemplo, un webhook) es un observador y un `subscribe`.
- **Reutilización:** el mismo bus sirve para cualquier evento futuro del pedido.

### 6.5 Patrones existentes que se extienden

| Patrón existente | Extensión |
|---|---|
| Repository + Template Method (`BaseRepository`) | `CartRepository` y `OrderRepository` heredan el flujo `add` / `remove_where`. `CartRepository._before_add` rechaza cantidades no positivas. |
| Factory Method (`EntityFactory`) | `create_cart_item()` y `create_order()`. El id del pedido usa el mismo `max(id) + 1`; `created_at` se asigna aquí. |
| Facade / Service Layer | `CartService` y `OrderService` son las únicas puertas del módulo para los Resources. |
| Decorator (`@require_auth` / `AuthenticatedResource`) | Los Resources nuevos heredan la autenticación sin repetir código. |
| App Factory + DI | Todo se cablea en `create_app()`, lo que permite probar con dependencias falsas. |

## 7. Diagrama de clases

```mermaid
classDiagram
    direction TB
    class CartService {
        -cart_repo: CartRepository
        -product_repo: ProductRepository
        -factory: EntityFactory
        -pricing: PricingRegistry
        +get_cart(user_id) dict
        +add_item(user_id, product_id, quantity) dict
        +remove_item(user_id, product_id)
        +get_total(user_id, pricing_code) dict
        +get_lines(user_id) list
        +clear(user_id)
    }
    class OrderService {
        -order_repo: OrderRepository
        -cart_service: CartService
        -validator: CheckoutValidator
        -pricing: PricingRegistry
        -event_bus: OrderEventBus
        -factory: EntityFactory
        +checkout(user_id, pricing_code) dict
        +list_by_user(user_id) list
        +get_by_id(order_id) dict
        +change_status(order_id, action) dict
    }
    class PricingStrategy {
        <<abstract>>
        +code: str
        +calculate(lines) PriceBreakdown
    }
    class RegularPricing
    class PercentageDiscount {
        -percent: float
    }
    class VolumeDiscount {
        -buy: int
        -pay: int
    }
    class CategoryDiscount {
        -category: str
        -percent: float
    }
    class PricingRegistry {
        -_strategies: dict
        +register(strategy)
        +get(code) PricingStrategy
        +codes() list
    }
    class CheckoutValidator {
        <<abstract>>
        -_next: CheckoutValidator
        +set_next(validator) CheckoutValidator
        +validate(context)
        #_check(context)*
    }
    class CartNotEmpty
    class ProductsExist
    class ValidQuantities
    class MinimumAmount
    class OrderState {
        <<abstract>>
        +name: str
        +transitions: dict
        +apply(action) OrderState
    }
    class PendingState
    class PaidState
    class ShippedState
    class DeliveredState
    class CancelledState
    class OrderEventBus {
        -_observers: dict
        +subscribe(event, observer)
        +publish(event, order)
    }
    class OrderObserver {
        <<interface>>
        +update(event, order)
    }
    class OrderLogger
    class FavoritesCleaner {
        -favorite_repo: FavoriteRepository
    }
    class NotificationMock

    OrderService --> CartService
    OrderService --> CheckoutValidator
    OrderService --> PricingRegistry
    OrderService --> OrderState
    OrderService --> OrderEventBus
    CartService --> PricingRegistry
    PricingRegistry o-- PricingStrategy
    PricingStrategy <|-- RegularPricing
    PricingStrategy <|-- PercentageDiscount
    PricingStrategy <|-- VolumeDiscount
    PricingStrategy <|-- CategoryDiscount
    CheckoutValidator --> CheckoutValidator : _next
    CheckoutValidator <|-- CartNotEmpty
    CheckoutValidator <|-- ProductsExist
    CheckoutValidator <|-- ValidQuantities
    CheckoutValidator <|-- MinimumAmount
    OrderState <|-- PendingState
    OrderState <|-- PaidState
    OrderState <|-- ShippedState
    OrderState <|-- DeliveredState
    OrderState <|-- CancelledState
    OrderEventBus o-- OrderObserver
    OrderObserver <|.. OrderLogger
    OrderObserver <|.. FavoritesCleaner
    OrderObserver <|.. NotificationMock
```

## 8. Flujos y estados

### 8.1 Checkout (`POST /orders`)

```mermaid
sequenceDiagram
    autonumber
    actor U as Frontend
    participant R as OrdersResource
    participant A as @require_auth
    participant O as OrderService
    participant C as CartService
    participant V as Cadena de validadores
    participant P as PricingRegistry
    participant F as EntityFactory
    participant OR as OrderRepository
    participant B as OrderEventBus
    U->>R: POST /orders {user_id, pricing}
    R->>A: valida token
    A-->>R: ok
    R->>O: checkout(user_id, pricing)
    O->>C: get_lines(user_id)
    C-->>O: lineas con precio actual
    O->>V: validate(context)
    Note over V: CartNotEmpty -> ProductsExist -><br/>ValidQuantities -> MinimumAmount
    alt alguna regla falla
        V-->>O: ValidationError / NotFoundError
        O-->>R: excepcion
        R-->>U: 400 o 404 {message}
    else todas pasan
        O->>P: get(pricing).calculate(lines)
        P-->>O: PriceBreakdown
        O->>F: create_order(...) estado pending
        F-->>O: Order
        O->>OR: add(asdict(order))
        O->>C: clear(user_id)
        O->>B: publish("order_created", order)
        B-->>B: OrderLogger, FavoritesCleaner, NotificationMock
        O-->>R: order
        R-->>U: 201 {message, order}
    end
```

### 8.2 Cambio de estado (`PATCH /orders/{id}`)

```mermaid
sequenceDiagram
    autonumber
    actor U as Frontend
    participant R as OrderResource
    participant O as OrderService
    participant S as OrderState
    participant OR as OrderRepository
    participant B as OrderEventBus
    U->>R: PATCH /orders/12 {action: "ship"}
    R->>O: change_status(12, "ship")
    O->>OR: get_by_id(12)
    OR-->>O: order (status paid)
    O->>S: get_state("paid").apply("ship")
    alt transicion permitida
        S-->>O: ShippedState
        O->>OR: update(order con status shipped)
        O->>B: publish("order_status_changed", order)
        R-->>U: 200 {message, order}
    else transicion invalida
        S-->>O: ConflictError
        R-->>U: 409 {message}
    end
```

### 8.3 Estados del pedido

```mermaid
stateDiagram-v2
    [*] --> pending : POST /orders
    pending --> paid : pay
    pending --> cancelled : cancel
    paid --> shipped : ship
    paid --> cancelled : cancel
    shipped --> delivered : deliver
    delivered --> [*]
    cancelled --> [*]
    note right of shipped
        Cualquier accion que no aparezca
        en una flecha responde 409 Conflict
    end note
```

## 9. Contrato de la API

El contrato completo está en [`openapi.yaml`](openapi.yaml) (OpenAPI 3.0, validado). Se puede abrir en [editor.swagger.io](https://editor.swagger.io) para ver y probar los endpoints. **Es el acuerdo entre frontend y backend:** si algo cambia, se cambia primero en el contrato.

| Método | Ruta | Respuesta OK | Errores |
|---|---|---|---|
| GET | `/cart/{user_id}` | 200 `Cart` | 401 |
| POST | `/cart/items` | 201 `{message, cart}` | 400, 401, 404 |
| DELETE | `/cart/items` | 200 `{message, cart}` | 400, 401, 404 |
| GET | `/cart/{user_id}/total?pricing=` | 200 `PriceBreakdown` | 400, 401 |
| GET | `/pricing` | 200 `[{code, description}]` | 401 |
| POST | `/orders` | 201 `{message, order}` | 400, 401, 404 |
| GET | `/orders?user_id=` | 200 `[Order]` | 400, 401 |
| GET | `/orders/{order_id}` | 200 `Order` | 401, 404 |
| PATCH | `/orders/{order_id}` | 200 `{message, order}` | 400, 401, 404, 409 |

Todos los errores tienen la forma `{"message": "..."}`, igual que el resto de la API.

## 10. Arquitectura del frontend

El frontend se construye con **React + Vite** en la carpeta `frontend/` del mismo repositorio, para que su historial de commits quede junto al del backend. Se mantiene deliberadamente sencillo: cinco pantallas, sin librerías de estado global. El peso de la actividad está en el módulo de backend.

```mermaid
flowchart LR
    subgraph FE["frontend/ (React + Vite)"]
        direction TB
        PG["pages/<br/>Login, Catalogo, Carrito,<br/>Checkout, MisPedidos"]
        CMP["components/<br/>ProductCard, CartLine,<br/>OrderActions, PricingSelect"]
        HK["hooks/<br/>useCart, useOrders, useProducts"]
        CTX["context/<br/>AuthContext, CartContext<br/>(Provider)"]
        API["api/<br/>client.js + cartApi, ordersApi...<br/>(Facade / Adapter)"]
        PG --> CMP
        PG --> HK
        CMP --> HK
        HK --> CTX
        HK --> API
        CTX --> API
    end
    API -- "fetch + Authorization<br/>JSON" --> BE["API Flask<br/>(CORS habilitado)"]
    OA[["openapi.yaml<br/>contrato"]] -. "define" .-> API
    OA -. "define" .-> BE
    classDef nuevo fill:#DFF0D8,stroke:#3C763D,color:#1b3d1b
    class PG,CMP,HK,CTX,API nuevo
```

### Estructura de carpetas

```text
frontend/
  package.json, vite.config.js, .env.example   VITE_API_URL=http://127.0.0.1:5000
  src/
    api/
      client.js        request(): base URL, JSON, header Authorization, errores {message}
      authApi.js       login()
      productsApi.js   list(), listByCategory()
      cartApi.js       getCart(), addItem(), removeItem(), getTotal(), listPricing()
      ordersApi.js     checkout(), listByUser(), getById(), changeStatus()
    context/
      AuthContext.jsx  token y user_id; login() y logout()
      CartContext.jsx  carrito actual compartido entre Catalogo y Carrito
    hooks/
      useProducts.js, useCart.js, useOrders.js
    components/
      ProductCard.jsx, CartLine.jsx, PricingSelect.jsx, OrderActions.jsx, ErrorMessage.jsx
    pages/
      LoginPage.jsx, CatalogPage.jsx, CartPage.jsx, CheckoutPage.jsx, OrdersPage.jsx
    domain/
      orderStates.js   acciones permitidas por estado (espejo del diagrama 8.3)
    App.jsx, main.jsx  rutas con react-router-dom; rutas privadas si no hay token
```

### Patrones en el frontend

| Patrón | Dónde | Qué aporta |
|---|---|---|
| **Facade / Adapter** | `api/client.js` y los módulos `*Api.js` | Los componentes nunca usan `fetch` ni conocen el token o las URLs. Si la API cambia, se ajusta solo esta capa. |
| **Provider** (Context) | `AuthContext`, `CartContext` | Sesión y carrito disponibles en cualquier pantalla sin pasar props por todos los niveles. |
| **Custom hooks** | `useCart`, `useOrders`, `useProducts` | Separan la lógica (carga, errores, estado) de la vista; los componentes quedan solo de presentación. |
| **Container / Presentational** | `pages/` frente a `components/` | Las páginas orquestan datos; los componentes solo reciben props y son reutilizables. |
| **Espejo del State del backend** | `domain/orderStates.js` | `OrderActions` muestra solo los botones de las transiciones válidas para el estado actual. |

```js
// domain/orderStates.js: misma tabla que orders/states.py en el backend
export const ORDER_ACTIONS = {
  pending: ['pay', 'cancel'],
  paid: ['ship', 'cancel'],
  shipped: ['deliver'],
  delivered: [],
  cancelled: [],
};
```

```js
// api/client.js: unico punto que habla HTTP con la API
const BASE_URL = import.meta.env.VITE_API_URL;

export async function request(path, { method = 'GET', body, token } = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...(token && { Authorization: token }),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(data.message ?? 'Error inesperado', res.status);
  return data;
}
```

### Reglas para el frontend

1. Toda llamada a la API pasa por `api/`. Ningún componente usa `fetch` directamente.
2. Los errores se muestran con el `message` que devuelve la API (400, 404, 409); un 401 cierra la sesión y lleva al login.
3. El token se guarda en `sessionStorage` (se borra al cerrar la pestaña). Es aceptable porque el token es de práctica.
4. Mientras el backend del módulo no esté listo, los ejemplos del `openapi.yaml` sirven como datos simulados.
5. Pruebas del frontend (opcional, si alcanza el tiempo): Vitest + React Testing Library para `OrderActions` y `client.js`.

## 11. Decisiones de diseño

| # | Decisión | Alternativas | Justificación |
|---|---|---|---|
| D1 | Carrito como filas planas `{user_id, product_id, quantity}` | Un documento por usuario con lista de ítems | Reutiliza `BaseRepository.remove_where` tal cual, igual que favoritos. |
| D2 | El pedido guarda copia de nombre y precio | Guardar solo `product_id` | Si el precio cambia después, el pedido histórico no debe cambiar. |
| D3 | Estado guardado como texto, objeto solo al cambiarlo | Serializar el objeto estado | JSON legible y compatible con el frontend; `get_state()` hace la conversión. |
| D4 | `ConflictError` 409 para transiciones inválidas | 400 | La petición es válida, pero choca con el estado actual del recurso. |
| D5 | Eventos síncronos y sin revertir el pedido si un observador falla | Cola asíncrona | Suficiente para el alcance; un fallo secundario no debe perder una compra. |
| D6 | Estrategias, cadena y observadores se arman en `create_app()` | Que cada servicio los construya | Mantiene la inyección de dependencias existente y permite probar con dobles. |
| D7 | `user_id` en el request | Sacarlo del token | El token actual es estático y no identifica usuarios; es la misma convención de favoritos. |
| D8 | Habilitar CORS | Servir el frontend desde Flask | El frontend se desarrolla aparte y llama la API desde el navegador. |
| D9 | `GET /pricing` | Códigos fijos en el frontend | El frontend no se desactualiza cuando se agrega una promoción. |
| D10 | Frontend con React + Vite en `frontend/` del mismo repo | Plantillas de Flask (Jinja); repositorio separado | Separa interfaz y API como en un proyecto real; Vite arranca rápido; mismo repo para que los commits de todo el equipo queden juntos. Implica habilitar CORS (D8). |

## 12. Guía para cada rol

### Santiago — backend

Orden de implementación sugerido (cada punto es un commit o un PR pequeño):

1. `models.py`, `factory.py` y `ConflictError`.
2. `CartRepository` y `OrderRepository`.
3. `pricing/` (estrategias y registro).
4. `CartService` y los endpoints de carrito, incluido `/pricing`.
5. `checkout/validators.py`.
6. `orders/states.py`.
7. `events/order_events.py`.
8. `OrderService`, endpoints de pedidos y cableado final en `create_app()`, con CORS para el origen de Vite (`http://localhost:5173`).

### Julio — testing

Las pruebas siguen el estilo actual: unitarias con repositorios falsos (como `tests/test_services.py`) e integración con el fixture `client` de `tests/conftest.py`.

| Área | Casos mínimos |
|---|---|
| Estrategias | REGULAR sin descuento; PERCENT10; VOLUME3X2 con cantidades 1, 2, 3, 4 y 6; KIDS20 con y sin productos kids; código desconocido (400); redondeo a 2 decimales |
| Cadena | Cada eslabón por separado; la cadena se detiene en el primer error; el orden de `create_app` es el esperado |
| Estados | Las 5 transiciones válidas; al menos una inválida por estado (409); acción desconocida (400); estados finales sin salida |
| Observer | Todos los suscriptores reciben el evento; `FavoritesCleaner` borra solo lo comprado; un observador que falla no rompe el checkout |
| Integración carrito | HU-01 a HU-04 completas, incluidos 401, 404 y 400 |
| Integración pedidos | Flujo completo login → carrito → total → checkout → pagar → enviar → entregar; cancelar un pedido enviado (409); carrito vacío tras el checkout; favorito eliminado |
| Regresión | Las 35 pruebas actuales pasan sin cambios |

Además, un workflow de GitHub Actions que corra `pytest -v` en cada push y PR, y un `requirements.txt` (Flask, Flask-RESTful, flask-cors, pytest).

### Leisman — frontend

Pantallas sugeridas y los endpoints que usa cada una:

| Pantalla | Endpoints |
|---|---|
| Login | `POST /auth`; guardar el token y enviarlo en `Authorization` |
| Catálogo | `GET /products`, `GET /products?category=`, `POST /cart/items` |
| Carrito | `GET /cart/{user_id}`, `DELETE /cart/items`, `GET /pricing`, `GET /cart/{user_id}/total?pricing=` |
| Checkout | `POST /orders`; mostrar el `message` de los errores 400 y 404 |
| Mis pedidos | `GET /orders?user_id=`, `GET /orders/{id}`; botones de acción según el estado (ver diagrama 8.3) |

La arquitectura, los patrones y las reglas del frontend están en la [sección 10](#10-arquitectura-del-frontend). Mientras el backend no esté listo, se puede trabajar con los ejemplos del `openapi.yaml` como datos de prueba.

## 13. Riesgos y hallazgos

| Hallazgo | Impacto | Recomendación |
|---|---|---|
| `@require_auth` usa un `auth_service` creado a nivel de módulo en `authentication.py`, distinto del que inyecta `create_app` | La inyección de dependencias no es completa; un validador distinto en pruebas no afectaría a los endpoints | Pasar el servicio al decorador o leerlo de `current_app` |
| No hay `requirements.txt` ni CI | Instalación manual y sin evidencia automática de pruebas | Agregarlos en el sprint 1 |
| `README.md` sigue siendo el original | No describe la arquitectura ni cómo correr pruebas | Actualizarlo al cierre |
| Los enlaces de `REFLECTION.md` apuntan a `santidev21/patterns-course-api` | Las referencias a commits no llevan al repositorio del equipo | Actualizarlos |
| Todos los commits actuales son de un solo autor | La actividad pide evidencia del aporte de cada integrante | Una rama por persona y PR revisado por otro integrante |
| `JsonStore` escribe el archivo completo en cada cambio | Con muchos pedidos, cada escritura es más lenta | Aceptable para el alcance; documentarlo como límite conocido |
