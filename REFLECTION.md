# REFLECTION.md — Actividad 2: Refactorización con patrones de diseño

**Curso:** Patrones de Diseño — UTB
**Actividad:** Hacia un código más legible y mantenible en el tiempo
**Repositorio:** https://github.com/santidev21/patterns-course-api

---

## 1. El proyecto

Es una API REST de una tienda hecha con Flask y Flask-RESTful: productos,
categorías, favoritos y un login que devuelve un token falso. Los datos se
guardan en un archivo `db.json`. El código original está en el commit inicial
(tag `v1.0-original`) y el refactor va en la rama `refactor`.

Según el README original, los endpoints son: `POST /auth`, `GET/POST /products`,
`GET/POST/DELETE /categories` y (sin documentar) `GET/POST/DELETE /favorites`.

## 2. Bugs encontrados en el código original

Los descubrí ejecutando la app y probando endpoint por endpoint con
Postman (capturas en la sección 6). Después escribí tests de
caracterización que documentan el comportamiento actual: **15 tests pasan y
9 quedan marcados con `xfail`** (uno por bug), en `tests/`.

| # | Bug | Dónde | Qué pasa |
|---|-----|-------|----------|
| ~~1~~ | El login devuelve un token que no sirve | `endpoints/auth.py:10` | `/auth` entregaba `abcd12345` pero `is_valid_token` validaba `abcd1234` → todo daba 401. **Arreglado:** ambos usan la misma constante `config.AUTH_TOKEN` |
| ~~2~~ | `POST /products` no pide token | `endpoints/products.py:42` | Era el único método sin validar auth. **Arreglado:** todos los recursos heredan de `AuthenticatedResource`, que aplica `@require_auth` a todos los métodos |
| ~~3~~ | Favoritos roto por dos lados | `endpoints/favorites.py:12,69` | Conectaba a `favorites.json` que no existe, `add_favorite` fallaba en silencio y `DELETE` llamaba a `save_favorites()` que no existía → 500. **Arreglado:** ahora usa el mismo `db.json` y el borrado pasa por `remove_by_user_and_product` del repositorio |
| ~~4~~ | IDs duplicados | `db.json` (productos 21 y 23 repetidos) | Los IDs se calculaban con `len() + 1`. **Arreglado:** limpié los duplicados del json (quedaron 1..24) y el Factory genera con `max(id) + 1` |
| ~~5~~ | La validación de categoría duplicada no sirve | `endpoints/categories.py:50` | Comparaba un string contra una lista de dicts → nunca era `True`. **Arreglado:** la regla vive en `CategoryService` y compara nombre contra nombre sin importar mayúsculas |
| 6 | `DELETE /categories` funciona de milagro | `endpoints/categories.py:72,85` | Hay un `parse_args()` muerto antes del `add_argument`, y el filtro compara `cat["name"]` contra un dict. Hoy "funciona" porque `remove_category` sí escribe el archivo bien, pero el estado en memoria queda mal y el primer parse no hace nada |
| ~~7~~ | `POST/DELETE /categories/<id>` da 500 | `endpoints/categories.py:34,65` | Los métodos no recibían `category_id` → `TypeError`. **Arreglado:** la ruta con id ahora tiene su propio recurso con solo GET, así que los demás métodos responden 405 |
| ~~8~~ | `GET /products` prioriza mal | `endpoints/products.py:30` | El filtro `?category=` le ganaba al id. **Arreglado:** ahora el id de la ruta se revisa primero |
| ~~9~~ | `POST /auth` sin body da error feo | `endpoints/auth.py:6` | `request.json.get(...)` reventaba si no llegaba JSON → Flask respondía 415 en HTML. **Arreglado:** se valida la entrada y responde 400 en JSON |

## 3. Code smells y problemas de diseño

