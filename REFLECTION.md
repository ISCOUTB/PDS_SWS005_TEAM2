# REFLECTION.md — Actividad 2: Refactorización con patrones de diseño

**Curso:** Patrones de Diseño — UTB
**Actividad:** Hacia un código más legible y mantenible en el tiempo
**Repositorio:** https://github.com/santidev21/patterns-course-api

Nota: para este trabajo usé herramientas de IA como apoyo, sobre todo para
armar las tablas y los diagramas de este informe y en parte de la
implementación del código, para agilizar el proceso. El análisis de los
problemas y las decisiones de diseño las trabajé yo.

---

## 1. El proyecto

Es una API REST de una tienda hecha con Flask y Flask-RESTful: productos,
categorías, favoritos y un login que devuelve un token falso. Los datos se
guardan en un archivo `db.json`. El código original está en el commit inicial
(tag `v1.0-original`) y el refactor está en la rama `refactor`.

Según el README original, los endpoints son: `POST /auth`, `GET/POST /products`,
`GET/POST/DELETE /categories` y (sin documentar) `GET/POST/DELETE /favorites`.

## 2. Bugs encontrados en el código original

Los descubrí ejecutando la app y probando endpoint por endpoint con Postman
(las capturas están en la sección 6). Como el paso 5 de la actividad pide
asegurar que el software siga funcionando después de cada cambio, escribí tests
de caracterización: al inicio 15 tests pasaban y 9 quedaban marcados con
`xfail` (uno por bug). Al final los 9 bugs quedaron arreglados y los xfail se
convirtieron en tests normales.

| # | Bug | Dónde | Qué pasaba y cómo quedó |
|---|-----|-------|--------------------------|
| ~~1~~ | El login devuelve un token que no sirve | `endpoints/auth.py:10` | `/auth` entregaba `abcd12345` pero `is_valid_token` validaba `abcd1234` → todo daba 401. **Arreglado:** ambos usan la misma constante `config.AUTH_TOKEN` |
| ~~2~~ | `POST /products` no pide token | `endpoints/products.py:42` | Era el único método sin validar auth. **Arreglado:** todos los recursos heredan de `AuthenticatedResource`, que aplica `@require_auth` a todos los métodos |
| ~~3~~ | Favoritos roto por dos lados | `endpoints/favorites.py:12,69` | Conectaba a `favorites.json` que no existe, `add_favorite` fallaba en silencio y `DELETE` llamaba a `save_favorites()` que no existía → 500. **Arreglado:** ahora usa el mismo `db.json` y el borrado pasa por `remove_by_user_and_product` del repositorio |
| ~~4~~ | IDs duplicados | `db.json` (productos 21 y 23 repetidos) | Los IDs se calculaban con `len() + 1`. **Arreglado:** limpié los duplicados del json (quedaron 1..24) y el Factory genera con `max(id) + 1` |
| ~~5~~ | La validación de categoría duplicada no sirve | `endpoints/categories.py:50` | Comparaba un string contra una lista de dicts → nunca era `True`. **Arreglado:** la regla vive en `CategoryService` y compara nombre contra nombre sin importar mayúsculas |
| ~~6~~ | `DELETE /categories` funcionaba de milagro | `endpoints/categories.py:72,85` | Había un `parse_args()` muerto antes del `add_argument` y el filtro comparaba `cat["name"]` contra un dict. Funcionaba solo porque `remove_category` sí escribía el archivo bien. **Arreglado:** `reqparse` desapareció del todo y el repositorio compara correctamente en `remove_by_name` |
| ~~7~~ | `POST/DELETE /categories/<id>` da 500 | `endpoints/categories.py:34,65` | Los métodos no recibían `category_id` → `TypeError`. **Arreglado:** la ruta con id ahora tiene su propio recurso con solo GET, así que los demás métodos responden 405 |
| ~~8~~ | `GET /products` prioriza mal | `endpoints/products.py:30` | El filtro `?category=` le ganaba al id. **Arreglado:** ahora el id de la ruta se revisa primero |
| ~~9~~ | `POST /auth` sin body da error feo | `endpoints/auth.py:6` | `request.json.get(...)` reventaba si no llegaba JSON → Flask respondía 415 en HTML. **Arreglado:** se valida la entrada y responde 400 en JSON |

## 3. Code smells y problemas de diseño

| Smell | Dónde | Por qué es un problema | Solución aplicada |
|-------|-------|------------------------|---------------------|
| Código duplicado (validación de token 8 veces, `is_valid_token` en 3 archivos) | `endpoints/*.py` | Cualquier cambio de auth hay que hacerlo en 8 sitios | Decorator (`@require_auth`) + Strategy |
| God class / CRUD duplicado | `utils/database_connection.py` | Una sola clase mezclaba conexión y acceso a datos de 3 entidades, con `get_/add_` casi idénticos | Repository + Template Method |
| SRP violado en los Resources | `endpoints/*.py` | Cada Resource mezclaba HTTP, validación, reglas de negocio y persistencia | Service Layer (Facade) |
| Acoplamiento alto + rendimiento | `endpoints/*.py` | Flask-RESTful crea el Resource por request y cada uno abría y releía `db.json` completo | Singleton para el almacen |
| Magic strings | token, credenciales y ruta hardcodeados | Cambiar algo implicaba buscar por todo el código | `config.py` centralizado |
| Manejo de errores pobre | `utils/database_connection.py` | `print()` y fallos silenciosos en vez de excepciones o logging | Excepciones propias (HTTPException) + logging |
| Código muerto | `app.py:11-13`, imports sin usar, `print("*****")`, `db_bck.json` | Ruido que confunde | Limpieza |
| Inconsistencias | `mensaje` vs `message`, typos (`acces`, `wrond`) | API poco profesional | Contrato de respuesta uniforme (`message`) |
| Sin validaciones de negocio | precio negativo, categoría inexistente al crear producto, favorito de producto inexistente | Datos basura | Reglas en el Service Layer |
| Sin tests | raíz | No se podía garantizar que siguiera funcionando | Tests de caracterización + tests unitarios |
| `reqparse` deprecado | `endpoints/*.py` | Flask-RESTful lo marca deprecado y causaba el bug 6 | `request.get_json()` + validación en services |

## 4. Métricas antes y después

| Herramienta | Antes (código original) | Después (refactorizado) |
|-------------|-------------------------|--------------------------|
| Tests | 15 pasan, 9 xfail (bugs) | **35 pasan, 0 xfail** (9 de bugs + reglas por API + unitarios de services) |
| pylint | 6.27/10 | **8.00/10** |
| radon (complejidad ciclomática) | Promedio A (3.24) en 29 bloques | **Promedio A (1.86)** en 83 bloques (más clases, pero cada una mucho más simple) |
| radon (maintainability index) | A en todos los módulos | A en todos los módulos |

El MI y la complejidad salían bien desde el inicio porque los archivos eran
chicos; el problema de verdad estaba en la duplicación (pylint lo marcaba) y en
los bugs. Después del refactor el pylint subió a 8.00, la complejidad promedio
bajó casi a la mitad y los 9 bugs quedaron cubiertos por tests que pasan.

## 5. Plan de trabajo

1. Entorno: `.gitignore` y venv (hecho)
2. Tests de caracterización con los bugs marcados como `xfail` (hecho)
3. Inventario inicial (este documento) (hecho)
4. Limpieza: código muerto + `config.py` + fix del token (hecho)
5. Capa de datos: Singleton + Repository + Template Method (hecho)
6. Modelos + Factory (IDs con `max() + 1`) (hecho)
7. Auth: Strategy + Decorator (hecho)
8. Service Layer con reglas de negocio (hecho)
9. Resources delgados + App Factory + inyección de dependencias (hecho)
10. Manejo de errores y logging (hecho)
11. Tests finales (quitar los xfail) (hecho)
12. Diagramas, métricas después, decisiones → este documento (hecho)
13. Revisión con un compañero (PR en GitHub) (pendiente)
14. Reflexión final (hecho)

## 6. Capturas de pantalla

### Antes (código original, rama `main`)

Las tomé con Postman corriendo el código original. Están en `capturas/antes/`.

![POST /auth con credenciales correctas responde 200 y entrega el token abcd12345](capturas/antes/01-login.png)

![Bug 1: ese mismo token, usado en GET /products, responde 401](capturas/antes/02-products-token-login.png)

![Bug 2: POST /products sin header Authorization crea el producto igual (201)](capturas/antes/03-crear-producto-sin-token.png)

![Bug 3: DELETE /favorites revienta con 500](capturas/antes/04-borrar-favorito.png)

![Bug 5: crear la categoria "men" que ya existe responde 201 en vez de rechazarla](capturas/antes/05-categoria-duplicada.png)

![Bug 7: POST a /categories/1 revienta con 500](capturas/antes/06-post-categoria-id.png)

![Bug 8: GET /products/1?category=women devuelve la lista de women e ignora el id 1](capturas/antes/07-filtro-vs-id.png)