| Smell | Dónde | Por qué es un problema | Patrón que propongo |
|-------|-------|------------------------|---------------------|
| Código duplicado (validación de token 8 veces, `is_valid_token` en 3 archivos) | `endpoints/*.py` | Cualquier cambio de auth hay que hacerlo en 8 sitios | Decorator (`@require_auth`) + Strategy |
| God class / CRUD duplicado | `utils/database_connection.py` | Una sola clase mezcla conexión y acceso a datos de 3 entidades, con `get_/add_` casi idénticos | Repository + Template Method |
| SRP violado en los Resources | `endpoints/*.py` | Cada Resource mezcla HTTP, validación, reglas de negocio y persistencia | Service Layer (Facade) |
| Acoplamiento alto + rendimiento | `endpoints/*.py` | Flask-RESTful crea el Resource por request y cada uno abre y relee `db.json` completo | Singleton para la conexión |
| Magic strings | `db.json`, token, credenciales hardcodeadas | Cambiar algo implica buscar por todo el código | `config.py` centralizado |
| Manejo de errores pobre | `utils/database_connection.py` | `print()` y fallos silenciosos en vez de excepciones o logging | Excepciones propias + error handler |
| Código muerto | `app.py:11-13`, imports sin usar, `print("*****")` en `categories.py:44`, `db_bck.json` | Ruido que confunde y puede ejecutar trabajo inútil | Limpieza |
| Inconsistencias | `mensaje` vs `message`, typos (`acces`, `wrond`) | API poco profesional, clientes no saben qué esperar | Contrato de respuesta uniforme |
| Sin validaciones de negocio | precio negativo, categoría inexistente al crear producto | Datos basura en la BD | Reglas en el Service Layer |
| Sin tests | raíz | No se podía garantizar que siguiera funcionando | Tests de caracterización + tests unitarios |
| `reqparse` deprecado | `endpoints/*.py` | Flask-RESTful lo marca deprecado; además causa el bug 6 | `request.get_json()` + validación manual |

## 4. Métricas antes del refactor

Corridas sobre el código original (nov 2026):

| Herramienta | Resultado |
|-------------|-----------|
| Tests de caracterización | 15 pasan, 9 xfail (los 9 bugs) |
| pylint | **6.27/10** (avisa de duplicate-code, imports sin usar, etc.) |
| radon (complejidad ciclomática) | Promedio A (3.24) — el código es corto, el problema es el diseño |
| radon (maintainability index) | A en todos los módulos |

El MI y la complejidad salen bien porque son archivos chicos; donde de verdad
se nota el problema es en la duplicación (pylint) y en los bugs. Al final
comparo estos números con los del código refactorizado.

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
10. Manejo de errores y logging (pendiente)
11. Tests finales (quitar xfails) + README (pendiente)
12. Diagramas, métricas después, decisiones → este documento (pendiente)
13. Revisión con un compañero (PR en GitHub) (pendiente)
14. Reflexión final (pendiente)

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

<!-- TODO: capturas de los mismos 7 flujos pero en la rama refactor,
     guardadas en capturas/despues/ (login funciona, 401 en POST sin token,
     200 en favorites, 400 en duplicada, 405 en categories/1 y el producto 1). -->

## 7. Supuestos y decisiones (se van llenando)

- [ ] Se mantiene JSON como almacenamiento (no meto SQL: la actividad es de patrones, no de base de datos).
- [ ] Se respeta el contrato de la API salvo los fixes de bugs (mismos paths, mismos campos).
- [ ] El token sigue siendo falso pero centralizado en config; la idea de la actividad es el diseño, no la seguridad real.
- [x] `reqparse` se elimina (deprecado) → `request.get_json()`.
- [x] `db_bck.json`: lo borré en la limpieza. Git ya hace de respaldo, y un backup suelto dentro del repo solo invita a usar la versión vieja por error.
- [ ] Por qué no usé más patrones (Observer, Chain of Responsibility...): pendiente de escribir al final.

<!-- TODO (Fase 4): tabla problema → patrón → commit con enlaces,
     diagramas Mermaid antes/después, métricas después, reflexión final. -->