### Después (refactorizado)

Las mismas 7 peticiones contra el código refactorizado. Están en `capturas/despues/`.

![El login responde 200 y su token ahora sirve](capturas/despues/01-login.png)

![Bug 1 arreglado: GET /products con el token del login responde 200](capturas/despues/02-products-token-login.png)

![Bug 2 arreglado: POST /products sin header Authorization responde 401](capturas/despues/03-crear-producto-sin-token.png)

![Bug 3 arreglado: DELETE /favorites responde 200](capturas/despues/04-borrar-favorito.png)

![Bug 5 arreglado: la categoria duplicada responde 400](capturas/despues/05-categoria-duplicada.png)

![Bug 7 arreglado: POST a /categories/1 responde 405](capturas/despues/06-post-categoria-id.png)

![Bug 8 arreglado: GET /products/1?category=women devuelve el producto 1](capturas/despues/07-filtro-vs-id.png)

## 7. Supuestos y decisiones de diseño

- [x] **Se mantiene JSON como almacenamiento.** El proyecto ya venía con todo en
  `db.json` y los problemas a resolver no tenían que ver con la base de datos.
  De todos modos el Adapter quedó implícito en `JsonStore`: si algún día se
  cambia a SQLite solo se reemplaza ese archivo y los repositorios ni se enteran.
- [x] **Se respeta el contrato de la API salvo los fixes**, con estas
  excepciones justificadas:
  - la clave de las respuestas se unificó en `message` (antes había `mensaje` y `message` mezclados);
  - `POST/DELETE /categories/<id>` ahora responden 405 en vez de 500;
  - se agregaron validaciones nuevas: precio mayor a 0, la categoría debe existir al crear un producto y el producto debe existir al agregar favorito;
  - el token válido es el que entrega `/auth` (antes el login y la validación no coincidían).
- [x] **El token sigue siendo falso**, pero ahora está centralizado en
  `config.py` (se puede cambiar con variables de entorno). Si más adelante se
  necesita algo real, la Strategy de validación permite enchufar JWT sin tocar
  los endpoints.
- [x] **`reqparse` se eliminó** (deprecado) → `request.get_json()` y validación
  en los services.
- [x] **`db_bck.json` se borró.** Git ya hace de respaldo, y un backup suelto
  dentro del repo solo invita a usar la versión vieja por error.
- [x] **Por qué no usé más patrones.** Observer y Chain of Responsibility no
  aplican acá: no hay eventos que observar ni cadenas de validación largas.
  Meterlos a la fuerza empeoraría la legibilidad, que es justo lo que se quería
  mejorar. Preferí pocos patrones bien aplicados: Singleton, Factory Method,
  Strategy, Decorator, Repository, Template Method, Facade (Service Layer) y
  App Factory con inyección de dependencias.

## 8. Problema → patrón → commit

Cada patrón quedó en un commit propio para que se pueda ver la evolución:

| Problema | Patrón (tipo) | Dónde vive | Commit |
|----------|---------------|------------|--------|
| BD releída por cada request, una instancia por recurso | Singleton (creacional) | `utils/json_store.py` | [`57b260c`](https://github.com/santidev21/patterns-course-api/commit/57b260c) |
| God class con CRUD duplicado por entidad | Repository + Template Method (estructural/comportamiento) | `repositories/` | [`57b260c`](https://github.com/santidev21/patterns-course-api/commit/57b260c) |
| IDs duplicados con `len() + 1` | Factory Method (creacional) | `factory.py` | [`5ed53fd`](https://github.com/santidev21/patterns-course-api/commit/5ed53fd) |
| Validación de token repetida 8 veces y olvidada en POST | Decorator (estructural) | `authentication.py` (`@require_auth`) | [`ac6f466`](https://github.com/santidev21/patterns-course-api/commit/ac6f466) |
| Endpoints acoplados al tipo de token | Strategy (comportamiento) | `authentication.py` (`TokenValidator`) | [`ac6f466`](https://github.com/santidev21/patterns-course-api/commit/ac6f466) |
| Reglas de negocio metidas en los Resources | Facade / Service Layer (estructural) | `services/` | [`aeb55d7`](https://github.com/santidev21/patterns-course-api/commit/aeb55d7) |
| Cada recurso armaba sus propias dependencias | App Factory + Inyección de dependencias (creacional) | `app.py` (`create_app`) | [`d39bc54`](https://github.com/santidev21/patterns-course-api/commit/d39bc54) |
| Errores sin control (prints, fallos silenciosos) | Excepciones propias como HTTPException + logging | `services/exceptions.py` | [`2e64b32`](https://github.com/santidev21/patterns-course-api/commit/2e64b32) |

## 9. Diagramas de clases

### Antes (código original)

Cada recurso creaba su propia `DatabaseConnection`, releía `db.json` completo
en cada request, y la clase mezclaba conexión con datos de las 3 entidades:

```mermaid
classDiagram
    class AuthenticationResource
    class ProductsResource
    class CategoriesResource
    class FavoritesResource
    class DatabaseConnection
    ProductsResource ..> DatabaseConnection : crea una por request, relee db.json
    CategoriesResource ..> DatabaseConnection : idem
    FavoritesResource ..> DatabaseConnection : idem (apuntaba a favorites.json)
```

### Después (refactorizado)

Un solo `JsonStore` compartido, repositorios por entidad que heredan de
`BaseRepository`, reglas en los services y recursos que solo manejan HTTP:

```mermaid
classDiagram
    class AuthenticatedResource
    class ProductsResource
    class CategoriesResource
    class CategoryResource
    class FavoritesResource
    class AuthenticationResource
    class ProductService
    class CategoryService
    class FavoriteService
    class BaseRepository
    class ProductRepository
    class CategoryRepository
    class FavoriteRepository
    class JsonStore
    class EntityFactory
    class AuthService

    AuthenticatedResource <|-- ProductsResource
    AuthenticatedResource <|-- CategoriesResource
    AuthenticatedResource <|-- CategoryResource
    AuthenticatedResource <|-- FavoritesResource

    ProductsResource --> ProductService
    CategoriesResource --> CategoryService
    CategoryResource --> CategoryService
    FavoritesResource --> FavoriteService
    AuthenticationResource --> AuthService

    ProductService --> ProductRepository
    ProductService --> CategoryRepository
    ProductService --> EntityFactory
    CategoryService --> CategoryRepository
    CategoryService --> EntityFactory
    FavoriteService --> FavoriteRepository
    FavoriteService --> ProductRepository
    FavoriteService --> EntityFactory

    BaseRepository <|-- ProductRepository
    BaseRepository <|-- CategoryRepository
    BaseRepository <|-- FavoriteRepository

    ProductRepository --> JsonStore
    CategoryRepository --> JsonStore
    FavoriteRepository --> JsonStore
```

## 10. Reflexión final

Lo más fácil fue encontrar los problemas. Con la app corriendo y Postman fue
cuestión de minutos: el login entregaba un token que después daba 401 en todos
lados, el DELETE de favoritos reventaba con AttributeError y las categorías se
podían duplicar sin freno. Lo que me ordenó el trabajo fueron los tests de
caracterización: un test por endpoint que documentara cómo funcionaba todo hoy
(aunque estuviera mal) y cada bug marcado con xfail. Así, cada vez que tocaba
algo corría pytest y sabía al toque si había roto algo o si había arreglado el
bug que tocaba.

Lo que más me costó fue la capa de datos. El Singleton sonaba fácil en la
teoría, pero probarlo es otra cosa, porque un singleton con estado es justo lo
que no quieres en los tests: al final reinicié la instancia en el fixture para
que cada test trabajara con su propia copia de db.json. También sufrí con el
manejo de errores: registré un error handler en Flask y no hacía nada, y después
de darle vueltas entendí que flask-restful intercepta las excepciones de sus
endpoints y a las que no son HTTPException les pone un 500 genérico. La
solución (que mis excepciones hereden de HTTPException) no estaba en los
ejemplos que había visto y me tocó descubrirla probando.

Los patrones que más me sirvieron fueron el Repository con Template Method y el
Decorator. El primero acabó con la God class: de una clase con get_/add_
copiados para tres entidades pasé a un BaseRepository con el flujo común y tres
subclases de pocas líneas. El segundo borró de una los 8 bloques de validación
de token repetidos y de paso tapó el hueco del POST /products, que ni siquiera
pedía token. El que más me sorprendió fue la inyección de dependencias: pensé
que era un cambio cosmético, pero gracias a eso pude probar los services con
repos falsos, algo imposible con el código original.

También me gustó ver los números al final: pylint pasó de 6.27 a 8.00 y la
complejidad promedio bajó de 3.24 a 1.86.

Si lo hiciera de nuevo, iría anotando las decisiones de diseño a medida que las
tomo, porque al redactar el informe tuve que reconstruir el porqué de varias
cosas. Y escribiría los tests unitarios de los services desde el primer commit
de patrones, no al final.
